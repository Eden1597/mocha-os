#!/bin/bash
# Mocha OS: prova il primo avvio con un utente nuovo, senza toccare il tuo.
#
#   sudo bash prova-utente.sh          installa il pacchetto e crea l'utente «mochaprova» (chiede una password)
#   sudo bash prova-utente.sh togli    cancella «mochaprova» e disinstalla il pacchetto
set -euo pipefail
NOME=mochaprova
SEGNO=/var/lib/mochaos-prova
[ "$(id -u)" = 0 ] || { echo "Lancialo con sudo: sudo bash $0"; exit 1; }
TU="${SUDO_USER:?lancialo con sudo dal tuo utente}"
CASA="$(getent passwd "$TU" | cut -d: -f6)"

if [ "${1:-}" = togli ]; then
    [ -f "$SEGNO" ] || { echo "Non c'è nessuna prova da togliere."; exit 0; }
    if loginctl list-users --no-legend | awk '{print $2}' | grep -qx "$NOME"; then
        echo "«$NOME» è ancora collegato: esci dalla sua sessione e rilancia."; exit 1
    fi
    if id "$NOME" >/dev/null 2>&1; then userdel -r "$NOME"; fi
    dnf -y remove mocha-os
    rm -f "$SEGNO"
    echo "Tolto tutto."
    exit 0
fi

RPM=$(ls "$CASA"/Progetti/mocha-os/build/RPMS/noarch/mocha-os-[0-9]*.rpm 2>/dev/null | tail -1)
[ -n "$RPM" ] || { echo "Manca il pacchetto di Mocha OS."; exit 1; }
# il tuo utente è in modalità sviluppo: il pacchetto non tocca la tua home. Senza, mi fermo.
[ -e "$CASA/.config/mochaos/sviluppo" ] || { echo "Il tuo utente non è in modalità sviluppo: mi fermo."; exit 1; }
[ -f "$SEGNO" ] || ! id "$NOME" >/dev/null 2>&1 || { echo "L'utente «$NOME» esiste già e non l'ho creato io: mi fermo."; exit 1; }

touch "$SEGNO"
rpm -q mocha-os >/dev/null 2>&1 && dnf -y remove mocha-os
dnf -y install "$RPM"
if ! id "$NOME" >/dev/null 2>&1; then
    skel=$(mktemp -d)
    trap 'rm -rf "$skel"' EXIT
    cp -rT /etc/skel "$skel" && cp -rT /usr/share/mochaos/config-predefinita "$skel"
    useradd -m -k "$skel" -c "Prova" "$NOME"
fi
echo; echo "Scegli una password per «$NOME»:"
passwd "$NOME"
echo; echo "Fatto. Esci dalla sessione ed entra come «Prova»."
echo "Alla fine torna nel tuo utente e lancia:  sudo bash $0 togli"
