#!/usr/bin/env bash
# Azioni dei toggle: action.sh <nome> [valore]
t() { python3 "$HOME/.local/share/mochaglass-lingue/lingua.py" "$@" 2>/dev/null || echo "$1"; }       # il testo nella lingua del PC
case "$1" in
  wifi)    [ "$2" = on ] && nmcli radio wifi on || nmcli radio wifi off ;;
  bt)      if [ "$2" = on ]; then rfkill unblock bluetooth; sleep 0.5; timeout 8 bluetoothctl power on; else timeout 8 bluetoothctl power off; fi ;;
  night)   kwriteconfig6 --file kwinrc --group NightColor --key Active "$2"
           busctl --user call org.kde.KWin /KWin org.kde.KWin reconfigure ;;
  profile) busctl set-property net.hadess.PowerProfiles /net/hadess/PowerProfiles net.hadess.PowerProfiles ActiveProfile s "$2" ;;
  caf)     if [ "$2" = on ]; then setsid -f systemd-inhibit --what=idle:sleep --who=QuickToggles --why=Caffeina sleep infinity >/dev/null 2>&1
           else pkill -f '^systemd-inhibit .*who=QuickToggles'; fi ;;
  mic)     wpctl set-mute @DEFAULT_AUDIO_SOURCE@ toggle ;;
  mute)    wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle ;;
  vol)     wpctl set-volume -l 1.0 @DEFAULT_AUDIO_SINK@ "$2"% ;;
  bri)     for p in $(busctl --user tree org.kde.ScreenBrightness --list 2>/dev/null | grep '/display[0-9]*$'); do
             M=$(busctl --user get-property org.kde.ScreenBrightness $p org.kde.ScreenBrightness.Display MaxBrightness | cut -d' ' -f2)
             busctl --user call org.kde.ScreenBrightness $p org.kde.ScreenBrightness.Display SetBrightness iu $(( M * $2 / 100 )) 0
           done ;;
  vpn)     [ "$2" = on ] && nmcli con up id "$3" || nmcli con down id "$3" ;;
  shot)    sleep 0.4; spectacle -r ;;
  # registrazione del riquadro scelto (Spectacle); se sta gia' registrando, la stessa richiesta la ferma
  rec)     sleep 0.4; setsid spectacle -R region >/dev/null 2>&1 & ;;
  # sfondi a rotazione: action.sh wall next | wall config <on|off> <minuti> [cartella]
  # il desktop che segue la giornata: action.sh day on/off
  day)     shift; python3 "$HOME/.local/share/mochaglass-accent/daycycle.py" "$@" >/dev/null ;;
  # modalità con un clic: action.sh mode <nome>|off
  mode)    setsid -f python3 "$HOME/.local/share/mochaglass-modes/modes.py" toggle "$2" >/dev/null 2>&1 ;;
  wall)    shift; python3 "$HOME/.local/share/mochaglass-accent/wallpapers.py" "$@" ;;
  lock)    loginctl lock-session ;;
  power)   busctl --user call org.kde.LogoutPrompt /LogoutPrompt org.kde.LogoutPrompt promptAll ;;
  open)    if [ "$2" = benessere ]; then exec bash "$0" mt benessere; fi
           setsid -f systemsettings "$2" >/dev/null 2>&1 ;;
  studio)  setsid -f python3 "$HOME/.local/share/mochaglass-studio/studio.py" ${2:+"$2"} >/dev/null 2>&1 ;;
  app)     setsid -f "$2" >/dev/null 2>&1 ;;
  mt)      shift; setsid -f python3 "$HOME/.local/share/mochaglass-tools/mt.py" "$@" >/dev/null 2>&1 ;;
  ls)      shift  # LocalSend, con gli eventuali file già selezionati per l'invio
           setsid -f flatpak run --file-forwarding org.localsend.localsend_app @@ "$@" @@ >/dev/null 2>&1 ;;
  # AirPlay: accende/spegne il ricevitore UxPlay
  mirror)  [ "$2" = on ] && systemctl --user start mochaglass-uxplay || systemctl --user stop mochaglass-uxplay ;;
  # finestra per comandare l'iPhone con mouse e tastiera del PC (Bluetooth)
  pad)     systemctl --user is-active -q mochaglass-iphonepad && systemctl --user stop mochaglass-iphonepad || systemctl --user start mochaglass-iphonepad ;;
  # KDE Connect: action.sh kc <comando> <id> [file...]
  kc)      ID="$3"
           case "$2" in
             ring)    kdeconnect-cli -d "$ID" --ring ;;
             ping)    kdeconnect-cli -d "$ID" --ping-msg "$(t "Ciao dal PC 👋")" ;;
             clip)    kdeconnect-cli -d "$ID" --send-clipboard ;;
             share)   shift 3
                      if [ $# -eq 0 ]; then
                        mapfile -t F < <(kdialog --title "$(t "Invia al telefono")" --multiple --separate-output --getopenfilename "$HOME" 2>/dev/null)
                        set -- "${F[@]}"
                      fi
                      for f in "$@"; do [ -n "$f" ] && kdeconnect-cli -d "$ID" --share "$f"; done ;;
             refresh) kdeconnect-cli --refresh ;;
             open)    setsid -f kdeconnect-app >/dev/null 2>&1 ;;
           esac ;;
esac
