#!/bin/bash
# Mocha OS — installa il tema del menu di avvio (GRUB) e della schermata di caricamento (Plymouth).
# Prima genera i temi (come utente normale):  python3 ~/.local/share/mochaglass-fixes/boot/make-boot-theme.py
# Poi:                                       sudo bash ~/.local/share/mochaglass-fixes/boot/boot-setup.sh
# Per tornare all'avvio standard di Fedora:  sudo bash ~/.local/share/mochaglass-fixes/boot/boot-setup.sh --ripristina
# Si puo' rilanciare quando cambi colore d'accento (rigenera prima i temi).
t() { python3 "$(dirname "$(readlink -f "$0")")/../../mochaglass-lingue/lingua.py" "$@" 2>/dev/null || echo "$1"; }       # il testo nella lingua del PC
set -euo pipefail

[ "$(id -u)" = 0 ] || { echo "$(t "Lancialo con sudo: sudo bash {0}" "$0")"; exit 1; }
HERE="$(cd "$(dirname "$0")" && pwd)"
BUILD="$HERE/build"
GRUB_DIR=/boot/grub2/themes/mochaglass
PLY_DIR=/usr/share/plymouth/themes/mochaglass
DEF=/etc/default/grub
SYNC_BIN=/usr/local/libexec/mochaglass-boot-sync
SYNC_UNIT=/etc/systemd/system/mochaglass-boot-sync.service
BAK=/etc/default/grub.pre-mochaglass

setvar() {   # setvar NOME VALORE: sostituisce o aggiunge la riga in /etc/default/grub
    if grep -q "^$1=" "$DEF"; then sed -i "s|^$1=.*|$1=\"$2\"|" "$DEF"; else echo "$1=\"$2\"" >> "$DEF"; fi
}

if [ "${1:-}" = "--ripristina" ]; then
    echo "$(t "==> Ripristino l'avvio standard di Fedora")"
    [ -f "$BAK" ] && cp -a "$BAK" "$DEF"
    systemctl disable --now mochaglass-boot-sync.service 2>/dev/null || true
    systemctl disable mochaos-firma.service 2>/dev/null || true
    rm -f "$SYNC_UNIT" "$SYNC_BIN" /etc/systemd/system/mochaos-firma.service /usr/libexec/mochaos-firma \
        /etc/systemd/system/plymouth-quit.service.d/mochaos.conf; systemctl daemon-reload
    rm -rf "$GRUB_DIR"
    grub2-mkconfig -o /boot/grub2/grub.cfg
    plymouth-set-default-theme -R bgrt
    rm -rf "$PLY_DIR"
    echo "$(t "Fatto: al prossimo avvio vedrai di nuovo il menu e il logo standard.")"
    exit 0
fi

[ -f "$BUILD/grub/mochaglass/theme.txt" ] && [ -f "$BUILD/plymouth/mochaglass/mochaglass.plymouth" ] || {
    echo "$(t "Mancano i temi: lancia prima, senza sudo, python3 {0}" "$HERE/make-boot-theme.py")"; exit 1; }

echo "$(t "==> 1/4 Menu di avvio (GRUB)")"
[ -f "$BAK" ] || cp -a "$DEF" "$BAK"
rm -rf "$GRUB_DIR"; mkdir -p "$GRUB_DIR"
cp -r "$BUILD/grub/mochaglass/." "$GRUB_DIR/"
chown -R root:root "$GRUB_DIR"; chmod -R u=rwX,go=rX "$GRUB_DIR"
setvar GRUB_THEME "$GRUB_DIR/theme.txt"
setvar GRUB_TERMINAL_OUTPUT "gfxterm"
setvar GRUB_GFXMODE "2560x1440,1920x1080,auto"
setvar GRUB_GFXPAYLOAD_LINUX "keep"
grub2-mkconfig -o /boot/grub2/grub.cfg

echo "$(t "==> 2/4 Schermata di caricamento (Plymouth)")"
rpm -q plymouth-plugin-script >/dev/null || dnf -y install plymouth-plugin-script
FIRMA="$HERE/../iso/avvio/firma"
install -D -o root -g root -m 755 "$FIRMA/mochaos-firma" /usr/libexec/mochaos-firma
install -D -o root -g root -m 644 "$FIRMA/mochaos-firma.service" /etc/systemd/system/mochaos-firma.service
rm -f /etc/systemd/system/plymouth-quit.service.d/mochaglass.conf
install -D -o root -g root -m 644 "$FIRMA/chiusura.conf" /etc/systemd/system/plymouth-quit.service.d/mochaos.conf
restorecon /usr/libexec/mochaos-firma /etc/systemd/system/mochaos-firma.service 2>/dev/null || true
systemctl daemon-reload
systemctl enable mochaos-firma.service
rm -rf "$PLY_DIR"; mkdir -p "$PLY_DIR"
cp -r "$BUILD/plymouth/mochaglass/." "$PLY_DIR/"
cp "$BUILD/accent" "$PLY_DIR/.accent"   # colore installato: lo confronta l'aggiornamento allo spegnimento
chown -R root:root "$PLY_DIR"; chmod -R u=rwX,go=rX "$PLY_DIR"
echo "$(t "    Preparo l'immagine di avvio: serve circa un minuto…")"
plymouth-set-default-theme -R mochaglass

echo "$(t "==> 3/4 Aggiornamento automatico allo spegnimento")"
# lo script che gira come root viene COPIATO (di root): root non esegue file modificabili dall'utente
install -D -o root -g root -m 755 "$HERE/boot-sync.sh" "$SYNC_BIN"
cat > "$SYNC_UNIT" <<UNIT
[Unit]
Description=Mocha OS: allo spegnimento ridisegna l'avvio se il colore d'accento e' cambiato
After=local-fs.target
RequiresMountsFor=/home /boot

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/bin/true
ExecStop=$SYNC_BIN
TimeoutStopSec=300

[Install]
WantedBy=multi-user.target
UNIT
restorecon "$SYNC_BIN" "$SYNC_UNIT" 2>/dev/null || true
systemctl daemon-reload
systemctl enable --now mochaglass-boot-sync.service
systemctl is-active mochaglass-boot-sync.service

echo "$(t "==> 4/4 Controllo")"
plymouth-set-default-theme
grep -E '^GRUB_(THEME|TERMINAL_OUTPUT|GFXMODE)=' "$DEF"
if grep -q 'themes/mochaglass/theme.txt' /boot/grub2/grub.cfg && grep -q 'mochaglass/inter-30.pf2' /boot/grub2/grub.cfg; then
    echo "$(t "A posto: tema e caratteri del menu sono attivi.")"
else
    echo "$(t "Attenzione: il tema non risulta attivo. Il menu resta quello standard, l'avvio non è a rischio.")"
fi
echo
echo "$(t "Fatto. Il menu di avvio resta nascosto se l'avvio precedente è andato bene:")"
echo "$(t "per vederlo tieni premuto Maiusc (o premi Esc) appena accendi il PC.")"
echo "$(t "Se cambi sfondo, e quindi colore, l'avvio si ridisegna da solo quando spegni o riavvii")"
echo "$(t "(in quel caso lo spegnimento dura circa un minuto in più).")"
echo "$(t "Per tornare indietro: sudo bash {0}" "$0 --ripristina")"
