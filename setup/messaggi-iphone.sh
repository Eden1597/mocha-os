#!/bin/bash
# Messaggi dell'iPhone sul PC (SMS e iMessage via Bluetooth) con BlueFerry 0.9.1, GPL-2.0-or-later.
# Uso:  bash messaggi-iphone.sh            installa (chiede la password; riavvia solo il Bluetooth)
#       bash messaggi-iphone.sh --annulla  toglie tutto e rimette il Bluetooth com'era
# Da lanciare solo con l'iPhone in mano: cambia il servizio Bluetooth e può togliere il microfono alle cuffie Bluetooth.
set -euo pipefail
if [ "${1:-}" = --annulla ]; then
  sudo dnf remove blueferry-qt blueferry-backend
  rm -f ~/.local/bin/blueferry-qt ~/.local/share/applications/io.weirdware.BlueFerry.{Qt,Tray}.desktop
  sudo systemctl daemon-reload; sudo systemctl restart bluetooth
  echo "Tolto. Sull'iPhone: Impostazioni › Bluetooth › ⓘ accanto al PC › Dissocia."; exit 0
fi
V=0.9.1; B="https://github.com/erikwb/blueferry/releases/download/v$V"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT; cd "$T"
curl -fLO "$B/blueferry-backend-$V-1.fc45.noarch.rpm" -fLO "$B/blueferry-qt-$V-1.fc45.noarch.rpm"
sha256sum -c <<'S'
40a64d7ef0afa2b02c16e88c0741c4e193c050380e9ab199f30e3e450ace427a  blueferry-backend-0.9.1-1.fc45.noarch.rpm
90fa0adb58470f6629bea87258954be8a094075fe04ae20bc5f5dfac4c7ed323  blueferry-qt-0.9.1-1.fc45.noarch.rpm
S
chmod 755 "$T"
sudo dnf install ./blueferry-backend-$V-1.fc45.noarch.rpm ./blueferry-qt-$V-1.fc45.noarch.rpm
sudo systemctl daemon-reload; sudo systemctl restart bluetooth
# Tutto passa dalla finestra «Telefono»: niente seconda app nel menu, e gli avvisi aprono lì la conversazione.
mkdir -p ~/.local/bin ~/.local/share/applications
cat > ~/.local/bin/blueferry-qt <<'F'
#!/bin/sh
# Mocha OS: gli avvisi dei messaggi aprono la conversazione in «Telefono», non nella finestra di BlueFerry (/usr/bin/blueferry-qt).
exec python3 "$HOME/.local/share/mochaglass-tools/mt.py" telefono "$@"
F
chmod +x ~/.local/bin/blueferry-qt
cat > ~/.local/share/applications/io.weirdware.BlueFerry.Qt.desktop <<'F'
[Desktop Entry]
# Mocha OS: gli avvisi portano il nome e l'icona di «Telefono»; nel menu resta una voce sola.
Type=Application
Name=Telefono
Icon=mochaglass-ponte
Exec=blueferry-qt %u
NoDisplay=true
StartupNotify=true
F
cat > ~/.local/share/applications/io.weirdware.BlueFerry.Tray.desktop <<'F'
[Desktop Entry]
# Mocha OS: una voce sola nel menu, «Telefono».
Type=Application
Name=Icona di BlueFerry
Icon=io.weirdware.BlueFerry
Exec=blueferry-tray
NoDisplay=true
F
sleep 3; bluetoothctl power on || true
# Il vecchio abbinamento dell'iPhone va tolto da tutti e due i lati, altrimenti quello nuovo può fallire.
bluetoothctl devices Paired | while read -r _ m n; do
  case "$n" in *iPhone*) bluetoothctl remove "$m" >/dev/null && echo "Tolto dal PC il vecchio abbinamento: $n";; esac
done
echo "Installato. Apri «Telefono», scegli iPhone e premi «Cerca l'iPhone»: ti guida la finestra."
echo "Per togliere tutto: bash ~/.local/share/mochaglass-fixes/messaggi-iphone.sh --annulla"
