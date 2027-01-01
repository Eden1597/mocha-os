# Mocha OS: pacchetto RPM.
# Copyright (C) 2026 Cristiano Fareri, creatore del progetto.
# Non si costruisce a mano: lo prepara setup/pacchetto/costruisci-rpm.sh, che scrive versione e data.
#
# Come funziona: il codice di Mocha vive nella home di ogni utente (~/.local/share/mochaglass-*),
# perché i suoi componenti scrivono lì anche colori, temi e preset generati. Il pacchetto installa
# una copia di riferimento in /usr/share/mochaos/payload, e «mochaos-aggiorna» la porta nelle home
# a ogni accesso, senza toccare quello che l'utente ha cambiato.

# la copia per le home deve restare identica al repository
%global __brp_mangle_shebangs_exclude_from ^/usr/share/mochaos/
%global __requires_exclude_from ^/usr/share/mochaos/payload/.*$
%global __provides_exclude_from ^/usr/share/mochaos/payload/.*$
%global _python_bytecompile_extra 0
%global __brp_check_rpaths %{nil}

Name:           mocha-os
Version:        @VERSIONE@
Release:        1%{?dist}
Summary:        Glass desktop for Fedora KDE Plasma: island bar, Studio, tools and widgets
Summary(it):    Desktop di vetro per Fedora KDE Plasma: barra a isola, Studio, strumenti e widget
Summary(es):    Escritorio de cristal para Fedora KDE Plasma: barra con isla, Studio, herramientas y widgets
Summary(de):    Gläserner Desktop für Fedora KDE Plasma: Leiste mit Insel, Studio, Werkzeuge und Widgets
Summary(fr):    Bureau de verre pour Fedora KDE Plasma : barre avec îlot, Studio, outils et widgets
Summary(pt_BR): Área de trabalho de vidro para Fedora KDE Plasma: barra com ilha, Studio, ferramentas e widgets
License:        GPL-3.0-or-later AND GPL-2.0-only AND LGPL-2.0-or-later AND MIT
Source0:        mocha-os-%{version}.tar.gz
BuildArch:      noarch

BuildRequires:  python3
BuildRequires:  systemd-rpm-macros

Requires:       plasma-workspace >= 6.8
Requires:       kwin
Requires:       layer-shell-qt
Requires:       qt6-qt5compat
Requires:       python3
Requires:       python3-pyside6
Requires:       python3-gobject
Requires:       python3-dbus
Requires:       python3-pillow
Requires:       patch
Requires:       polkit
Requires:       libnotify
Requires:       spectacle
Requires:       ImageMagick
Requires:       librsvg2-tools
Requires:       pulseaudio-utils
Requires:       pipewire-utils
Requires:       playerctl
# Cattura lunga e testo rapido: rotella e incolla al posto dell'utente
Requires:       ydotool
Requires:       wl-clipboard
Requires:       python3-cryptography
Requires:       kf6-prison
Requires:       restic
# il recinto dei programmi Windows; Wine lo scarica chi lo vuole, da «Programmi Windows»
Requires:       bubblewrap
Requires:       libsecret
Requires:       libgudev
Requires:       gnome-network-displays
Requires:       libimobiledevice
Requires:       usbmuxd
Requires:       iproute
Requires:       avahi
Requires:       qt6-qttools
# schermo e controllo dell'iPhone: ricevitore AirPlay (GPL-3.0, programma a parte), finestra, Bluetooth.
# Niente decodificatore H.264 fra le dipendenze: è coperto da brevetti e lo propone il Benvenuto.
Requires:       uxplay
Requires:       SDL3
Requires:       python3-cairo
Requires:       pango
Requires:       gstreamer1-plugins-base
Requires:       gstreamer1-plugins-bad-free
# fa usare al video dell'iPhone i codec aggiunti dal Benvenuto
Requires:       gstreamer1-plugin-libav
Requires:       bluez
Requires:       rsms-inter-fonts
Requires:       jetbrains-mono-fonts
Requires:       aajohan-comfortaa-fonts
Recommends:     kitty
Recommends:     elisa-player
Recommends:     okular
# calendario: kdepim-runtime tiene il calendario personale e gli account; senza, Merkuro resta vuoto
Recommends:     merkuro
Recommends:     kdepim-runtime
Recommends:     qt6-qtwebengine
# il solo pacchetto della lingua non porta il programma
Recommends:     tesseract
Recommends:     tesseract-langpack-ita
Recommends:     (tesseract-langpack-spa if langpacks-core-es)
Recommends:     (tesseract-langpack-deu if langpacks-core-de)
Recommends:     (tesseract-langpack-fra if langpacks-core-fr)
Recommends:     (tesseract-langpack-por if langpacks-core-pt_BR)
Recommends:     ocrmypdf
Recommends:     poppler-utils
Recommends:     ghostscript
Recommends:     qpdf
Recommends:     ffmpeg-free
Recommends:     ddcutil
# da Copr: stile delle finestre e vetro della barra
Recommends:     darkly
Recommends:     plasma-panel-colorizer
Recommends:     python3-anthropic
Recommends:     polkit-kde
Recommends:     mocha-os-login
# la barra in alto delle app: pacchetto a parte perché è compilato
Recommends:     mocha-testata
%{?systemd_requires}

