#!/bin/bash
# Registra le modalita' come ricerca di Hover/KRunner (runner D-Bus, parte su richiesta).
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
mkdir -p ~/.local/share/krunner/dbusplugins ~/.local/share/dbus-1/services
cat > ~/.local/share/krunner/dbusplugins/mochaglass-modes.desktop <<EOT
[Desktop Entry]
Name=Modalità di Mocha OS
Comment=Accende e spegne Concentrazione, Gioco, Presentazione e Relax
X-KDE-ServiceTypes=Plasma/Runner
Type=Service
Icon=preferences-desktop-effects
X-KDE-PluginInfo-Name=mochaglass-modes
X-KDE-PluginInfo-Version=1.0
X-KDE-PluginInfo-License=GPL
X-KDE-PluginInfo-EnabledByDefault=true
X-Plasma-API=DBus
X-Plasma-Runner-Min-Letter-Count=2
X-Plasma-DBusRunner-Service=org.cristiano.mochaglass.modes
X-Plasma-DBusRunner-Path=/runner
X-Plasma-Request-Actions-Once=true
EOT
cat > ~/.local/share/dbus-1/services/org.cristiano.mochaglass.modes.service <<EOT
[D-BUS Service]
Name=org.cristiano.mochaglass.modes
Exec=/usr/bin/python3 $HERE/runner.py
EOT
echo "installato: runner mochaglass-modes"
