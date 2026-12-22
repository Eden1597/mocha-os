#!/bin/bash
# Mocha OS: crea una ISO solo di prova, per la macchina virtuale. Non pubblica niente.
#
#   sudo bash prova-iso.sh          installa qemu (35 MB) e crea la ISO (3-4 GB da scaricare, 20-60 minuti)
#   sudo bash prova-iso.sh togli    cancella ISO, disco finto e file di lavoro, e disinstalla qemu
set -euo pipefail
QUI="$(cd "$(dirname "$0")" && pwd)"
[ "$(id -u)" = 0 ] || { echo "Lancialo con sudo: sudo bash $0"; exit 1; }
TU="${SUDO_USER:?lancialo con sudo dal tuo utente}"
CASA="$(getent passwd "$TU" | cut -d: -f6)"
VM="$CASA/.local/share/mocha-prova-vm"
QEMU=(qemu-system-x86-core qemu-img qemu-ui-gtk qemu-device-display-virtio-vga)

if [ "${1:-}" = togli ]; then
    if pgrep -u "$TU" -f "guest=mocha-prova" >/dev/null; then echo "La macchina virtuale è accesa: spegnila e rilancia."; exit 1; fi
    rm -rf "${VM:?}" /var/tmp/mocha-iso
    dnf -y remove "${QEMU[@]}"
    echo "Tolto tutto."
    exit 0
fi

libero=$(df --output=avail -BG /var/tmp | tail -1 | tr -dc 0-9)
[ "$libero" -ge 40 ] || { echo "Servono 40 GB liberi, ce ne sono $libero."; exit 1; }
echo "== Macchina virtuale"
dnf -y install --setopt=install_weak_deps=False "${QEMU[@]}"
install -d -o "$TU" -g "$(id -gn "$TU")" "$VM"
echo "== ISO di prova (il PC non va in sospensione finché non finisce)"
MOCHA_OUT="$VM" MOCHA_NOME=Mocha-OS-prova systemd-inhibit --what=sleep:idle --who="Mocha OS" --why="Creo la ISO di prova" \
    bash "$QUI/costruisci.sh"
