#!/bin/bash
# Installa (o rimuove) l'aggiornamento automatico della schermata di accesso Mocha OS.
#   sudo ~/.local/share/mochaglass-login/install-sync.sh            installa
#   sudo ~/.local/share/mochaglass-login/install-sync.sh --remove   rimuove tutto
# Lo script che gira come root viene COPIATO in /usr/local/libexec (di proprietà di root):
# root non esegue mai file modificabili dall'utente.
set -e
[ "$(id -u)" = 0 ] || { echo "Lancialo con sudo"; exit 1; }
SRC=$(dirname "$(readlink -f "$0")")
BIN=/usr/local/libexec/mochaglass-login-sync
UNIT=/etc/systemd/system/mochaglass-login-sync
WATCH=@MOCHAOS_HOME@/.local/share/mochaglass-accent/current

if [ "${1:-}" = "--remove" ]; then
  systemctl disable --now mochaglass-login-sync.path 2>/dev/null || true
  rm -f "$UNIT.path" "$UNIT.service" "$BIN"
  systemctl daemon-reload
  echo "Rimosso. La schermata di accesso resta com'è adesso."
  exit 0
fi

install -D -o root -g root -m 755 "$SRC/sync.sh" "$BIN"
cat > "$UNIT.service" <<EOF
[Unit]
Description=Mocha OS: schermata di accesso con sfondo e accento attuali

[Service]
Type=oneshot
ExecStart=$BIN
EOF
cat > "$UNIT.path" <<EOF
[Unit]
Description=Mocha OS: segue i cambi di sfondo e accento per la schermata di accesso

[Path]
PathChanged=$WATCH
Unit=mochaglass-login-sync.service

[Install]
WantedBy=multi-user.target
EOF
restorecon "$BIN" "$UNIT.service" "$UNIT.path" 2>/dev/null || true
systemctl daemon-reload
systemctl enable --now mochaglass-login-sync.path
systemctl start mochaglass-login-sync.service
journalctl -u mochaglass-login-sync.service -n 2 --no-pager -o cat
echo "Fatto: da ora la schermata di accesso segue sfondo e accento."
echo "Per toglierlo: sudo $SRC/install-sync.sh --remove"