%description
Mocha OS turns Fedora KDE Plasma into a glass desktop: a bar of capsules with a dynamic island,
a menu that follows the time of day, a control center, widgets that give advice, its own tools
(color picker, mixer, "Why is it slow?", Mocha TV...), Mocha AI, and Mocha Studio to customize it all.

After installation, at every sign-in "mochaos-aggiorna" brings the new version into the home folder:
files changed by the user stay theirs.

Mocha OS is a project created by Cristiano Fareri. Copyright (C) 2026 Cristiano Fareri.
Parts by other authors remain theirs: the list is in CREDITS.md.

%description -l it
Mocha OS trasforma Fedora KDE Plasma in un desktop di vetro: barra a capsule con un'isola
dinamica, menu «Momenti», centro di controllo, widget che danno consigli, strumenti propri
(contagocce, mixer, «Perché è lento?», Mocha TV…), Mocha AI e Mocha Studio per personalizzare tutto.

Dopo l'installazione, a ogni accesso «mochaos-aggiorna» porta la versione nuova nella home:
i file modificati dall'utente restano suoi.

Mocha OS è un progetto creato da Cristiano Fareri. Copyright (C) 2026 Cristiano Fareri.
I componenti di altri autori restano loro: l'elenco è in CREDITS.md.

%description -l es
Mocha OS convierte Fedora KDE Plasma en un escritorio de cristal: barra de cápsulas con una isla
dinámica, un menú que sigue el momento del día, centro de control, widgets que dan consejos,
herramientas propias, Mocha AI y Mocha Studio para personalizarlo todo.

Tras la instalación, en cada inicio de sesión «mochaos-aggiorna» lleva la versión nueva a la carpeta
personal: los archivos que ha cambiado el usuario siguen siendo suyos.

Mocha OS es un proyecto creado por Cristiano Fareri. Copyright (C) 2026 Cristiano Fareri.
Los componentes de otros autores siguen siendo suyos: la lista está en CREDITS.md.

%description -l de
Mocha OS macht aus Fedora KDE Plasma einen gläsernen Desktop: eine Leiste aus Kapseln mit dynamischer
Insel, ein Menü, das der Tageszeit folgt, ein Kontrollzentrum, Widgets mit Tipps, eigene Werkzeuge,
Mocha AI und Mocha Studio, um alles anzupassen.

Nach der Installation bringt "mochaos-aggiorna" bei jeder Anmeldung die neue Version in den
persönlichen Ordner: Vom Benutzer geänderte Dateien bleiben erhalten.

Mocha OS ist ein Projekt von Cristiano Fareri. Copyright (C) 2026 Cristiano Fareri.
Teile anderer Autoren bleiben deren Eigentum: Die Liste steht in CREDITS.md.

%description -l fr
Mocha OS transforme Fedora KDE Plasma en un bureau de verre : une barre de capsules avec un îlot
dynamique, un menu qui suit le moment de la journée, un centre de contrôle, des widgets qui donnent
des conseils, ses propres outils, Mocha AI et Mocha Studio pour tout personnaliser.

Après l'installation, « mochaos-aggiorna » apporte à chaque ouverture de session la nouvelle version
dans le dossier personnel : les fichiers modifiés par l'utilisateur restent les siens.

