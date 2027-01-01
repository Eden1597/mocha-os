# Mocha OS 1.4.1 — immagine live installabile (Fedora 45 KDE + Mocha OS + Calamares)
# lingua di partenza: quella vera si sceglie nel menu di avvio (mocha-live.sh) e poi nell'installatore
lang en_US.UTF-8 --addsupport=it_IT.UTF-8,es_ES.UTF-8,de_DE.UTF-8,fr_FR.UTF-8,pt_BR.UTF-8
keyboard --vckeymap=us --xlayouts=us
timezone Etc/UTC
selinux --enforcing
firewall --enabled --service=mdns,kdeconnect
xconfig --startxonboot
zerombr
clearpart --all
part / --size 16384 --fstype ext4
services --enabled=NetworkManager,plasmalogin
network --bootproto=dhcp --device=link --activate
# senza password finta: chpasswd ora rifiuta quelle che non sono cifrate davvero
rootpw --lock
shutdown

# i nomi «iso-…» non devono coincidere con le fonti del PC che costruisce: Anaconda le lascerebbe spente
url --metalink=https://mirrors.fedoraproject.org/metalink?repo=fedora-45&arch=x86_64
repo --name=iso-updates --metalink=https://mirrors.fedoraproject.org/metalink?repo=updates-released-f45&arch=x86_64
# RPM Fusion: driver NVIDIA, Wi-Fi Broadcom, accelerazione video, codec. Sulla ISO c'è solo la configurazione
# delle fonti: driver e codec li propongono il Benvenuto e «Driver», e si installano solo se lo si chiede.
repo --name=iso-rpmfusion-free --mirrorlist=https://mirrors.rpmfusion.org/mirrorlist?repo=free-fedora-45&arch=x86_64
repo --name=iso-rpmfusion-free-updates --mirrorlist=https://mirrors.rpmfusion.org/mirrorlist?repo=free-fedora-updates-released-45&arch=x86_64
repo --name=iso-rpmfusion-nonfree --mirrorlist=https://mirrors.rpmfusion.org/mirrorlist?repo=nonfree-fedora-45&arch=x86_64
repo --name=iso-rpmfusion-nonfree-updates --mirrorlist=https://mirrors.rpmfusion.org/mirrorlist?repo=nonfree-fedora-updates-released-45&arch=x86_64

# Darkly (stile delle finestre) e Panel Colorizer (vetro della barra): non sono in Fedora
repo --name=iso-darkly --baseurl=https://download.copr.fedorainfracloud.org/results/deltacopy/darkly/fedora-45-x86_64/
repo --name=iso-colorizer --baseurl=https://download.copr.fedorainfracloud.org/results/peridot-augustus/plasma-panel-colorizer/fedora-45-x86_64/
# il pacchetto di Mocha OS, costruito da costruisci.sh
repo --name=mocha-locale --baseurl=file:///var/tmp/mocha-iso/repo --cost=1

%packages
@^kde-desktop-environment
@fonts
@hardware-support
@multimedia
kernel
kernel-modules
kernel-modules-extra
dracut-live
# controlla la chiavetta all'avvio: senza, la voce del menu si blocca
isomd5sum
livesys-scripts
grub2-efi-x64
grub2-efi-x64-cdboot
shim-x64
syslinux
btrfs-progs
plasma-login-manager
plymouth-plugin-script
calamares

# Mocha OS e ciò che le serve
mocha-os
mocha-os-login
mocha-testata
darkly
plasma-panel-colorizer
python3-pyside6
python3-gobject
python3-dbus
python3-pillow
python3-cryptography
kf6-prison
restic
avahi
nss-mdns
qt6-qtwebengine
qt6-qttools
layer-shell-qt
kscreen
librsvg2-tools
ImageMagick
ffmpeg-free
playerctl
# Cattura lunga e testo rapido
ydotool
pipewire-utils
pulseaudio-utils
wl-clipboard
spectacle
poppler-utils
ghostscript
qpdf
qrencode
jq
ddcutil
tesseract
tesseract-langpack-ita
tesseract-langpack-spa
tesseract-langpack-deu
tesseract-langpack-fra
tesseract-langpack-por
rsms-inter-fonts
jetbrains-mono-fonts
aajohan-comfortaa-fonts

