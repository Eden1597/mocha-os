#!/bin/bash
# Mocha OS: corregge il menu di GRUB e aggiunge davanti un menu a icone che si usa anche col mouse (rEFInd).
# GRUB non si tocca nella parte che avvia il PC: il menu a icone fa partire lo stesso GRUB di prima.
#   sudo bash menu-mouse.sh           prepara tutto e fa provare il menu nuovo SOLO al prossimo avvio
#   sudo bash menu-mouse.sh attiva    lo tiene a ogni avvio (dopo la prova)
#   sudo bash menu-mouse.sh togli     torna all'avvio con il solo GRUB
#   sudo bash menu-mouse.sh togli tutto   come sopra, e rimette anche il tema di GRUB di prima
# Per provare lo script senza toccare il sistema: MG_ROOT=/cartella/finta
set -euo pipefail
R="${MG_ROOT:-}"
[ -n "$R" ] || [ "$(id -u)" = 0 ] || { echo "Lancialo con sudo: sudo bash $0"; exit 1; }
HERE="$(cd "$(dirname "$0")" && pwd)"
TEMI="$R/boot/grub2/themes"; TEMA="$TEMI/mochaglass"; PRIMA="$TEMI/mochaglass.pre-mouse"
ESP="$R/boot/efi"; DEST="$ESP/EFI/mochaos"; SEGNO="$DEST/.mochaos-menu"
STATO="$R/var/lib/mochaglass"; ORDINE="$STATO/ordine-avvio-prima"
NOME="Mocha OS (menu con mouse)"
REFIND="$R/usr/share/rEFInd/refind/refind_x64.efi"
SYNC="$R/usr/local/libexec/mochaglass-boot-sync"

ordine() { efibootmgr | sed -n 's/^BootOrder: *//p'; }
voce()   { efibootmgr | sed -nE "s/^Boot([0-9A-Fa-f]{4})\*? +Mocha OS \(menu con mouse\).*/\1/p" | head -1; }
senza()  { tr ',' '\n' | grep -vix "$1" | paste -sd, -; }

case "${1:-prova}" in
togli)
    v=$(voce)
    if [ -n "$v" ]; then
        o=$(ordine | senza "$v")
        [ "$(efibootmgr | sed -n 's/^BootNext: *//p')" != "$v" ] || efibootmgr -q -N
        efibootmgr -q -b "$v" -B
        [ -z "$o" ] || efibootmgr -q -o "$o"
    fi
    if [ -f "$SEGNO" ]; then rm -rf "${DEST:?}"; fi
    if [ "${2:-}" = tutto ] && [ -f "$PRIMA/theme.txt" ]; then
        rm -rf "${TEMA:?}"; mv "$PRIMA" "$TEMA"
        echo "Rimesso anche il tema di GRUB di prima."
    fi
    echo "Fatto: il PC parte di nuovo con il solo GRUB."
    exit 0 ;;
attiva)
    v=$(voce); [ -n "$v" ] && [ -f "$SEGNO" ] || { echo "Il menu nuovo non c'è: lancia prima lo script senza parole in più."; exit 1; }
    o=$(ordine | senza "$v")
    [ -n "$o" ] || { echo "Non leggo l'ordine di avvio: non cambio nulla."; exit 1; }
    mkdir -p "$STATO"; echo "$o" > "$ORDINE"
    efibootmgr -q -o "$v,$o"
    echo "Fatto: il menu con il mouse compare a ogni avvio. GRUB resta subito dopo, come riserva."
    exit 0 ;;
prova) ;;
*) echo "Parola non riconosciuta: usa attiva oppure togli."; exit 1 ;;
esac

# --- controlli prima di toccare qualcosa
B="$HERE/build"
for f in "$B/grub/mochaglass/theme.txt" "$B/grub/mochaglass/sfondo.png" "$B/refind/sfondo.png" "$B/refind/icone/mocha.png" "$HERE/refind.conf"; do
    [ -f "$f" ] || { echo "Manca $f: lancia prima (senza sudo) python3 $HERE/make-boot-theme.py"; exit 1; }
done
[ -d "$TEMA" ] || { echo "Il tema di GRUB di Mocha OS non è installato: non cambio nulla."; exit 1; }
[ -n "$R" ] || mountpoint -q "$ESP" || { echo "La partizione di avvio non è montata: non cambio nulla."; exit 1; }
for f in shimx64.efi grubx64.efi grub.cfg; do
    [ -f "$ESP/EFI/fedora/$f" ] || { echo "Non trovo $ESP/EFI/fedora/$f: non cambio nulla."; exit 1; }
