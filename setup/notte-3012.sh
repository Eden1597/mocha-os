#!/bin/bash
# Mocha OS: quello che il giro del 30 dicembre 2026 non poteva fare senza password.
#     sudo bash ~/.local/share/mochaglass-fixes/notte-3012.sh
# 1. Schermata di accesso: la copia delle icone non usa più collegamenti rigidi (728 avvisi e più di un secondo a ogni avvio).
# 2. Due servizi che non servono: rsyslog (seconda copia dei registri, 31 MB) e atd (comandi programmati, se non ce ne sono).
# Per tornare indietro: sudo bash ~/.local/share/mochaglass-fixes/notte-3012.sh --indietro
set -eu
[ "$(id -u)" = 0 ] || { echo "Lancialo con sudo"; exit 1; }
QUI="$(cd "$(dirname "$0")/../mochaglass-login" && pwd)"
L=/usr/local/libexec; C=/var/lib/mochaos/notte-3012
sincronizza() {
    systemctl start mochaglass-login-sync.service mochaos-login-sync.service \
        || echo "La schermata di accesso non si è allineata: scrivimelo. Il PC si avvia lo stesso."
}
if [ "${1:-}" = "--indietro" ]; then
    [ -d "$C" ] || { echo "Nessuna copia da rimettere."; exit 1; }
    for f in mochaglass-login-sync mochaos-login-sync; do [ ! -f "$C/$f" ] || install -m 755 "$C/$f" "$L/$f"; done
    while read -r s; do systemctl enable --now "$s"; done < "$C/spenti"
    sincronizza
    echo "Tornato a prima."; exit 0
fi
bash -n "$QUI/sync.sh"; python3 -c 'import ast,sys; ast.parse(open(sys.argv[1]).read())' "$QUI/mochaos-login-sync"
mkdir -p "$C"; touch "$C/spenti"
for f in mochaglass-login-sync mochaos-login-sync; do
    [ -f "$C/$f" ] || [ ! -f "$L/$f" ] || cp -a "$L/$f" "$C/$f"
done
install -m 755 "$QUI/sync.sh" "$L/mochaglass-login-sync"
install -m 755 "$QUI/mochaos-login-sync" "$L/mochaos-login-sync"
restorecon "$L"/moch* 2>/dev/null || true
sincronizza
spegni() {
    systemctl is-enabled -q "$1" 2>/dev/null || return 0
    systemctl disable --now "$1" && echo "$1" >> "$C/spenti"
}
[ ! -d /var/log/journal ] || spegni rsyslog.service      # i registri restano: li tiene journald
[ -n "$(atq 2>/dev/null)" ] || spegni atd.service
CASA="$(getent passwd plasmalogin | cut -d: -f6)"
echo "Collegamenti rigidi rimasti nella schermata di accesso: $(find "${CASA:-/nessuna}" -type f -links +1 2>/dev/null | wc -l)"
echo "Spenti: $(sort -u "$C/spenti" | paste -sd' ')"
echo "Fatto."
