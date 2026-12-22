#!/bin/bash
# Mocha Windows: installa Wine (programmi Windows) dai repository ufficiali di Fedora.
#   sudo bash ~/.local/share/mochaglass-fixes/mocha-windows.sh
# Scarica circa 600-900 MB (Wine e le sue librerie a 32 e 64 bit). Poi:
#  - doppio clic su un .exe o .msi = lo installa/avvia Mocha Windows;
#  - Dolphin, tasto destro › Mocha Windows › Installa;
#  - Mocha Store › GitHub: i progetti solo per Windows mostrano «Installa (Windows)».
set -eu
[ "$(id -u)" = 0 ] || { echo "Lancialo con sudo"; exit 1; }
dnf5 -y install wine winetricks
U=${SUDO_USER:-cristiano}
sudo -u "$U" python3 "/home/$U/.local/share/mochaglass-windows/win.py" stato
echo "Mocha Windows pronto. Il primo programma che installi prepara l'ambiente (circa un minuto)."
