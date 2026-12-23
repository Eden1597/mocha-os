#!/bin/bash
# Messaggi dell'iPhone sul PC (SMS e iMessage via Bluetooth) con BlueFerry 0.9.1, GPL-2.0-or-later.
# Uso:  bash messaggi-iphone.sh            installa (chiede la password; riavvia solo il Bluetooth)
#       bash messaggi-iphone.sh --annulla  toglie tutto e rimette il Bluetooth com'era
# Da lanciare solo con l'iPhone in mano: cambia il servizio Bluetooth e può togliere il microfono alle cuffie Bluetooth.
set -euo pipefail
if [ "${1:-}" = --annulla ]; then
  sudo dnf remove blueferry-qt blueferry-backend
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
sleep 3; bluetoothctl power on || true
# Il vecchio abbinamento dell'iPhone va tolto da tutti e due i lati, altrimenti quello nuovo può fallire.
bluetoothctl devices Paired | while read -r _ m n; do
  case "$n" in *iPhone*) bluetoothctl remove "$m" >/dev/null && echo "Tolto dal PC il vecchio abbinamento: $n";; esac
done
cat <<'F'
Installato. Ora:
1. Sull'iPhone: Impostazioni › Bluetooth › ⓘ accanto a questo PC › Dissocia (se c'è). Poi resta su Bluetooth, con lo schermo acceso.
2. Sul PC apri BlueFerry, premi «Scan», scegli l'iPhone e premi «Pair».
3. Conferma quando i due schermi mostrano lo stesso codice (può metterci 15 secondi).
4. Sull'iPhone tocca ⓘ accanto al PC e accendi «Mostra notifiche messaggi» e «Sincronizza contatti».
Per togliere tutto: bash ~/.local/share/mochaglass-fixes/messaggi-iphone.sh --annulla
F