# programmi scelti: gli altri li propone il Benvenuto
firefox
kitty
dolphin
gwenview
haruna
okular
elisa-player
merkuro
kdepim-runtime
kate
kcalc
ark
kde-connect
libreoffice-writer
libreoffice-calc
libreoffice-impress
# le sei lingue di Mocha OS: dizionari, programmi e LibreOffice
langpacks-en
langpacks-it
langpacks-es
langpacks-de
langpacks-fr
langpacks-pt_BR
libreoffice-langpack-it
libreoffice-langpack-es
libreoffice-langpack-de
libreoffice-langpack-fr
libreoffice-langpack-pt-BR

# driver: fonti già configurate, firmware, avvio sicuro per i driver NVIDIA, controller
rpmfusion-free-release
rpmfusion-nonfree-release
fwupd
mokutil
steam-devices

# punti di ripristino
snapper
libdnf5-plugin-actions
btrfs-assistant

# marchi: chi distribuisce Fedora insieme ad altro deve togliere questi tre pacchetti e usare quelli neutri
generic-logos
generic-release
generic-release-notes
-fedora-logos
-fedora-release*
# lo portava fedora-release: senza, l'accesso remoto SSH nascerebbe acceso
redhat-systemd-presets-desktop

# codec coperti da brevetti: nella ISO no (RPM Fusion li aggiunge ai gruppi), li propone il Benvenuto
-mesa-va-drivers-freeworld
-intel-media-driver
-gstreamer1-plugins-bad-freeworld
-gstreamer1-plugins-ugly
-libheif-freeworld
-libavcodec-freeworld
-vlc-plugins-freeworld
-fdk-aac
-libfreeaptx
-pipewire-codec-aptx
-libva-intel-driver

# l'utente lo crea l'installatore, la guida è quella di Mocha OS
-plasma-setup
-plasma-welcome
-plasma-welcome-fedora
-@admin-tools
# solo i programmi scelti: niente posta, giochi, masterizzatore e doppioni portati da Fedora KDE
-@kde-apps
-@kde-media
-@kde-pim
-kwrite
-konsole
-krfb
-krdp
-kdebugsettings
-kjournald
-khelpcenter
-abrt-desktop
-gnome-abrt
# solo per vecchi processori Intel: sugli altri dà un errore a ogni avvio
-mcelog
%end

