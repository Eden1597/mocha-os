#!/bin/bash
# banco.sh SCENA…  un solo KWin virtuale (due schermi 1600x1000), app vere, casa e preferenze finte. SCHERMI=1|2 SFONDO=file|#colore DECO=…
Q="@MOCHAOS_HOME@/Documenti/Mocha Glass/Design Mocha/skills/design-mocha/scripts"
B=$(dirname "$(readlink -f "$0")"); T=${TMPDIR:-/tmp}/mocha-testata-banco; export B T Q
nostri(){ for e in /proc/[0-9]*/environ; do { tr '\0' '\n' <"$e" | grep -qxF "MOCHA_FOTO=$SEGNO"; } 2>/dev/null && { e=${e#/proc/}; echo "${e%/environ}"; }; done; }
pulisci(){ for i in 1 2 3 4 5; do p=$(nostri); [ -z "$p" ] && break; [ $i -lt 3 ] && kill $p 2>/dev/null || kill -9 $p 2>/dev/null; sleep .3; done; p=$(nostri); [ -z "$p" ] || echo "rimasti: $p"; rm -rf "$T"; }
if [ "$1" != --dentro ]; then
  exec 9>"$XDG_RUNTIME_DIR/mocha-foto.lock"; flock -w 200 9 || exit 1
  renice -n 15 -p $$ >/dev/null; SEGNO=testata-$$; rm -rf "$T"; mkdir -p "$T"/{cfg,cache,casa/.local/share} "$T"/casa/{Documenti,Immagini,Musica,Progetti}; trap pulisci EXIT
  touch "$T"/casa/{"Appunti di viaggio.md","Preventivo cucina.pdf"}
  for x in icons fonts color-schemes; do ln -s ~/.local/share/$x "$T/casa/.local/share/$x"; done
  for c in kwinrc kdeglobals darklyrc dolphinrc fontconfig kitty fastfetch plasma-localerc; do cp -r ~/.config/$c "$T/cfg/" 2>/dev/null; done
  sed -i 's/^background #1e1e2e/background #181825/;s/^background_opacity .*/background_opacity 0.74/' "$T"/cfg/kitty/*.conf
  kwriteconfig6 --file "$T/cfg/kwinrc" --group org.kde.kdecoration2 --key library "${DECO:-org.mochaos.testata}"
  env MOCHA_FOTO=$SEGNO XDG_CONFIG_HOME="$T/cfg" XDG_CACHE_HOME="$T/cache" QT_PLUGIN_PATH="${PLUG:-$B/prova}" XDG_STATE_HOME="$T/stato" QT_FORCE_STDERR_LOGGING=1 timeout -k 2 ${LIM:-90} dbus-run-session -- bash "$0" --dentro "$@" >$B/foto/registro.txt 2>&1 </dev/null 9>&- &
  wait $!; grep -iE 'testata|decoration|segfault|crash' $B/foto/registro.txt | head; exit
fi
shift; export KWIN_SCREENSHOT_NO_PERMISSION_CHECKS=1 QT_NO_XDG_DESKTOP_PORTAL=1; S=mocha-foto-testata-$$
kwin_wayland --virtual --width 1600 --height 1000 --output-count ${SCHERMI:-1} --no-lockscreen --no-global-shortcuts --socket $S & KW=$!; trap 'kill $KW' EXIT
for _ in $(seq 60); do [ -S "$XDG_RUNTIME_DIR/$S" ] && break; sleep .1; done
export WAYLAND_DISPLAY=$S QT_QPA_PLATFORM=wayland; unset DISPLAY QT_WAYLAND_RECONNECT
python3 "$Q/sfondo.py" "${SFONDO:-$HOME/.local/share/mochaglass-accent/span/tema/bosco/notte/span-696c26b10ea1-0.jpg}" & sleep 1.2
foto(){ python3 "$Q/cattura.py" "$B/foto/$1.png" ${2:-} ${3:-}; }
js(){ echo "const W=workspace.windowList(); const di=c=>W.filter(w=>c.test(w.resourceClass)); $1" >$T/x.js; n=s$RANDOM; id=$(busctl --user call org.kde.KWin /Scripting org.kde.kwin.Scripting loadScript ss $T/x.js $n | awk '{print $2}'); busctl --user call org.kde.KWin /Scripting/Script$id org.kde.kwin.Script run >/dev/null; sleep ${2:-.7}; }
kitty_(){ HOME=$T/casa kitty -T "${1:-~}" -d $T/casa sh -c 'fastfetch; exec bash --norc' & }
dolphin_(){ HOME=$T/casa dolphin --new-window $T/casa & }
for s in "$@"; do source $B/scene/$s.sh; done
