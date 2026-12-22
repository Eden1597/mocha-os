#!/bin/bash
# Mocha OS: posizione precisa per il meteo automatico.
# GeoClue confronta le reti Wi-Fi vicine con BeaconDB (archivio libero, senza account):
# in citta' la precisione passa da ~25 km (solo indirizzo Internet) a decine/centinaia di metri.
# A BeaconDB vanno gli identificativi delle reti Wi-Fi vicine, niente che identifichi te.
# Da lanciare con: sudo bash geoclue-wifi.sh        (per tornare indietro: sudo bash geoclue-wifi.sh remove)
set -e
F=/etc/geoclue/conf.d/90-mochaglass-beacondb.conf
if [ "$(id -u)" != 0 ]; then echo "Serve sudo: sudo bash $0"; exit 1; fi
if [ "${1:-}" = remove ]; then rm -f "$F"; systemctl restart geoclue 2>/dev/null || true; echo "Tolto: posizione solo da indirizzo Internet."; exit 0; fi
mkdir -p /etc/geoclue/conf.d
cat > "$F" <<EOT
# Mocha OS: posizione da Wi-Fi tramite BeaconDB (https://beacondb.net)
[wifi]
enable=true
url=https://api.beacondb.net/v1/geolocate
EOT
chmod 644 "$F"
systemctl restart geoclue 2>/dev/null || true
echo "Fatto: GeoClue usa il Wi-Fi con BeaconDB."
