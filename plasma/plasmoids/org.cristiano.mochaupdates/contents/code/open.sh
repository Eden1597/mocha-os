#!/bin/sh
# Apre Mocha Store direttamente sulla pagina Aggiornamenti.
MOCHASTORE_PAGE=updates exec python3 "$HOME/.local/share/mochaglass-store/store.py" >/dev/null 2>&1
