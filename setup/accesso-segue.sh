#!/bin/bash
# Mocha OS: la schermata di accesso torna a seguire i cambi di stile del blocco schermo.
#     sudo bash ~/.local/share/mochaglass-fixes/accesso-segue.sh
# Prima, con più di 3 salvataggi in 10 secondi, il controllo si spegneva fino al riavvio.
# Tocca solo le due unità mochaos-login-sync: né password né accesso.
# Per tornare indietro: sudo bash ~/.local/share/mochaglass-fixes/accesso-segue.sh --indietro
set -eu
[ "$(id -u)" = 0 ] || { echo "Lancialo con sudo"; exit 1; }
D=/etc/systemd/system; P=$D/mochaos-login-sync.path; S=$D/mochaos-login-sync.service
C=/var/lib/mochaos/accesso-segue
[ -f "$P" ] && [ -f "$S" ] || { echo "Le unità della schermata di accesso non ci sono: niente da fare."; exit 1; }
if [ "${1:-}" = "--indietro" ]; then
    [ -f "$C/${P##*/}" ] || { echo "Nessuna copia da rimettere."; exit 1; }
    cp -a "$C/${P##*/}" "$P"; cp -a "$C/${S##*/}" "$S"
else
    mkdir -p "$C"
    [ -f "$C/${P##*/}" ] || cp -a "$P" "$S" "$C/"
    sed -i '/^TriggerLimit/d' "$P"
    grep -q '^StartLimitIntervalSec=' "$S" || sed -i '/^Description=/a StartLimitIntervalSec=0' "$S"
    grep -q '^ExecStartPre=' "$S" || sed -i 's|^ExecStart=|ExecStartPre=/usr/bin/sleep 2\nExecStart=|' "$S"
fi
systemctl daemon-reload
systemctl reset-failed mochaos-login-sync.path mochaos-login-sync.service 2>/dev/null || true
systemctl restart mochaos-login-sync.path
systemctl start mochaos-login-sync.service
echo "Controllo: $(systemctl is-active mochaos-login-sync.path)"
