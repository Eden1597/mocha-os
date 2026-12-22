#!/bin/bash
# Mocha OS — lavori della notte del 22/12/2026 che chiedono la password. Uso:
#   sudo bash ~/.local/share/mochaglass-fixes/mattina-2212.sh
set -u
[ "$(id -u)" = 0 ] || { echo "Lancialo con sudo"; exit 1; }

echo "== 1/3  Avvio: la schermata iniziale, se si blocca, si chiude in 7 secondi invece di 22"
mkdir -p /etc/systemd/system/plymouth-quit.service.d /etc/systemd/system/plasmalogin.service.d
cat > /etc/systemd/system/plymouth-quit.service.d/mochaglass.conf <<'X'
[Service]
# Mocha OS: tempo per finire l'animazione finale (4,5 s), ma senza restare bloccati
TimeoutSec=6
X
cat > /etc/systemd/system/plasmalogin.service.d/mochaglass-plymouth.conf <<'X'
[Service]
# Mocha OS: se plymouthd e' ancora vivo tiene la scheda video e l'accesso non compare: chiudilo
ExecStartPre=-/bin/sh -c 'pgrep -x plymouthd >/dev/null || exit 0; timeout 1 /usr/bin/plymouth quit; pkill -9 -x plymouthd; exit 0'
X
systemctl daemon-reload && echo "   ok (si vede al prossimo riavvio)"

echo "== 2/3  Più file sorvegliabili dalle app (erano 128 in tutto)"
echo 'fs.inotify.max_user_instances = 1024' > /etc/sysctl.d/60-mochaos-inotify.conf
sysctl -q -p /etc/sysctl.d/60-mochaos-inotify.conf && echo "   ok"

echo "== 3/3  Cancello le copie vecchie che contengono i cookie di Mocha TV"
for f in /var/tmp/mocha-iso/out/Mocha-OS-1.0.iso /var/tmp/mocha-iso/repo/mocha-os-1.0-1.fc45.noarch.rpm; do
    [ -f "$f" ] && rm -f -- "$f" && echo "   tolto $f"
done
D=/usr/share/mochaos/payload/.local/share/mochaglass-tv
[ -d "$D" ] && [ ! -L "$D" ] && rm -rf -- /usr/share/mochaos/payload/.local/share/mochaglass-tv && echo "   tolto $D"
echo "Fatto."
