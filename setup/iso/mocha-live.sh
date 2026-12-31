#!/bin/bash
# Mocha OS, solo sessione live: apre la scelta «Prova o Installa», mette «Installa Mocha OS» nel dock e non mostra il Benvenuto.

# la lingua scelta nel menu di avvio (la prima voce, o un avvio senza scelta: inglese)
lingua=$(sed -n 's/.*\bmocha\.lingua=\([a-z]*\).*/\1/p' /proc/cmdline)
case "$lingua" in
    it) sistema=it_IT; tasti=it; console=it; zona=Europe/Rome ;;
    es) sistema=es_ES; tasti=es; console=es; zona=Europe/Madrid ;;
    de) sistema=de_DE; tasti=de; console=de-nodeadkeys; zona=Europe/Berlin ;;
    fr) sistema=fr_FR; tasti=fr; console=fr; zona=Europe/Paris ;;
    pt) sistema=pt_BR; tasti=br; console=br-abnt2; zona=America/Sao_Paulo ;;
    *)  lingua=en; sistema=en_US; tasti=us; console=us; zona=America/New_York ;;
esac
echo "LANG=$sistema.UTF-8" > /etc/locale.conf
printf 'KEYMAP="%s"\nXKBLAYOUT="%s"\n' "$console" "$tasti" > /etc/vconsole.conf
mkdir -p /etc/X11/xorg.conf.d
printf 'Section "InputClass"\n    Identifier "system-keyboard"\n    MatchIsKeyboard "on"\n    Option "XkbLayout" "%s"\nEndSection\n' "$tasti" > /etc/X11/xorg.conf.d/00-keyboard.conf
# l'ora e la città di partenza dell'installatore: con Internet le trova da solo, senza valgono queste
ln -sfn "../usr/share/zoneinfo/$zona" /etc/localtime
sed -i "s|^region:.*|region:                     \"${zona%%/*}\"|; s|^zone:.*|zone:                       \"${zona#*/}\"|" /etc/calamares/modules/locale.conf
# anche le scritte dello spegnimento
/usr/libexec/mochaos-login-sync liveuser "$lingua" >/dev/null 2>&1 || true

# il nome è quello che dà alla finestra l’installatore (io.calamares.calamares): così nel dock resta un'icona sola
mkdir -p /usr/local/share/applications
cat > /usr/local/share/applications/io.calamares.calamares.desktop <<'DESK'
[Desktop Entry]
Type=Application
Name=Install Mocha OS
Name[it]=Installa Mocha OS
Name[es]=Instalar Mocha OS
Name[de]=Mocha OS installieren
Name[fr]=Installer Mocha OS
Name[pt_BR]=Instalar o Mocha OS
Exec=/usr/libexec/mocha-installa
Icon=/usr/share/calamares/branding/mocha/logo.png
Terminal=false
Categories=System;
DESK
# l'installatore gira da amministratore ma disegna nella sessione di prova: il permesso vale solo per lui e solo qui
cat > /etc/sudoers.d/mocha-live <<'SUDO'
liveuser ALL=(root) NOPASSWD:SETENV: /usr/bin/calamares
SUDO
chmod 440 /etc/sudoers.d/mocha-live
casa=$(getent passwd liveuser | cut -d: -f6)
[ -n "$casa" ] && [ -d "$casa" ] || exit 0
install -d -o liveuser -g liveuser "$casa/.config" "$casa/.config/mochaglass" "$casa/.config/autostart"
sed -i 's/"launchers": "/&applications:io.calamares.calamares.desktop,/' /usr/share/plasma/look-and-feel/org.cristiano.mochaglass/contents/layouts/org.kde.plasma.desktop-layout.js \
    /usr/share/mochaos/payload/.local/share/plasma/look-and-feel/org.cristiano.mochaglass/contents/layouts/org.kde.plasma.desktop-layout.js
# lo script di Fedora sostituisce kwinrc con uno quasi vuoto: rimette quello di Mocha OS e tiene la sua riga (tastiera dell'installatore)
if [ -f /etc/skel/.config/kwinrc ]; then
    install -m 644 -o liveuser -g liveuser /etc/skel/.config/kwinrc "$casa/.config/kwinrc"
    printf '\n[Wayland]\nFollowLocale1=true\n' >> "$casa/.config/kwinrc"
fi
install -m 644 -o liveuser -g liveuser /dev/null "$casa/.config/mochaglass/benvenuto-visto"
cat > "$casa/.config/autostart/mocha-live.desktop" <<'DESK'
[Desktop Entry]
Type=Application
Name=Try or install Mocha OS
Name[it]=Prova o installa Mocha OS
Name[es]=Probar o instalar Mocha OS
Name[de]=Mocha OS testen oder installieren
Name[fr]=Essayer ou installer Mocha OS
Name[pt_BR]=Testar ou instalar o Mocha OS
Exec=mochaos live primo
X-KDE-autostart-phase=2
DESK
chown liveuser:liveuser "$casa/.config/autostart/mocha-live.desktop"
# durante l'installazione lo schermo non si blocca e il PC non si sospende
{
    for p in AC Battery LowBattery; do
        printf '[%s][Display]\nDimDisplayWhenIdle=false\nTurnOffDisplayWhenIdle=false\n\n[%s][SuspendAndShutdown]\nAutoSuspendAction=0\n\n' $p $p
    done
} > "$casa/.config/powerdevilrc"
printf '\n[Daemon]\nAutolock=false\nLockOnResume=false\n' >> "$casa/.config/kscreenlockerrc"
chown liveuser:liveuser "$casa/.config/powerdevilrc" "$casa/.config/kscreenlockerrc"

# disco cifrato: kpmcore chiede settori da 4096 ma Calamares arriva a fine disco, dove non sono allineati, e
# l'installazione si ferma. Solo qui, senza quell'opzione, la misura giusta la sceglie cryptsetup.
mkdir -p /run/mocha
cp /usr/bin/cryptsetup /run/mocha/cryptsetup
cat > /run/mocha/cryptsetup-senza-settore <<'C'
#!/bin/bash
a=()
while [ $# -gt 0 ]; do
    if [ "$1" = --sector-size ]; then shift; else a+=("$1"); fi
    shift
done
exec /run/mocha/cryptsetup "${a[@]}"
C
chmod 755 /run/mocha/cryptsetup-senza-settore
mount --bind /run/mocha/cryptsetup-senza-settore /usr/bin/cryptsetup
