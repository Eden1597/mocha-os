#!/bin/bash
# Mocha OS — pulizia del sistema (12/12/2026).
# Uso:  sudo bash ~/.local/share/mochaglass-fixes/cleanup-system.sh
# Prima fa una snapshot: se qualcosa non ti piace, la ripristini da Btrfs Assistant.
#
#  1. toglie Hyprland e DankMaterialShell (desktop alternativo installato il 6/12, non usato)
#     e i loro repository COPR
#  2. toglie Discover (sostituito da Mocha Store, e il suo avviso doppiava il widget aggiornamenti)
#  3. toglie il tema Lavanda e il suo COPR (non usato: il login e' Plasma Login, i temi sono Mocha OS)
#  4. l'avvio non aspetta piu' la rete prima del desktop (circa 5-6 secondi in meno)
set -uo pipefail

[ "$(id -u)" = 0 ] || { echo "Lancialo con sudo: sudo bash $0"; exit 1; }

echo "==> 0/4 Snapshot di sicurezza"
if snapper -c root list >/dev/null 2>&1; then
    snapper -c root create -c number -u important=yes -d "Mocha OS: prima della pulizia" && echo "    fatta"
else
    echo "    snapper non configurato: lancia prima snapshots-setup.sh"; exit 1
fi

echo "==> 1/4 Hyprland e DankMaterialShell"
PKGS=$(rpm -qa --qf '%{NAME}\n' | grep -E '^(hyprland|hyprland-guiutils|hypr(cursor|graphics|lang|toolkit|utils|wire)|aquamarine|xdg-desktop-portal-hyprland|dms|dms-cli|dux-search|quickshell|matugen)$' | sort -u)
[ -n "$PKGS" ] && dnf5 -y remove $PKGS || echo "    gia' tolti"
for c in lionheartp/Hyprland duxlabs/dms duxlabs/dux-repo; do dnf5 -y copr remove "$c" 2>/dev/null || true; done

echo "==> 2/4 Discover"
DPKGS=$(rpm -qa --qf '%{NAME}\n' | grep -E '^plasma-discover' | sort -u)
[ -n "$DPKGS" ] && dnf5 -y remove $DPKGS || echo "    gia' tolto"

echo "==> 3/4 Tema Lavanda"
rpm -q lavanda-kde-theme >/dev/null 2>&1 && dnf5 -y remove lavanda-kde-theme || echo "    gia' tolto"
dnf5 -y copr remove ruojiner/lavanda-kde-theme 2>/dev/null || true

echo "==> 4/4 Avvio senza attesa della rete"
systemctl disable NetworkManager-wait-online.service 2>/dev/null && echo "    fatto"

echo
echo "Pulizia finita. Repository COPR rimasti:"
dnf5 copr list 2>/dev/null
echo "Se qualcosa non va: Btrfs Assistant > snapshot 'Mocha OS: prima della pulizia'."
