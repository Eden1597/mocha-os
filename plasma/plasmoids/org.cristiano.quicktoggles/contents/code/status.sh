#!/usr/bin/env bash
# Stato dei toggle in formato chiave=valore.
# status.sh barra    solo ciò che si vede nella barra (chiuso, ogni pochi secondi: deve costare poco)
# status.sh telefono iPhone e KDE Connect
# status.sh pc       tutto il resto · senza argomenti: tutto
P=${1:-tutto}
# senza Bluetooth nel PC bluetoothctl aspetta per sempre: non si chiama, e comunque mai oltre 3 secondi
BT=; for h in /sys/class/bluetooth/hci*; do [ -e "$h" ] && BT=1; done
RF=; grep -qsx bluetooth /sys/class/rfkill/*/type && RF=1      # spento col tasto del portatile: c'è ancora
blu() { [ -n "$BT" ] && timeout 3 bluetoothctl "$@" 2>/dev/null </dev/null; }
acceso() { [[ $(busctl --timeout=3 get-property "$@" 2>/dev/null) == *true ]]; }      # molto più leggero di nmcli e bluetoothctl
barra() {
  acceso org.freedesktop.NetworkManager /org/freedesktop/NetworkManager org.freedesktop.NetworkManager WirelessEnabled && echo wifi=enabled || echo wifi=disabled
  W=no; for n in /sys/class/net/*/phy80211; do [ -e "$n" ] && W=si; done; echo "wific=$W"
  C=no; for n in /sys/class/net/*/; do X=; [ -e "$n/device" ] && [ ! -e "$n/phy80211" ] && read -r X 2>/dev/null <"$n/carrier"; [ "$X" = 1 ] && C=si; done; echo "cavo=$C"
  B=off; for h in /sys/class/bluetooth/hci*; do [ -e "$h" ] && [[ $h != *:* ]] && acceso org.bluez "/org/bluez/${h##*/}" org.bluez.Adapter1 Powered && B=on; done; echo "bt=$B"
  [ -n "$BT$RF" ] && echo btc=si || echo btc=no
  echo "vol=$(wpctl get-volume @DEFAULT_AUDIO_SINK@ 2>/dev/null)"
  VPN= A=off      # la prima VPN dell'elenco, e se è attiva
  # nmcli costa più di tutto il resto: se non c'è nessuna VPN lo si richiede solo quando le connessioni salvate cambiano
  D=/etc/NetworkManager/system-connections R=/run/NetworkManager/system-connections S=${XDG_RUNTIME_DIR:-/tmp}/mocha-senza-vpn
  if [ ! -e "$S" ] || [ "$D" -nt "$S" ] || [ "$R" -nt "$S" ]; then
    if L=$(nmcli -t -f NAME,TYPE,ACTIVE con show 2>/dev/null); then
      while read -r r; do case $r in *:vpn:*|*:wireguard:*) A=${r##*:}; VPN=${r%:*}; VPN=${VPN%:*}; VPN=${VPN//\\:/:}; [ "$A" = yes ] && A=on || A=off; break;; esac; done <<<"$L"
      [ -n "$VPN" ] && rm -f "$S" || : >"$S"
    fi
  fi
  echo "vpnname=$VPN"; echo "vpn=$A"
}
altro() {
  echo "ssid=$(nmcli -t -f NAME,TYPE con show --active 2>/dev/null | grep ':802-11-wireless$' | head -1 | cut -d: -f1)"
  echo "btdev=$(blu devices Connected | head -1 | cut -d' ' -f3-)"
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
  # iPhone (Bluetooth) e KDE Connect insieme: nome, batteria, ultimo messaggio
  python3 "$HOME/.local/share/mochaglass-tools/tools/telefono.py" stato 2>/dev/null
}
case "$P" in
  barra) barra;;
  telefono) telefono;;
  pc) barra; altro;;
  *) barra; altro; telefono;;
esac
