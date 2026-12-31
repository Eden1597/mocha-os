#!/bin/bash
# Mocha OS — snapshot automatiche del sistema prima degli aggiornamenti (Btrfs + snapper).
# Da lanciare UNA volta con:  sudo bash ~/.local/share/mochaglass-fixes/snapshots-setup.sh
# Si puo' rilanciare senza danni: rifa' solo cio' che manca.
#
# Cosa fa:
#  1. installa snapper (le snapshot), il plugin "actions" di dnf5 (snapshot prima/dopo ogni dnf)
#     e Btrfs Assistant (app grafica per vedere e ripristinare le snapshot)
#  2. crea la configurazione "root" solo per il sistema (/): la tua /home NON viene toccata,
#     quindi un ripristino non fa mai perdere i tuoi file
#  3. tiene al massimo 10 snapshot normali e 6 "importanti", cancellando da solo le vecchie
#  4. permette al tuo utente di creare snapshot senza password (serve a Mocha Store)
t() { python3 "$(dirname "$(readlink -f "$0")")/../mochaglass-lingue/lingua.py" "$@" 2>/dev/null || echo "$1"; }       # il testo nella lingua del PC
set -euo pipefail

[ "$(id -u)" = 0 ] || { echo "$(t "Lancialo con sudo: sudo bash {0}" "$0")"; exit 1; }
USR="${SUDO_USER:-}"
[ -n "$USR" ] && [ "$USR" != root ] || { echo "$(t "Lancialo dal tuo utente, con sudo davanti.")"; exit 1; }
[ "$(findmnt -no FSTYPE /)" = btrfs ] || { echo "$(t "Il disco del sistema non è Btrfs: niente da fare.")"; exit 1; }

echo "$(t "==> 1/5 Pacchetti")"
dnf5 -y install snapper libdnf5-plugin-actions btrfs-assistant

echo "$(t "==> 2/5 Copie del sistema")"
if [ ! -f /etc/snapper/configs/root ]; then
    snapper -c root create-config /
fi
snapper -c root set-config \
    "ALLOW_USERS=$USR" "SYNC_ACL=yes" \
    "NUMBER_CLEANUP=yes" "NUMBER_LIMIT=10" "NUMBER_LIMIT_IMPORTANT=6" "NUMBER_MIN_AGE=1800" \
    "TIMELINE_CREATE=no" "TIMELINE_CLEANUP=yes" \
    "EMPTY_PRE_POST_CLEANUP=yes"
# la cartella delle snapshot non va indicizzata da locate/Baloo
if [ -f /etc/updatedb.conf ] && ! grep -q '\.snapshots' /etc/updatedb.conf; then
    sed -i 's|^PRUNENAMES = "|PRUNENAMES = ".snapshots |' /etc/updatedb.conf || true
fi

echo "$(t "==> 3/5 Una copia prima e dopo ogni aggiornamento")"
mkdir -p /etc/dnf/libdnf5-plugins/actions.d
cat > /etc/dnf/libdnf5-plugins/actions.d/snapper.actions <<'ACT'
# Mocha OS: snapshot "pre" e "post" attorno a ogni transazione dnf5 (esempio ufficiale di dnf5)
pre_transaction::::/usr/bin/sh -c echo\ "tmp.cmd=$(ps\ -o\ command\ --no-headers\ -p\ '${pid}')"
pre_transaction::::/usr/bin/sh -c echo\ "tmp.snapper_pre_number=$(snapper\ -c\ root\ create\ -t\ pre\ -c\ number\ -p\ -d\ '${tmp.cmd}')"
post_transaction::::/usr/bin/sh -c [\ -n\ "${tmp.snapper_pre_number}"\ ]\ &&\ snapper\ -c\ root\ create\ -t\ post\ -c\ number\ --pre-number\ "${tmp.snapper_pre_number}"\ -d\ "${tmp.cmd}"\ ;\ echo\ tmp.snapper_pre_number\ ;\ echo\ tmp.cmd
ACT
if [ -f /etc/dnf/libdnf5-plugins/actions.conf ]; then
    sed -i 's/^enabled *=.*/enabled = 1/' /etc/dnf/libdnf5-plugins/actions.conf
fi

echo "$(t "==> 4/5 Pulizia automatica delle copie vecchie")"
systemctl enable --now snapper-cleanup.timer
systemctl disable --now snapper-timeline.timer 2>/dev/null || true

echo "$(t "==> 5/5 Prima copia")"
snapper -c root create -c number -u important=yes -d "Mocha OS: configurazione iniziale"

echo
snapper -c root list
echo
echo "$(t "Fatto. Le copie si creano da sole prima di ogni aggiornamento (dnf e Mocha Store).")"
echo "$(t "Per vederle o ripristinarle apri «Btrfs Assistant» dal menu.")"
