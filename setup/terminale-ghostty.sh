#!/bin/bash
# Mocha OS: Ghostty come terminale, via Konsole / Ptyxis / Kitty.  Uso: sudo bash terminale-ghostty.sh
set -e
[ "$(id -u)" = 0 ] || { echo "Serve sudo: sudo bash $0"; exit 1; }
U=${SUDO_USER:?lancia con sudo dal tuo utente}; UID_U=$(id -u "$U")
dnf5 install -y ghostty
command -v ghostty >/dev/null || { echo "Installazione di Ghostty non riuscita: non tolgo niente."; exit 1; }
# Konsole si porta via anche il segnalatore di crash di KDE (drkonqi), che dipende da lui.
# konsole-part resta: serve al pannello terminale (F4) dentro Dolphin.
dnf5 remove -y konsole ptyxis kitty kitty-kitten kitty-shell-integration || true
runuser -u "$U" -- env HOME="/home/$U" XDG_RUNTIME_DIR="/run/user/$UID_U" \
    DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$UID_U/bus" bash "/home/$U/.local/share/mochaglass-fixes/terminale-utente.sh"
echo "Fatto: apri il terminale con Ctrl+Alt+T o dal dock."