%post --nochroot --erroronfail
# Anaconda dice in ANA_INSTALL_PATH dove sta il nuovo sistema: se manca ci si ferma, o si scriverebbe sul PC
set -eu
R="${ANA_INSTALL_PATH:?}"
[ -d "$R/usr/share/mochaos" ] && ! [ "$R" -ef / ]
install -D -m 755 /var/tmp/mocha-iso/mocha-primo-avvio.sh "$R/usr/libexec/mocha-primo-avvio"
install -D -m 755 /var/tmp/mocha-iso/mocha-live.sh "$R/usr/libexec/mocha-live"
install -D -m 755 /var/tmp/mocha-iso/mocha-installa.sh "$R/usr/libexec/mocha-installa"
cp -r /var/tmp/mocha-iso/calamares "$R/var/tmp/mocha-calamares"
# animazione di avvio e menu GRUB (il tema del menu lo copia in /boot l'installatore)
mkdir -p "$R/usr/share/mochaos/avvio" "$R/usr/share/plymouth/themes"
cp -r /var/tmp/mocha-iso/avvio/grub "$R/usr/share/mochaos/avvio/"
cp -r /var/tmp/mocha-iso/avvio/plymouth/mochaglass "$R/usr/share/plymouth/themes/"
install -D -m 755 /var/tmp/mocha-iso/avvio/firma/mochaos-firma "$R/usr/libexec/mochaos-firma"
install -D -m 644 /var/tmp/mocha-iso/avvio/firma/mochaos-firma.service "$R/etc/systemd/system/mochaos-firma.service"
install -D -m 644 /var/tmp/mocha-iso/avvio/firma/chiusura.conf "$R/etc/systemd/system/plymouth-quit.service.d/mochaos.conf"
install -D -m 755 /var/tmp/mocha-iso/avvio/99-mochaos.install "$R/etc/kernel/install.d/99-mochaos.install"
install -D -m 755 /var/tmp/mocha-iso/avvio/41_mochaos "$R/etc/grub.d/41_mochaos"
# password del disco cifrato chiesta nella lingua scelta (dracut la mette nell'avvio)
cp -r /var/tmp/mocha-iso/avvio/dracut/90mochaos-password "$R/usr/lib/dracut/modules.d/"
printf 'add_dracutmodules+=" mochaos-password "\n' > "$R/etc/dracut.conf.d/mochaos-password.conf"
# fonti degli aggiornamenti fuori da Fedora: i «repo» qui sopra valgono solo mentre si costruisce
install -m 644 /var/tmp/mocha-iso/fonti/*.repo "$R/etc/yum.repos.d/"
# fuori dal menu le voci tecniche, per tutti gli utenti
install -m 755 /var/tmp/mocha-iso/app-nascoste.sh "$R/var/tmp/app-nascoste.sh"
# Flathub, per il Benvenuto e Mocha Store (da qui: dentro il nuovo sistema la rete può non esserci)
mkdir -p "$R/etc/flatpak/remotes.d"
curl -fsSL --retry 3 -o "$R/etc/flatpak/remotes.d/flathub.flatpakrepo" https://dl.flathub.org/repo/flathub.flatpakrepo
%end

%post
set -x
cat > /etc/sysconfig/livesys <<'LIVE'
livesys_session="kde"
LIVE
systemctl enable livesys.service livesys-late.service

# impostazioni iniziali per ogni nuovo utente (sessione live compresa)
cp -rT /usr/share/mochaos/config-predefinita /etc/skel

# solo nella sessione live: icona dell'installatore, niente Benvenuto
cat > /etc/systemd/system/mocha-live.service <<'U'
[Unit]
Description=Mocha OS: sessione di prova
ConditionKernelCommandLine=rd.live.image
After=livesys.service
Before=plasmalogin.service display-manager.service
[Service]
Type=oneshot
ExecStart=/usr/libexec/mocha-live
[Install]
WantedBy=multi-user.target
U
# solo nel sistema installato, una volta: punti di ripristino e schermata di accesso
cat > /etc/systemd/system/mocha-primo-avvio.service <<'U'
[Unit]
Description=Mocha OS: primo avvio
ConditionKernelCommandLine=!rd.live.image
ConditionPathExists=!/var/lib/mochaos/primo-avvio-fatto
After=local-fs.target
Before=plasmalogin.service display-manager.service
[Service]
Type=oneshot
ExecStart=/usr/libexec/mocha-primo-avvio
[Install]
WantedBy=multi-user.target
U
systemctl enable mocha-live.service mocha-primo-avvio.service

# installatore: marchio, Btrfs (serve ai punti di ripristino)
mkdir -p /usr/share/calamares/branding /etc/calamares/modules
cp -r /var/tmp/mocha-calamares/branding/mocha /usr/share/calamares/branding/
cp /var/tmp/mocha-calamares/settings.conf /etc/calamares/settings.conf
cp /var/tmp/mocha-calamares/modules/*.conf /etc/calamares/modules/
cp -r /var/tmp/mocha-calamares/lavori/* /usr/lib64/calamares/modules/
# le traduzioni ufficiali con qualche frase corretta (Calamares le preferisce alle sue)
mkdir -p /usr/share/calamares/lang
install -m 644 /var/tmp/mocha-calamares/lang/*.qm /usr/share/calamares/lang/
python3 /var/tmp/mocha-calamares/lang/frasi-python.py /usr/share/locale || true
rm -rf /var/tmp/mocha-calamares

# schermata di avvio di Mocha OS, col tempo di finire l'animazione; nel menu, le nostre voci
plymouth-set-default-theme mochaglass
systemctl enable mochaos-firma.service
chmod -x /etc/grub.d/30_uefi-firmware
# file sorvegliati: con molte app aperte i 128 di serie finiscono e le app nuove smettono di accorgersi delle modifiche
printf 'fs.inotify.max_user_instances = 1024\n' > /etc/sysctl.d/60-mochaos-inotify.conf

MOCHA_APPLICAZIONI=/usr/local/share/applications bash /var/tmp/app-nascoste.sh
rm -f /var/tmp/app-nascoste.sh

# tastiera anche per la sessione grafica e la console (Anaconda qui imposta solo la mappa vecchia); la lingua scelta la cambia
grep -q '^XKBLAYOUT=' /etc/vconsole.conf 2>/dev/null || echo 'XKBLAYOUT="us"' >> /etc/vconsole.conf
mkdir -p /etc/X11/xorg.conf.d
printf 'Section "InputClass"\n    Identifier "system-keyboard"\n    MatchIsKeyboard "on"\n    Option "XkbLayout" "us"\nEndSection\n' > /etc/X11/xorg.conf.d/00-keyboard.conf

# il nome cambia, VERSION_ID resta quello di Fedora: serve agli aggiornamenti.
# Un aggiornamento di generic-release rimetterebbe i suoi file: si ricontrolla a ogni avvio.
cat > /usr/libexec/mocha-nome <<'N'
#!/bin/sh
# in generic-release questa riga non viene tradotta e «dnf copr enable» fallisce: senza, dnf usa la versione giusta
sed -i '/%{releasever}/d' /usr/share/dnf/plugins/copr.vendor.conf 2>/dev/null
grep -q '^ID=mochaos$' /usr/lib/os-release && exit 0
V="$(sed -n 's/^VERSION_ID="\{0,1\}\([0-9]*\).*/\1/p' /usr/lib/os-release)"
[ -n "$V" ] || exit 1
cat > /usr/lib/os-release.nuovo <<R
NAME="Mocha OS"
VERSION="1.4.1"
ID=mochaos
ID_LIKE=fedora
VERSION_ID=$V
PLATFORM_ID="platform:f$V"
PRETTY_NAME="Mocha OS 1.4.1"
LOGO=mochaglass-benvenuto
DEFAULT_HOSTNAME="mocha-os"
R
chmod 644 /usr/lib/os-release.nuovo && mv -f /usr/lib/os-release.nuovo /usr/lib/os-release
N
chmod 755 /usr/libexec/mocha-nome
/usr/libexec/mocha-nome
cat > /etc/systemd/system/mocha-nome.service <<'U'
[Unit]
Description=Mocha OS: nome del sistema
[Service]
Type=oneshot
ExecStart=/usr/libexec/mocha-nome
[Install]
WantedBy=multi-user.target
U
systemctl enable mocha-nome.service
echo "mocha-os" > /etc/hostname
# SSH spento: la regola che lo tiene spento può essere installata dopo openssh, che allora si è già acceso
systemctl disable sshd.service sshd.socket
# i registri li tiene già journald, e nessuno programma comandi con «at»
systemctl disable rsyslog.service atd.service || true
# firewall: le regole da PC di casa, che le portava fedora-release. Con quelle da server anche solo guardarne lo stato chiede la password
ln -sfn org.fedoraproject.FirewallD1.desktop.policy.choice /usr/share/polkit-1/actions/org.fedoraproject.FirewallD1.policy
ln -sfn org.fedoraproject.FirewallD1.desktop.rules.choice /usr/share/polkit-1/rules.d/org.fedoraproject.FirewallD1.rules
# ogni PC deve nascere con la sua identità, non con quella della macchina che costruisce
: > /etc/machine-id
rm -f /var/lib/systemd/random-seed /root/anaconda-ks.cfg /root/original-ks.cfg
# la cache delle librerie è già pronta: senza questo segno ldconfig la rifà a ogni avvio della chiavetta (22 secondi di schermo nero)
ldconfig
touch /etc/.updated /var/.updated
%end

