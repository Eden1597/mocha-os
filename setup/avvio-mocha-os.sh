#!/bin/bash
# Mocha OS nel menu di avvio (GRUB): le voci diventano "Mocha OS (Linux X.Y.Z)" e restano cosi'
# anche dopo gli aggiornamenti del kernel. Va lanciato con sudo.
#   sudo bash ~/.local/share/mochaglass-fixes/avvio-mocha-os.sh          applica
#   sudo bash ~/.local/share/mochaglass-fixes/avvio-mocha-os.sh annulla  torna ai nomi di Fedora
set -e
[ "$(id -u)" = 0 ] || { echo "Serve sudo: sudo bash $0"; exit 1; }
HERE="$(cd "$(dirname "$0")" && pwd)"
PLUGIN=/etc/kernel/install.d/99-mochaos.install
BACK=/var/lib/mochaglass/loader-entries-originali

if [ "$1" = annulla ]; then
    rm -f "$PLUGIN"
    [ -d "$BACK" ] && cp -a "$BACK"/*.conf /boot/loader/entries/ 2>/dev/null || true
    [ -f /etc/default/grub.prima-di-mocha-os ] && cp -a /etc/default/grub.prima-di-mocha-os /etc/default/grub
    echo "Fatto: il menu di avvio usa di nuovo i nomi di Fedora."
    exit 0
fi

# copia delle voci originali (una volta sola), per poter tornare indietro
if [ ! -d "$BACK" ]; then
    mkdir -p "$BACK"; cp -a /boot/loader/entries/*.conf "$BACK"/
fi
install -m 0755 "$HERE/boot/99-mochaos.install" "$PLUGIN"

# le voci gia' presenti: una per kernel installato (e quella di ripristino)
for f in /boot/loader/entries/*.conf; do
    v=$(sed -n 's/^version[ \t]*//p' "$f")
    [ -n "$v" ] && "$PLUGIN" add "$v"
done

# nome della distribuzione per GRUB (sottomenu e voci non-BLS)
if ! grep -q '^GRUB_DISTRIBUTOR="Mocha OS"' /etc/default/grub; then
    [ -f /etc/default/grub.prima-di-mocha-os ] || cp -a /etc/default/grub /etc/default/grub.prima-di-mocha-os
    sed -i 's/^GRUB_DISTRIBUTOR=.*/GRUB_DISTRIBUTOR="Mocha OS"/' /etc/default/grub
fi

echo
echo "Voci del menu di avvio:"
grep -h '^title' /boot/loader/entries/*.conf | sed 's/^title[ \t]*/  • /'
echo
echo "Fatto. Dal prossimo kernel il nome resta Mocha OS da solo."
