#!/bin/sh
# Mette al loro posto i tre file del portale di Mocha OS. Vale dal prossimo accesso (o riavviando xdg-desktop-portal).
Q=$(dirname "$(readlink -f "$0")")
D="${XDG_DATA_HOME:-$HOME/.local/share}"; C="${XDG_CONFIG_HOME:-$HOME/.config}"
mkdir -p "$D/xdg-desktop-portal/portals" "$D/dbus-1/services" "$C/xdg-desktop-portal"
cp "$Q/mocha.portal" "$D/xdg-desktop-portal/portals/"
cp "$Q/kde-portals.conf" "$C/xdg-desktop-portal/"
printf '[D-BUS Service]\nName=org.freedesktop.impl.portal.desktop.mocha\nExec=/usr/bin/python3 %s portale\n' "$(dirname "$Q")/mt.py" \
    > "$D/dbus-1/services/org.freedesktop.impl.portal.desktop.mocha.service"
