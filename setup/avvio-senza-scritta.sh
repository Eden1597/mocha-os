#!/bin/bash
# Mocha OS: toglie la scritta "Mocha OS" in basso dalla schermata di avvio.
# Forza il ridisegno dell'avvio (stesso programma che gira allo spegnimento) e rifa' l'immagine di avvio.
set -e
[ "$(id -u)" = 0 ] || exec sudo bash "$0"
rm -f /usr/share/plymouth/themes/mochaglass/.accent
/usr/local/libexec/mochaglass-boot-sync
echo "Fatto: al prossimo avvio la scritta non c'e' piu'."
