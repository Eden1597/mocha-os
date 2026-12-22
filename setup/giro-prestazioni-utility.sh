#!/bin/bash
# Mocha OS — prestazioni e utility. Lancialo una volta con:
#   sudo bash ~/.local/share/mochaglass-fixes/giro-prestazioni-utility.sh
# Prima fa una snapshot (si torna indietro con snapper), poi:
#  1. memoria compressa zstd + impostazioni della memoria adatte a zram
#  2. scheduler veloce del kernel (sched_ext, scx_lavd) che la modalita' Gioco accende da sola
#  3. menu di avvio nascosto (Shift all'avvio per vederlo)
#  4. controllo d'integrita' mensile del disco (Btrfs scrub)
#  5. strumenti: ydotool (testo rapido), ocrmypdf e qpdf (strumenti PDF)
set -e
[ "$(id -u)" = 0 ] || { echo "Lancialo con sudo"; exit 1; }
U=${SUDO_USER:-cristiano}

echo "== Snapshot di sicurezza"
snapper -c root create -t single -c important -d "Mocha OS: prima di prestazioni e utility" || true

echo "== 1. Memoria compressa (zram zstd) e memoria virtuale"
cat > /etc/systemd/zram-generator.conf <<'Z'
# Mocha OS: zstd comprime circa il doppio di lzo-rle a parita' di memoria usata
[zram0]
zram-size = min(ram, 8192)
compression-algorithm = zstd
Z
cat > /etc/sysctl.d/99-mochaglass.conf <<'S'
# Mocha OS: valori consigliati quando lo swap e' solo zram (in RAM, compresso)
vm.swappiness = 180
vm.watermark_boost_factor = 0
vm.watermark_scale_factor = 125
vm.page-cluster = 0
S
sysctl --system >/dev/null
systemctl daemon-reload
swapoff /dev/zram0 2>/dev/null || true
systemctl restart systemd-zram-setup@zram0.service
swapon --show

echo "== 2. Scheduler veloce (sched_ext)"
dnf5 -y install scx-scheds scx-tools
cat > /etc/polkit-1/rules.d/49-mochaglass-scx.rules <<R
// Mocha OS: la modalita' Gioco puo' accendere/spegnere lo scheduler veloce senza password
polkit.addRule(function(action, subject) {
    if (action.id.indexOf("org.scx.Loader") == 0 && subject.user == "$U" && subject.local && subject.active)
        return polkit.Result.YES;
});
R
systemctl enable --now scx_loader.service || true

echo "== 3. Menu di avvio nascosto"
grub2-editenv - set menu_auto_hide=1

echo "== 4. Controllo mensile del disco"
systemctl enable --now btrfs-scrub.timer

echo "== 5. Strumenti"
dnf5 -y install ydotool ocrmypdf qpdf
cat > /etc/udev/rules.d/70-mochaglass-uinput.rules <<'D'
# Mocha OS: testo rapido (ydotool) puo' scrivere nella sessione dell'utente seduto al PC
KERNEL=="uinput", SUBSYSTEM=="misc", TAG+="uaccess", OPTIONS+="static_node=uinput"
D
udevadm control --reload-rules
udevadm trigger --name-match=uinput || true
# il servizio utente che incolla i testi rapidi parte appena c'e' ydotool
sudo -u "$U" XDG_RUNTIME_DIR=/run/user/$(id -u "$U") systemctl --user start mochaglass-ydotool.service || true

echo
echo "Fatto. Controlla tu: zram $(cat /sys/block/zram0/comp_algorithm | grep -o '\[[a-z0-9-]*\]'), swappiness $(sysctl -n vm.swappiness)"
echo "Lo scheduler veloce parte da solo con la modalita' Gioco. Il nuovo avvio rapido si vede dal prossimo riavvio."
