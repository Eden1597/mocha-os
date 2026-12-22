#!/bin/bash
# Fotografa una finestra di Mocha OS in un desktop virtuale, separato da quello vero (circa 10 secondi).
# Uso: foto.sh FINESTRA.qml [DATI.py|-] [CARTELLA_USCITA]
# Esce un foglio unico, foglio.png: sfondo scuro, sfondo chiaro, apertura fotogramma per fotogramma.
# Gli errori del QML finiscono in errori.txt: deve essere vuoto.
Q=$(dirname "$(readlink -f "$0")")
if [ "$1" != --dentro ]; then
  F=$(readlink -f "$1"); D=${2:--}; [ "$D" != - ] && D=$(readlink -f "$D")
  O=${3:-$(mktemp -d)}; mkdir -p "$O"; O=$(readlink -f "$O"); rm -f "$O"/{scuro,chiaro}*.png "$O"/errori-*.txt
  for v in scuro chiaro; do
    timeout -k 2 40 dbus-run-session -- bash "$Q/foto.sh" --dentro "$F" "$D" "$O" $v >"$O/registro-$v.txt" 2>&1 </dev/null &
  done
  wait
  cat "$O"/errori-*.txt | grep -E '^QML:|Error|Traceback' | sort -u >"$O/errori.txt"
  if [ ! -f "$O/scuro.png" ] || [ ! -f "$O/chiaro.png" ]; then echo "Cattura non riuscita: guarda $O/registro-*.txt e $O/errori-*.txt"; exit 1; fi
  magick montage "$O/scuro.png" "$O/chiaro.png" -tile 2x1 -geometry 1000x+8+8 -background '#444' "$O/sopra.png"
  magick montage -label '%t' "$O"/scuro-*.png -tile 6x -geometry 330x+4+4 -background '#444' -fill white "$O/sotto.png"
  magick "$O/sopra.png" "$O/sotto.png" -background '#444' -append "$O/foglio.png"
  echo "$O/foglio.png"; echo "errori QML: $(wc -l <"$O/errori.txt")"; head -5 "$O/errori.txt"; exit 0
fi
F=$2 D=$3 O=$4 V=$5
# copia delle preferenze: il KWin di prova non scrive mai in quelle vere
export XDG_CONFIG_HOME=$(mktemp -d)
for c in kwinrc kdeglobals kwinrulesrc fontconfig; do cp -r "$HOME/.config/$c" "$XDG_CONFIG_HOME/" 2>/dev/null; done
export KWIN_SCREENSHOT_NO_PERMISSION_CHECKS=1 QT_NO_XDG_DESKTOP_PORTAL=1
S=mocha-foto-$$
kwin_wayland --virtual --width "${LARGO:-1280}" --height "${ALTO:-900}" --no-lockscreen --no-global-shortcuts --socket $S &
P=$!
for _ in $(seq 60); do [ -S "$XDG_RUNTIME_DIR/$S" ] && break; sleep 0.1; done
export WAYLAND_DISPLAY=$S QT_QPA_PLATFORM=wayland; unset DISPLAY
W="$HOME/.local/share/mochaglass-sfondi"
if [ $V = scuro ]; then B="${SFONDO_SCURO:-$W/Mocha OS - Eclissi.png}"; A=${ACCENTO_SCURO:-#b4befe}; else B="${SFONDO_CHIARO:-#f4f1ea}"; A=${ACCENTO_CHIARO:-#dfaa90}; fi
[ -f "$B" ] || case "$B" in \#*) ;; *) B=#14141f ;; esac
python3 "$Q/sfondo.py" "$B" & P="$P $!"
sleep 1.5
[ "$D" = - ] && D=
if [ $V = scuro ]; then python3 "$Q/cattura.py" "$O/scuro.png" 30 60 & C=$!; fi
MOCHA_ACCENTO=$A python3 "$Q/monta.py" "$F" $D 2>"$O/errori-$V.txt" & P="$P $!"
[ -n "$C" ] && wait $C
sleep 3
timeout 8 python3 "$Q/cattura.py" "$O/$V.png"
# tiene solo i fotogrammi in cui qualcosa cambia (l'apertura)
if [ $V = scuro ]; then
  prima=
  for x in "$O"/scuro-*.png; do
    if [ -n "$prima" ] && [ "$(magick compare -metric AE "$prima" "$x" null: 2>&1 | cut -d' ' -f1)" = 0 ]; then rm "$x"; else prima=$x; fi
  done
fi
kill $P 2>/dev/null; sleep 0.4; kill -9 $P 2>/dev/null
rm -rf "$XDG_CONFIG_HOME"