done
if [ -e "$DEST" ] && [ ! -f "$SEGNO" ]; then echo "$DEST esiste già e non è di questo script: non cambio nulla."; exit 1; fi
if [ -z "$R" ] && mokutil --sb-state 2>/dev/null | grep -qi 'enabled'; then
    echo "Secure Boot è acceso: rEFInd di Fedora non è firmato e non partirebbe. Non cambio nulla."; exit 1
fi

echo "==> 1/3 Tema di GRUB corretto"
NUOVO=$(mktemp -d "$TEMI/.mochaglass-XXXXXX")
cp -r "$B/grub/mochaglass/." "$NUOVO/"
[ -n "$R" ] || chown -R root:root "$NUOVO"
chmod -R u=rwX,go=rX "$NUOVO"
if [ -e "$PRIMA" ]; then VIA=$(mktemp -d "$TEMI/.via-XXXXXX"); mv "$TEMA" "$VIA/t"; else VIA=""; mv "$TEMA" "$PRIMA"; fi
mv "$NUOVO" "$TEMA"
[ -z "$VIA" ] || rm -rf "${VIA:?}"
[ -n "$R" ] || restorecon -R "$TEMA" 2>/dev/null || true

echo "==> 2/3 Menu a icone"
[ -f "$REFIND" ] || dnf -y install rEFInd-unsigned-x64
[ -f "$REFIND" ] || { echo "rEFInd non si è installato. GRUB è corretto, il menu a icone no."; exit 1; }
mkdir -p "$DEST/versioni" "$DEST/icone"
echo "Cartella creata da menu-mouse.sh di Mocha OS" > "$SEGNO"
cp "$REFIND" "$DEST/refind_x64.efi"
cp "$HERE/refind.conf" "$DEST/refind.conf"
cp "$B/refind/"*.png "$DEST/"
cp "$B/refind/icone/"*.png "$DEST/icone/"
if [ -f "$ESP/EFI/Microsoft/Boot/bootmgfw.efi" ]; then
    printf '\nmenuentry "Windows" {\n    icon /EFI/mochaos/icone/windows.png\n    loader /EFI/Microsoft/Boot/bootmgfw.efi\n}\n' >> "$DEST/refind.conf"
fi
# «Altre versioni»: lo stesso GRUB, ma con l'elenco sempre in vista
cp "$ESP/EFI/fedora/grubx64.efi" "$DEST/versioni/grubx64.efi"
{ echo "set menu_show_once=1"; echo "export menu_show_once"; cat "$ESP/EFI/fedora/grub.cfg"; } > "$DEST/versioni/grub.cfg"
cmp -s "$REFIND" "$DEST/refind_x64.efi" && cmp -s "$ESP/EFI/fedora/grubx64.efi" "$DEST/versioni/grubx64.efi" \
    || { echo "Copia non riuscita: tolgo il menu a icone."; rm -rf "${DEST:?}"; exit 1; }
# il cambio di colore d'accento aggiorna anche questo menu
[ ! -x "$SYNC" ] || install -m 755 "$HERE/boot-sync.sh" "$SYNC"
sync

echo "==> 3/3 Prova al prossimo avvio"
v=$(voce)
if [ -z "$v" ]; then
    if [ -n "$R" ]; then disco=/dev/finto; parte=1; else
        dev=$(findmnt -no SOURCE "$ESP"); disco=/dev/$(lsblk -no PKNAME "$dev" | head -1); parte=$(lsblk -no PARTN "$dev" | tr -d ' ')
    fi
    # -C crea la voce SENZA metterla nell'ordine di avvio
    efibootmgr -q -C -d "$disco" -p "$parte" -L "$NOME" -l '\EFI\mochaos\refind_x64.efi'
    v=$(voce)
fi
[ -n "$v" ] || { echo "Il firmware non ha accettato la voce nuova. Il PC parte come prima."; exit 1; }
efibootmgr -q -n "$v"
echo
echo "Fatto. Riavvia: il menu nuovo compare UNA volta sola, poi il PC torna a partire come prima."
echo "Se ti piace e il mouse funziona:  sudo bash $0 attiva"
echo "Per toglierlo:                    sudo bash $0 togli"