Mocha OS est un projet créé par Cristiano Fareri. Copyright (C) 2026 Cristiano Fareri.
Les éléments d'autres auteurs restent les leurs : la liste est dans CREDITS.md.

%description -l pt_BR
O Mocha OS transforma o Fedora KDE Plasma em uma área de trabalho de vidro: barra de cápsulas com uma
ilha dinâmica, um menu que acompanha o momento do dia, central de controle, widgets que dão conselhos,
ferramentas próprias, Mocha AI e Mocha Studio para personalizar tudo.

Depois da instalação, a cada entrada o «mochaos-aggiorna» leva a versão nova para a pasta pessoal:
os arquivos alterados pelo usuário continuam sendo dele.

Mocha OS é um projeto criado por Cristiano Fareri. Copyright (C) 2026 Cristiano Fareri.
Os componentes de outros autores continuam sendo deles: a lista está em CREDITS.md.

%package login
Summary:        Mocha OS sign-in screen, matching the lock screen
Summary(it):    Schermata di accesso di Mocha OS, uguale alla schermata di blocco
Summary(es):    Pantalla de inicio de sesión de Mocha OS, igual que la de bloqueo
Summary(de):    Anmeldebildschirm von Mocha OS, passend zum Sperrbildschirm
Summary(fr):    Écran de connexion de Mocha OS, identique à l'écran de verrouillage
Summary(pt_BR): Tela de entrada do Mocha OS, igual à tela de bloqueio
Requires:       %{name} = %{version}-%{release}
Requires:       plasma-login-manager

%description login
Plasma's sign-in program uses the clock, the password field and the glass buttons of Mocha OS.
It follows by itself the style, colors and wallpaper of the first user's lock screen.
If something goes wrong, the standard sign-in program starts by itself.

%description login -l it
Il programma di accesso di Plasma usa l'orologio, il campo password e i pulsanti di vetro di
Mocha OS. Si allinea da solo allo stile, ai colori e allo sfondo della schermata di blocco del
primo utente. Se qualcosa non va, riparte da solo il programma di accesso standard.

%description login -l es
El programa de inicio de sesión de Plasma usa el reloj, el campo de contraseña y los botones de cristal
de Mocha OS. Sigue solo el estilo, los colores y el fondo de la pantalla de bloqueo del primer usuario.
Si algo falla, se abre solo el programa de inicio de sesión estándar.

%description login -l de
Das Anmeldeprogramm von Plasma nutzt die Uhr, das Passwortfeld und die gläsernen Tasten von Mocha OS.
Es folgt von selbst dem Stil, den Farben und dem Hintergrund des Sperrbildschirms des ersten Benutzers.
Wenn etwas nicht klappt, startet von selbst das normale Anmeldeprogramm.

%description login -l fr
Le programme de connexion de Plasma utilise l'horloge, le champ du mot de passe et les boutons de verre
de Mocha OS. Il suit tout seul le style, les couleurs et le fond de l'écran de verrouillage du premier
utilisateur. En cas de problème, le programme de connexion standard s'ouvre tout seul.

%description login -l pt_BR
O programa de entrada do Plasma usa o relógio, o campo de senha e os botões de vidro do Mocha OS.
Ele acompanha sozinho o estilo, as cores e o fundo da tela de bloqueio do primeiro usuário.
Se algo der errado, o programa de entrada padrão abre sozinho.

%prep
%autosetup -n mocha-os-%{version}

%build
# niente da compilare: Python, QML e script

%install
# percorso fisso: in un pacchetto noarch %{_libdir} varrebbe /usr/lib
python3 setup/pacchetto/prepara.py . %{buildroot} %{version} /usr/lib64

%post
%systemd_post mochaos-iphone-rete.service
udevadm control --reload >/dev/null 2>&1 || :
udevadm trigger --sysname-match=uinput >/dev/null 2>&1 || :
%systemd_user_post mochaos-aggiorna.service mochaos-aggiorna.path

%posttrans
/usr/libexec/mochaos-sistema >/dev/null 2>&1 || :

%preun
%systemd_preun mochaos-iphone-rete.service
%systemd_user_preun mochaos-aggiorna.service mochaos-aggiorna.path

