#!/bin/sh
# Apre l'installatore di Mocha OS dalla sessione di prova.
# percorso intero dello schermo: diventando amministratore XDG_RUNTIME_DIR diventa quello di root
exec sudo -n WAYLAND_DISPLAY="$XDG_RUNTIME_DIR/${WAYLAND_DISPLAY##*/}" XDG_RUNTIME_DIR="$XDG_RUNTIME_DIR" DISPLAY="$DISPLAY" XAUTHORITY="$XAUTHORITY" \
    LANG="$LANG" QT_QPA_PLATFORM=wayland QT_QPA_PLATFORMTHEME=kde XDG_CURRENT_DESKTOP=KDE KDE_SESSION_VERSION=6 XDG_CONFIG_DIRS="$HOME/.config:/etc/xdg" QT_STYLE_OVERRIDE=Fusion /usr/bin/calamares "$@"
