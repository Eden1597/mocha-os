#!/bin/bash
# Mocha OS: terminale Kitty (pacchetto ufficiale Fedora, stabile) al posto di Ghostty (archivio esterno).
# Uso: sudo bash ~/.local/share/mochaglass-fixes/terminale-kitty.sh
set -e
[ "$(id -u)" = 0 ] || { echo "Serve sudo"; exit 1; }
U=${SUDO_USER:-cristiano}
dnf5 install -y kitty
kitty --version
# parte utente: terminale predefinito, dock, Ctrl+Alt+T
sudo -u "$U" XDG_RUNTIME_DIR=/run/user/$(id -u "$U") DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$(id -u "$U")/bus \
    bash /home/$U/.local/share/mochaglass-fixes/terminale-kitty-utente.sh
# Ghostty via (solo dopo che Kitty funziona)
dnf5 remove -y ghostty || true
rm -rf /home/$U/.config/systemd/user/app-com.mitchellh.ghostty.service.d /home/$U/.local/share/applications/com.mitchellh.ghostty.desktop
echo "Fatto: il terminale ora è Kitty (Ctrl+Alt+T)."
