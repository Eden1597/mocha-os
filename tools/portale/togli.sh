#!/bin/sh
# Rimette le finestre dei permessi di KDE. Per tornare a quelle di Mocha: installa.sh
mkdir -p "${XDG_CONFIG_HOME:-$HOME/.config}/mochaglass" && touch "${XDG_CONFIG_HOME:-$HOME/.config}/mochaglass/portale-kde"
rm -f "${XDG_CONFIG_HOME:-$HOME/.config}/xdg-desktop-portal/kde-portals.conf" \
      "${XDG_DATA_HOME:-$HOME/.local/share}/xdg-desktop-portal/portals/mocha.portal" \
      "${XDG_DATA_HOME:-$HOME/.local/share}/dbus-1/services/org.freedesktop.impl.portal.desktop.mocha.service"
systemctl --user stop mochaos-portale.service 2>/dev/null
rm -f "${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user/mochaos-portale.service"
systemctl --user daemon-reload
systemctl --user restart xdg-desktop-portal.service
