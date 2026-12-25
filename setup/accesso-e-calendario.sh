#!/bin/bash
# Mocha OS: due ritocchi che chiedono la password.
#   1. schermata di accesso: la barra spaziatrice che la sveglia non finisce più nella password
#   2. calendario: toglie KOrganizer, resta Merkuro. Impegni, account e file non si toccano
#     sudo bash ~/.local/share/mochaglass-fixes/accesso-e-calendario.sh
# Per tornare indietro: sudo bash ~/.local/share/mochaglass-fixes/accesso-e-calendario.sh --indietro
set -eu
[ "$(id -u)" = 0 ] || { echo "Lancialo con sudo"; exit 1; }
QUI=$(dirname "$(readlink -f "$0")")
NUOVO="$QUI/../mochaglass-login/greeter/org/kde/breeze/components/SessionManagementScreen.qml"
DOVE=/usr/share/mochaos/greeter-qml/org/kde/breeze/components/SessionManagementScreen.qml
C=/var/lib/mochaos/accesso-e-calendario

if [ "${1:-}" = "--indietro" ]; then
    [ -f "$C/SessionManagementScreen.qml" ] && cat "$C/SessionManagementScreen.qml" > "$DOVE" && echo "Schermata di accesso: tornata com'era."
    [ -f "$C/korganizer" ] && dnf5 install -y korganizer >/dev/null 2>&1 && echo "KOrganizer: rimesso."
    rm -rf "${C:?}"; exit 0
fi

echo "1/2  Schermata di accesso"
if [ ! -f "$DOVE" ]; then echo "     La schermata di Mocha OS non c'è: salto."
elif cmp -s "$NUOVO" "$DOVE"; then echo "     Già fatto."
else
    grep -q "^FocusScope {" "$NUOVO" && grep -q "loginScreenUiVisible" "$NUOVO" || { echo "     Il file nuovo non è quello giusto: non cambio niente."; exit 1; }
    mkdir -p "$C"; [ -f "$C/SessionManagementScreen.qml" ] || cp "$DOVE" "$C/"
    cat "$NUOVO" > "$DOVE"; echo "     Fatto."
fi

echo "2/2  Calendario"
if ! rpm -q korganizer >/dev/null 2>&1; then echo "     KOrganizer non c'è: niente da togliere."
elif ! rpm -q merkuro kdepim-runtime >/dev/null 2>&1; then echo "     Merkuro non è completo: lascio KOrganizer."
else
    # kdepim-runtime legge gli impegni: arrivato insieme a KOrganizer, se ne andrebbe con lui
    dnf5 -y mark user merkuro kdepim-runtime >/dev/null 2>&1
    VIA=$(LC_ALL=C dnf5 remove --assumeno --no-autoremove korganizer 2>&1 || true)
    if echo "$VIA" | grep -qE "^ *(merkuro|kdepim-runtime|akonadi-server|plasma-workspace|plasma-desktop)[ -]"; then
        echo "     Porterebbe via altri pezzi del sistema: lo lascio."
    else
        dnf5 remove -y --no-autoremove korganizer >/dev/null 2>&1; mkdir -p "$C"; touch "$C/korganizer"; echo "     KOrganizer tolto. Il calendario è Merkuro."
    fi
fi
sync; echo "Finito."
