#!/bin/bash
# Mocha OS: app predefinite rinnovate (solo pacchetti ufficiali Fedora, seguono il tema Mocha).
#   KWrite      -> Kate            (stesso motore, ma schede, minimappa, ricerca nei file)
#   Dragon      -> Haruna          (lettore video moderno basato su mpv)
#   KCalc       -> Kalk            (calcolatrice nuova di KDE, a schede, con cronologia)
#   KOrganizer  -> Merkuro Calendario, KAddressBook -> Merkuro Contatti (stessi dati: Google resta)
#   KFind, Centro aiuto -> via (Hover trova file e contenuti)
# Uso: sudo bash ~/.local/share/mochaglass-fixes/app-nuove.sh
set -e
[ "$(id -u)" = 0 ] || { echo "Serve sudo"; exit 1; }
U=${SUDO_USER:-cristiano}
dnf5 install -y kate haruna kalk merkuro
# parte utente: predefinite, dock, menu (prima di togliere le vecchie)
sudo -u "$U" XDG_RUNTIME_DIR=/run/user/$(id -u "$U") DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$(id -u "$U")/bus \
    bash /home/$U/.local/share/mochaglass-fixes/app-nuove-utente.sh
# rimozione prudente: se togliere un pacchetto porterebbe via anche pezzi di Plasma, lo lascio
togli() {
    local out; out=$(dnf5 remove --assumeno "$@" 2>&1 || true)
    if echo "$out" | grep -q -E "plasma-workspace|plasma-desktop|kf6-|akonadi-server|kdepim-runtime|dolphin "; then
        echo "Lascio $*: porterebbe via anche parti del sistema"
    else
        dnf5 remove -y "$@" && echo "Tolto: $*"
    fi
}
togli kwrite
togli dragon
togli kcalc
togli korganizer kaddressbook
togli kfind
togli khelpcenter
echo "Fatto. Nuove app: Kate, Haruna, Kalk, Merkuro."
