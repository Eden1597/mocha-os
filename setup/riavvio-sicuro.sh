#!/bin/bash
# Mocha OS: riavvio che non si blocca più.
#   sudo bash ~/.local/share/mochaglass-fixes/riavvio-sicuro.sh
#
# Cosa succedeva (log del 15/12, avvio dopo un riavvio):
#   plymouth-quit.service va in timeout dopo 20 s, plymouthd resta vivo e tiene la scheda video
#   (kwin: "Failed to open /dev/dri/card1 (Device or resource busy)"): la schermata di accesso
#   non compare mai e serve lo spegnimento forzato. Succede solo dopo un riavvio "a caldo".
#   In più, al riavvio mochaglass-boot-sync rifaceva l'initramfs (1-2 minuti a schermo fermo).
#
# Cosa fa questo script:
#   1. se la schermata di avvio non si chiude entro 6 s, la chiude a forza prima dell'accesso;
#   2. ridisegna l'avvio col nuovo accento in sottofondo (10 minuti dopo l'ultimo cambio, a bassa
#      priorità) invece che durante lo spegnimento, così spegni/riavvia sono immediati;
set -eu
[ "$(id -u)" = 0 ] || { echo "Lancialo con sudo"; exit 1; }

# 1. Plymouth che non si chiude
mkdir -p /etc/systemd/system/plymouth-quit.service.d /etc/systemd/system/plasmalogin.service.d
cat > /etc/systemd/system/plymouth-quit.service.d/mochaglass.conf <<'EOF'
[Service]
# Mocha OS: non aspettare 20 s una schermata di avvio bloccata
TimeoutSec=8
EOF
cat > /etc/systemd/system/plasmalogin.service.d/mochaglass-plymouth.conf <<'EOF'
[Service]
# Mocha OS: se plymouthd e' ancora vivo tiene la scheda video e l'accesso non compare: chiudilo
ExecStartPre=-/bin/sh -c 'pgrep -x plymouthd >/dev/null || exit 0; timeout 6 /usr/bin/plymouth quit; sleep 0.5; pkill -9 -x plymouthd; exit 0'
EOF

# 2. Ridisegno dell'avvio in sottofondo
cat > /usr/local/libexec/mochaglass-boot-sync-wait <<'EOF'
#!/bin/bash
# aspetta che l'accento resti fermo 10 minuti, poi ridisegna l'avvio a bassa priorita'
F=@MOCHAOS_HOME@/.local/share/mochaglass-accent/current
while :; do
    age=$(( $(date +%s) - $(stat -c %Y "$F" 2>/dev/null || echo 0) ))
    [ "$age" -ge 600 ] && break
    sleep $(( 600 - age + 5 ))
done
exec nice -n 19 ionice -c 3 /usr/local/libexec/mochaglass-boot-sync
EOF
chmod 755 /usr/local/libexec/mochaglass-boot-sync-wait
cat > /etc/systemd/system/mochaglass-boot-sync-bg.service <<'EOF'
[Unit]
Description=Mocha OS: ridisegna l'avvio col nuovo accento (in sottofondo)

[Service]
Type=oneshot
ExecStart=/usr/local/libexec/mochaglass-boot-sync-wait
EOF
cat > /etc/systemd/system/mochaglass-boot-sync-bg.path <<'EOF'
[Unit]
Description=Mocha OS: segue il colore d'accento per l'avvio

[Path]
PathChanged=@MOCHAOS_HOME@/.local/share/mochaglass-accent/current
Unit=mochaglass-boot-sync-bg.service

[Install]
WantedBy=multi-user.target
EOF
# allo spegnimento resta solo come rete di sicurezza, ma con un tetto di 60 s
mkdir -p /etc/systemd/system/mochaglass-boot-sync.service.d
cat > /etc/systemd/system/mochaglass-boot-sync.service.d/limite.conf <<'EOF'
[Service]
TimeoutStopSec=60
TimeoutStopFailureMode=terminate
EOF

systemctl daemon-reload
systemctl enable --now mochaglass-boot-sync-bg.path
echo "Fatto. Al prossimo riavvio la schermata di accesso compare anche se l'avvio si inceppa."
