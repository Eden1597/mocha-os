#!/bin/bash
# Attiva un widget della barra come se si premesse la sua scorciatoia: attiva.sh org.cristiano.mgkeys
# Il numero del widget cambia da PC a PC: si legge dalla configurazione di Plasma.
n=$(awk -v w="plugin=$1" '/^\[/ {g=$0} $0==w {gsub(/.*\[Applets\]\[|\].*/, "", g); print g; exit}' \
    "${XDG_CONFIG_HOME:-$HOME/.config}/plasma-org.kde.plasma.desktop-appletsrc")
[ -n "$n" ] || { echo "widget non trovato: $1" >&2; exit 1; }
[ "$2" = "--numero" ] && { echo "$n"; exit 0; }
# un solo argomento: con un secondo vuoto kglobalaccel non fa nulla
exec gdbus call --session --dest org.kde.kglobalaccel --object-path /component/plasmashell \
    --method org.kde.kglobalaccel.Component.invokeShortcut "activate widget $n" >/dev/null
