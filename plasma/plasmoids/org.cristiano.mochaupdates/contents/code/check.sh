#!/bin/sh
# Conta gli aggiornamenti con lo stesso codice di Mocha Store (JSON su stdout).
cd "$HOME/.local/share/mochaglass-store" && exec python3 -m mochastore.count