%post login
# la schermata di accesso segue la lockscreen del primo utente (UID da 1000)
u=$(getent passwd | awk -F: '$3 >= 1000 && $3 < 60000 { print $1; exit }')
systemctl daemon-reload >/dev/null 2>&1 || :
if [ -n "$u" ]; then
    systemctl enable "mochaos-login-sync@$u.path" >/dev/null 2>&1 || :
    systemctl restart "mochaos-login-sync@$u.path" >/dev/null 2>&1 || :
    /usr/libexec/mochaos-login-sync "$u" >/dev/null 2>&1 || :
fi

%preun login
if [ $1 -eq 0 ]; then
    for p in $(systemctl list-unit-files --no-legend 'mochaos-login-sync@*.path' 2>/dev/null | awk '{ print $1 }'); do
        systemctl disable --now "$p" >/dev/null 2>&1 || :
    done
    for p in /etc/systemd/system/multi-user.target.wants/mochaos-login-sync@*.path; do
        [ -e "$p" ] && systemctl disable --now "$(basename "$p")" >/dev/null 2>&1 || :
    done
fi

%files
%license LICENSE LICENSES/*
%doc README.md README.it.md CHANGELOG.md CHANGELOG.it.md CHANGELOG.en.md INSTALL.md INSTALL.it.md CREDITS.md CREDITS.it.md docs/index.html docs/index.it.html
%{_bindir}/mochaos
%{_bindir}/mochaos-aggiorna
%{_datadir}/plasma/look-and-feel/org.cristiano.mochaglass
%{_datadir}/plasma/desktoptheme/MochaGlass
%{_datadir}/color-schemes/CatppuccinMochaGlass.colors
%{_datadir}/icons/Colloid-Dark
%{_datadir}/icons/Colloid-Light
%{_datadir}/icons/catppuccin-mocha-lavender-cursors
%{_datadir}/icons/MochaAccent
%{_datadir}/icons/hicolor/scalable/apps/mochaglass*
%{_datadir}/icons/MochaAccent-cursors
%dir %{_datadir}/mochaos
%{_datadir}/mochaos/VERSION
%{_datadir}/mochaos/payload
%{_datadir}/mochaos/config-predefinita
%{_datadir}/mochaos/avvio-1.0
%{_datadir}/mochaos/avvio-1.3
%{_libexecdir}/mochaos-sistema
%{_userunitdir}/mochaos-passaggio.service
%{_userunitdir}/mochaos-aggiorna.service
%{_userunitdir}/mochaos-aggiorna-sessione.service
%{_userunitdir}/mochaos-aggiorna.path
%{_userunitdir}/mochaos-primo-avvio.service
%{_userunitdir}/mochaos-poco-spazio.service
%{_userunitdir}/plasma-kwin_wayland.service.wants
%{_userunitdir}/plasma-login-kwin_wayland.service.wants
%{_userunitdir}/plasma-plasmashell.service.d/moch*.conf
%{_userunitdir}/plasma-kwin_wayland.service.d/moch*.conf
%{_userunitdir}/plasma-ksplash.service.d/moch*.conf
%{_userunitdir}/plasma-polkit-agent.service.d/mochaos.conf
%{_userpresetdir}/80-mochaos.preset
%{_udevrulesdir}/70-mochaos-uinput.rules
%{_libexecdir}/mochaos-iphone-rete
%{_unitdir}/mochaos-iphone-rete.service
%{_datadir}/polkit-1/rules.d/60-mochaos-iphone.rules

%files login
%{_datadir}/mochaos/greeter-qml
%{_libexecdir}/mochaos-login-sync
%{_libexecdir}/mochaos-accesso
%{_unitdir}/mochaos-login-sync@.service
%{_unitdir}/mochaos-login-sync@.path
%dir %{_userunitdir}/plasma-login.service.d
%{_userunitdir}/plasma-login.service.d/mochaos.conf

%changelog
* @DATA_RPM@ Mocha OS <mocha-os@users.noreply.github.com> - @VERSIONE@-1
- Version @VERSIONE@: what's new is in /usr/share/doc/mocha-os/CHANGELOG.en.md (Italian: CHANGELOG.it.md)
