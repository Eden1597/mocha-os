#!/usr/bin/env bash
# Stato dei toggle in formato chiave=valore.
# status.sh barra    solo ciò che si vede nella barra (chiuso, ogni pochi secondi: deve costare poco)
# status.sh telefono KDE Connect (lento: circa 2 secondi)
# status.sh pc       tutto il resto · senza argomenti: tutto
P=${1:-tutto}
barra() {
  echo "wifi=$(nmcli -t radio wifi 2>/dev/null)"
  bluetoothctl show 2>/dev/null | grep -q 'Powered: yes' && echo bt=on || echo bt=off
  echo "vol=$(wpctl get-volume @DEFAULT_AUDIO_SINK@ 2>/dev/null)"
  VPN=$(nmcli -t -f NAME,TYPE con show 2>/dev/null | grep ':vpn$' | head -1 | cut -d: -f1)
  echo "vpnname=$VPN"
  nmcli -t -f NAME con show --active 2>/dev/null | grep -qxF "$VPN" && [ -n "$VPN" ] && echo vpn=on || echo vpn=off
}
altro() {
  echo "ssid=$(nmcli -t -f NAME,TYPE con show --active 2>/dev/null | grep ':802-11-wireless$' | head -1 | cut -d: -f1)"
  echo "btdev=$(bluetoothctl devices Connected 2>/dev/null | head -1 | cut -d' ' -f3-)"
  echo "night=$(kreadconfig6 --file kwinrc --group NightColor --key Active)"
  echo "profile=$(busctl get-property net.hadess.PowerProfiles /net/hadess/PowerProfiles net.hadess.PowerProfiles ActiveProfile 2>/dev/null | cut -d'"' -f2)"
  echo "mic=$(wpctl get-volume @DEFAULT_AUDIO_SOURCE@ 2>/dev/null)"
  BD=$(busctl --user tree org.kde.ScreenBrightness --list 2>/dev/null | grep -m1 '/display[0-9]*$')
  echo "bri=$(busctl --user get-property org.kde.ScreenBrightness "$BD" org.kde.ScreenBrightness.Display Brightness 2>/dev/null | cut -d' ' -f2)"
  pgrep -f '^systemd-inhibit .*who=QuickToggles' >/dev/null && echo caf=on || echo caf=off
  echo "pad=$(systemctl --user is-active mochaglass-iphonepad 2>/dev/null | grep -qx active && echo on || echo off)"
  # registrazione dello schermo in corso con Spectacle
  pw-cli ls Node 2>/dev/null | grep -q 'node.name = "spectacle"' && echo "rec=1" || echo "rec=0"
  echo "mirror=$(systemctl --user is-active mochaglass-uxplay 2>/dev/null)"
  python3 "$HOME/.local/share/mochaglass-accent/daycycle.py" brief 2>/dev/null
  python3 "$HOME/.local/share/mochaglass-modes/modes.py" status 2>/dev/null
  cat "$HOME/.local/state/mochaglass-benessere/breve" 2>/dev/null     # «Acqua e pause»: ben=, bent=
}
telefono() {
  # KDE Connect: primo dispositivo associato
  KCID=$(kdeconnect-cli -l --id-only 2>/dev/null | head -1)
  if [ -n "$KCID" ]; then
    KP=/modules/kdeconnect/devices/$KCID
    kcget() { gdbus call --session --dest org.kde.kdeconnect --object-path "$1" --method org.freedesktop.DBus.Properties.Get "$2" "$3" 2>/dev/null | sed -E "s/^\(<'?//; s/'?>,\)$//"; }
    echo "kcid=$KCID"
    echo "kcname=$(kcget $KP org.kde.kdeconnect.device name)"
    echo "kctype=$(kcget $KP org.kde.kdeconnect.device type)"
    echo "kcreach=$(kcget $KP org.kde.kdeconnect.device isReachable)"
    echo "kcbat=$(kcget $KP/battery org.kde.kdeconnect.device.battery charge)"
    echo "kccharging=$(kcget $KP/battery org.kde.kdeconnect.device.battery isCharging)"
  fi
}
case "$P" in
  barra) barra;;
  telefono) telefono;;
  pc) barra; altro;;
  *) barra; altro; telefono;;
esac
