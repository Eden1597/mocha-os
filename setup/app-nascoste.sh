#!/bin/bash
# Mocha OS: toglie dal menu e da Hover le voci che non servono o che Mocha sostituisce.
# Le app restano installate (si aprono ancora dai file, es. un .msi con Wine). Niente password.
#   bash app-nascoste.sh            nasconde
#   bash app-nascoste.sh --ripristina   le rimette tutte
LISTA="wine-mime-msi wine-notepad wine-oleview wine-regedit wine-uninstaller wine-wineboot wine-winecfg
wine-winefile wine-winemine wine-winhelp wine-wordpad winetricks org.kde.akonadiimportwizard
org.kde.kdebugsettings org.kde.kjournaldbrowser org.kde.kwalletmanager org.kde.kmenuedit org.kde.kcharselect
org.kde.kdeconnect.nonplasma org.kde.kdeconnect.sms calamares firewall-config org.kde.kwatchgnupg
org.kde.kleopatra kdesystemsettings org.kde.kinfocenter org.kde.merkuro.mail
btrfs-assistant org.kde.kaccounts-fedora-settings org.kde.drkonqi.coredump.gui
org.gnome.NetworkDisplays org.kde.kdeconnect.app"      # le usano «Trasmetti alla TV» e «Telefono»
D="${MOCHA_APPLICAZIONI:-$HOME/.local/share/applications}"      # la ISO lo usa per tutti gli utenti
mkdir -p "$D"
SEGNO="X-MochaOS-Nascosta=true"
for n in $LISTA; do
    src="/usr/share/applications/$n.desktop"; dst="$D/$n.desktop"
    if [ "${1:-}" = "--ripristina" ]; then
        grep -q "^$SEGNO" "$dst" 2>/dev/null && rm -f "$dst" && echo "rimessa: $n"
        continue
    fi
    [ -f "$src" ] || continue
    [ -f "$dst" ] && ! grep -q "^$SEGNO" "$dst" && continue      # file tuo: non lo tocco
    awk -v s="$SEGNO" '{print} /^\[Desktop Entry\]$/ && !d {print "NoDisplay=true"; print s; d=1}' "$src" \
        | grep -v -x -E "NoDisplay=false" > "$dst"
    echo "nascosta: $n"
done
update-desktop-database "$D" 2>/dev/null
kbuildsycoca6 >/dev/null 2>&1
