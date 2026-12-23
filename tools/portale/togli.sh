#!/bin/sh
# Rimette le finestre dei permessi di KDE.
rm -f "${XDG_CONFIG_HOME:-$HOME/.config}/xdg-desktop-portal/kde-portals.conf" \
      "${XDG_DATA_HOME:-$HOME/.local/share}/xdg-desktop-portal/portals/mocha.portal" \
      "${XDG_DATA_HOME:-$HOME/.local/share}/dbus-1/services/org.freedesktop.impl.portal.desktop.mocha.service"
systemctl --user restart xdg-desktop-portal.service
