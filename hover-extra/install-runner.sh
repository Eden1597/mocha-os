#!/bin/bash
# Registra appunti, emoji e timer come ricerca di Hover/KRunner (runner D-Bus, parte su richiesta).
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
mkdir -p ~/.local/share/krunner/dbusplugins ~/.local/share/dbus-1/services
cat > ~/.local/share/krunner/dbusplugins/mochaglass-extra.desktop <<EOT
[Desktop Entry]
Name=Appunti, emoji e timer di Mocha OS
Comment=appunti [testo], :emoji, timer 10 min
X-KDE-ServiceTypes=Plasma/Runner
Type=Service
Icon=edit-paste
X-KDE-PluginInfo-Name=mochaglass-extra
X-KDE-PluginInfo-Version=1.0
X-KDE-PluginInfo-License=GPL
X-KDE-PluginInfo-EnabledByDefault=true
X-Plasma-API=DBus
X-Plasma-Runner-Min-Letter-Count=2
X-Plasma-DBusRunner-Service=org.cristiano.mochaglass.extra
X-Plasma-DBusRunner-Path=/runner
X-Plasma-Request-Actions-Once=true
X-Plasma-Runner-Unique-Results=true
EOT
cat > ~/.local/share/dbus-1/services/org.cristiano.mochaglass.extra.service <<EOT
[D-BUS Service]
Name=org.cristiano.mochaglass.extra
Exec=/usr/bin/python3 $HERE/runner.py
EOT
# i file li trova già questo servizio, con la frase del documento: quello di KDE farebbe da doppione senza frase
kwriteconfig6 --file krunnerrc --group Plugins --key baloosearchEnabled false
echo "installato: runner mochaglass-extra"
