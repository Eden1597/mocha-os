#!/bin/bash
# Mocha OS — seconda pulizia del sistema (13/12/2026).
# Uso:  sudo bash ~/.local/share/mochaglass-fixes/cleanup-system-2.sh
# Prima fa una snapshot: se qualcosa non ti piace, la ripristini da Btrfs Assistant.
#
#  1. toglie ABRT (segnalatore di crash di Fedora: 4 servizi e un'icona sempre accesi)
#  2. toglie app doppie o mai usate: giochi KDE, KMail/Kontact/Akregator, NeoChat, Kamoso,
#     Qrca, KMouth, KRFB/KRDC (c'e' AnyDesk), Fedora Media Writer, benvenuto di Plasma.
#     RESTANO: KOrganizer/Akonadi (il widget calendario legge gli impegni da li'),
#     Elisa (lettore musicale predefinito), Dragon (unico lettore video), KWrite (unico editor).
#  3. spegne servizi senza hardware: ModemManager (niente modem), pcscd (smart card),
#     Stratis (sistema di dischi non usato)
set -uo pipefail

[ "$(id -u)" = 0 ] || { echo "Lancialo con sudo: sudo bash $0"; exit 1; }

echo "==> 0/3 Snapshot di sicurezza"
if snapper -c root list >/dev/null 2>&1; then
    snapper -c root create -c number -u important=yes -d "Mocha OS: prima della pulizia 2" && echo "    fatta"
else
    echo "    snapper non configurato: lancia prima snapshots-setup.sh"; exit 1
fi

echo "==> 1/3 ABRT"
A=$(rpm -qa --qf '%{NAME}\n' | grep -E '^(abrt|python3-abrt|gnome-abrt|libreport-plugin-(bugzilla|ureport))' | sort -u)
[ -n "$A" ] && dnf5 -y remove $A || echo "    gia' tolto"

echo "==> 2/3 App non usate"
WANT="kmahjongg kmines kpat kmouth qrca kamoso neochat krfb krfb-libs krdc krdc-libs akregator akregator-libs
kmail kmail-libs kmail-account-wizard kontact kontact-libs mediawriter plasma-welcome plasma-welcome-fedora"
P=""; for p in $WANT; do rpm -q "$p" >/dev/null 2>&1 && P="$P $p"; done
[ -n "$P" ] && dnf5 -y remove $P || echo "    gia' tolte"

echo "==> 3/3 Servizi senza hardware"
for u in ModemManager.service pcscd.socket pcscd.service stratisd.service; do
    systemctl disable --now "$u" 2>/dev/null && echo "    spento $u"
done

echo "==> extra: lettore di testo (OCR) per il menu di Dolphin"
rpm -q tesseract >/dev/null 2>&1 && echo "    gia' presente" || dnf5 -y install tesseract

echo
echo "Pulizia finita. Se qualcosa non va: Btrfs Assistant > snapshot 'Mocha OS: prima della pulizia 2'."
