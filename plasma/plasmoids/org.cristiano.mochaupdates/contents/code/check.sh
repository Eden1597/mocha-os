#!/bin/sh
# Conta gli aggiornamenti con lo stesso codice di Mocha Store (JSON su stdout).
# Dalla chiavetta di prova non c'è niente da aggiornare: niente ricerca mentre si installa.
if grep -q 'rd\.live\.image' "${CMDLINE:-/proc/cmdline}"; then
    echo '{"rpm": 0, "flatpak": 0, "offline": 0, "error": ""}'
    exit
fi
cd "$HOME/.local/share/mochaglass-store" && exec python3 -m mochastore.count "$@"
