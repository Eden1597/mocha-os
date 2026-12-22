#!/bin/bash
# Mocha OS — menu di avvio v2: tema nuovo + voci «Impostazioni del firmware», «Riavvia», «Spegni» in italiano.
# Uso:  sudo bash ~/.local/share/mochaglass-fixes/boot/menu-avvio.sh
# Indietro: sudo bash ~/.local/share/mochaglass-fixes/boot/menu-avvio.sh --ripristina
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "Lancialo con sudo: sudo bash $0"; exit 1; }
HERE="$(cd "$(dirname "$0")" && pwd)"
SRC="$HERE/build/grub/mochaglass"
GRUB_DIR=/boot/grub2/themes/mochaglass
EXTRA=/etc/grub.d/41_mochaos
UEFI=/etc/grub.d/30_uefi-firmware
DEF=/etc/default/grub
setvar() { if grep -q "^$1=" "$DEF"; then sed -i "s|^$1=.*|$1=\"$2\"|" "$DEF"; else echo "$1=\"$2\"" >> "$DEF"; fi; }

if [ "${1:-}" = "--ripristina" ]; then
    rm -f "$EXTRA"; [ -f "$UEFI" ] && chmod +x "$UEFI"
    [ -d "$GRUB_DIR.pre-menu2" ] && { rm -rf "$GRUB_DIR"; mv "$GRUB_DIR.pre-menu2" "$GRUB_DIR"; }
    grub2-mkconfig -o /boot/grub2/grub.cfg; echo "Fatto: menu di prima ripristinato."; exit 0
fi
[ -f "$SRC/theme.txt" ] && [ -f "$SRC/icons/kernel.png" ] || { echo "Manca il tema: lancia prima (senza sudo) python3 $HERE/make-boot-theme.py"; exit 1; }

echo "==> 1/3 Tema del menu"
[ -d "$GRUB_DIR" ] && [ ! -d "$GRUB_DIR.pre-menu2" ] && cp -a "$GRUB_DIR" "$GRUB_DIR.pre-menu2"
rm -rf "$GRUB_DIR"; mkdir -p "$GRUB_DIR"; cp -r "$SRC/." "$GRUB_DIR/"
chown -R root:root "$GRUB_DIR"; chmod -R u=rwX,go=rX "$GRUB_DIR"
setvar GRUB_THEME "$GRUB_DIR/theme.txt"
setvar GRUB_TIMEOUT_STYLE "menu"

echo "==> 2/3 Voci in italiano (firmware, riavvia, spegni)"
cat > "$EXTRA" <<'GRUB'
#!/bin/sh
exec tail -n +3 $0
if [ "$grub_platform" = "efi" ]; then
    menuentry "Impostazioni del firmware (UEFI)" --class efi --id mocha-uefi { fwsetup }
fi
menuentry "Riavvia" --class restart --id mocha-riavvia { reboot }
menuentry "Spegni" --class shutdown --id mocha-spegni { halt }
GRUB
chmod 755 "$EXTRA"
[ -f "$UEFI" ] && chmod -x "$UEFI"     # la voce inglese «UEFI Firmware Settings» la sostituisce la nostra

# la sincronizzazione al cambio d'accento ora copia anche le icone
[ -x /usr/local/libexec/mochaglass-boot-sync ] && install -m 755 "$HERE/boot-sync.sh" /usr/local/libexec/mochaglass-boot-sync
echo "==> 3/3 Rigenero il menu"
grub2-mkconfig -o /boot/grub2/grub.cfg
grep -q "mocha-riavvia" /boot/grub2/grub.cfg && echo "OK: menu nuovo pronto, lo vedi al prossimo avvio." || echo "ATTENZIONE: voci nuove non trovate in grub.cfg"