%post --nochroot --erroronfail
# meglio nessuna ISO che una incompleta
R="${ANA_INSTALL_PATH:?}"
for f in usr/bin/mochaos-aggiorna usr/share/mochaos/payload/.local/share/mochaglass-tools/mt.py etc/skel/.config/kdeglobals \
         etc/systemd/system/multi-user.target.wants/mocha-primo-avvio.service etc/flatpak/remotes.d/flathub.flatpakrepo \
         usr/share/calamares/branding/mocha/branding.desc etc/calamares/settings.conf usr/libexec/mocha-installa \
         usr/lib64/calamares/modules/mochaboot/main.py usr/share/mochaos/avvio/grub/mochaglass/theme.txt \
         usr/share/plymouth/themes/mochaglass/mochaglass.script usr/lib64/plymouth/script.so usr/libexec/mochaos-firma \
         etc/systemd/system/graphical.target.wants/mochaos-firma.service etc/grub.d/41_mochaos \
         usr/bin/checkisomd5 usr/lib64/calamares/modules/mochafs/main.py \
         usr/lib/dracut/modules.d/90mochaos-password/mochaos-password etc/dracut.conf.d/mochaos-password.conf \
         usr/share/calamares/lang/calamares_it_IT.qm usr/share/calamares/lang/calamares_en.qm usr/share/calamares/lang/calamares_es.qm \
         usr/share/calamares/lang/calamares_de.qm usr/share/calamares/lang/calamares_fr.qm usr/share/calamares/lang/calamares_pt_BR.qm \
         usr/bin/ydotoold usr/lib/udev/rules.d/70-mochaos-uinput.rules \
         etc/yum.repos.d/_copr:copr.fedorainfracloud.org:deltacopy:darkly.repo \
         etc/yum.repos.d/_copr:copr.fedorainfracloud.org:peridot-augustus:plasma-panel-colorizer.repo; do
    # -L: i collegamenti dei servizi sono assoluti, visti da qui porterebbero al PC che costruisce
    [ -e "$R/$f" ] || [ -L "$R/$f" ] || { echo "MANCA $f"; exit 1; }
done
# niente marchi di Fedora, niente codec coperti da brevetti, SSH spento
for p in fedora-logos fedora-release-common fedora-release-notes; do
    ! rpm --root "$R" -q "$p" >/dev/null 2>&1 || { echo "DI TROPPO $p"; exit 1; }
done
FUSIONE="$(rpm --root "$R" -qa --qf '%{NAME}|%{VENDOR}\n' | grep '|RPM Fusion' | grep -vE '^rpmfusion-(non)?free-(release|appstream-data)' || true)"
[ -z "$FUSIONE" ] || { echo "DI TROPPO $FUSIONE"; exit 1; }
grep -q '^ID=mochaos$' "$R/usr/lib/os-release" || { echo "NOME DEL SISTEMA SBAGLIATO"; exit 1; }
readlink "$R/usr/share/polkit-1/rules.d/org.fedoraproject.FirewallD1.rules" | grep -q desktop || { echo "FIREWALL DA SERVER"; exit 1; }
[ ! -L "$R/etc/systemd/system/multi-user.target.wants/sshd.service" ] || { echo "SSH ACCESO"; exit 1; }
%end
