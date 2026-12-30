#!/bin/bash
# Mocha OS: due ritocchi all'accensione e allo spegnimento. L'animazione di avvio non cambia.
#   1. dopo il menu di avvio non compare più un riquadro nero: lo schermo diventa nero per intero
#   2. se lo spegnimento dura più di 5 secondi, una frase sotto il cerchio dice che cosa succede
#     sudo bash ~/.local/share/mochaglass-fixes/avvio-rifinito.sh
# Per tornare indietro: sudo bash ~/.local/share/mochaglass-fixes/avvio-rifinito.sh --indietro
set -eu
[ "$(id -u)" = 0 ] || { echo "Lancialo con sudo"; exit 1; }
QUI=$(dirname "$(readlink -f "$0")")
PLY=/usr/share/plymouth/themes/mochaglass; GRUB=/boot/grub2/themes/mochaglass; C=/var/lib/mochaos/avvio-rifinito
[ -f "$PLY/mochaglass.script" ] || { echo "La schermata di avvio di Mocha OS non c'è: niente da fare."; exit 1; }
if [ "${1:-}" = "--indietro" ]; then
    [ -d "$C" ] || { echo "Nessuna copia da rimettere."; exit 1; }
    cat "$C/mochaglass.script" > "$PLY/mochaglass.script"
    [ -d "$C/grub" ] && for f in "$C"/grub/*; do cat "$f" > "$GRUB/${f##*/}"; done
    rm -rf "$C"; echo "Tornato com'era."; exit 0
fi
if grep -q "fun pazienza" "$PLY/mochaglass.script"; then echo "Già fatto."; exit 0; fi
mkdir -p "$C.nuova/grub"; cp "$PLY/mochaglass.script" "$C.nuova/"
[ -f "$GRUB/theme.txt" ] && cp "$GRUB"/theme.txt "$GRUB"/terminal_box_*.png "$C.nuova/grub/"
rm -rf "$C"; mv "$C.nuova" "$C"
# lo script nuovo prende i quattro colori da quello installato
N=$(mktemp); cp "$QUI/boot/mochaglass.script" "$N"
colore() { grep -m1 -oP "$1" "$C/mochaglass.script"; }
sostituisci() { [ -n "$2" ] || { echo "Colori non riconosciuti: non cambio niente."; rm -rf "$C" "$N"; exit 1; }; sed -i "s/@$1@/$2/g" "$N"; }
sostituisci BASE "$(colore 'SetBackgroundTopColor\(\K[^)]+')"
sostituisci CRUST "$(colore 'SetBackgroundBottomColor\(\K[^)]+')"
sostituisci TEXT "$(colore 'if \(chiaro\) return Image\.Text\(scritta, \K[0-9., ]+(?=, 1, "Inter)')"
sostituisci SUBTEXT "$(colore '^ +return Image\.Text\(scritta, \K[0-9., ]+(?=, 1, "Inter)')"
cat "$N" > "$PLY/mochaglass.script"; rm -f "$N"
if [ -f "$GRUB/theme.txt" ]; then
    T=$(sed -E 's/^(terminal-(left|top)): .*/\1: "0"/;s/^(terminal-(width|height)): .*/\1: "100%"/' "$C/grub/theme.txt")
    printf '%s\n' "$T" > "$GRUB/theme.txt"
    for f in "$GRUB"/terminal_box_*.png; do cat "$QUI/iso/avvio/grub/mochaglass/${f##*/}" > "$f"; done
fi
sync; echo "Fatto: lo vedi al prossimo riavvio."
