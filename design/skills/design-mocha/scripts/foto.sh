#!/bin/bash
# Fotografa una finestra di Mocha OS in un desktop virtuale, separato da quello vero (circa 10 secondi).
# Uso: foto.sh FINESTRA.qml CARTELLA_USCITA [STATO.py …]
# Ogni STATO.py è un file di dati finti (vedi monta.py). Per ciascuno esce CARTELLA/STATO/foglio.png:
# sfondo scuro, sfondo chiaro, apertura fotogramma per fotogramma. Con più stati esce anche riassunto.png.
# La foto finale è scattata circa 4 secondi dopo l'avvio; i fotogrammi coprono i primi 1,8.
# Esce con 1 se una cattura manca o se il QML dà errori.
Q=$(dirname "$(readlink -f "$0")")
uno() {
  local F=$1 O=$2 D=$3 v
  mkdir -p "$O"; rm -f "$O"/{scuro,chiaro}*.png "$O"/{sopra,sotto,foglio}.png "$O"/errori*.txt "$O"/registro-*.txt
  for v in scuro chiaro; do
    timeout -k 2 40 dbus-run-session -- bash "$Q/foto.sh" --dentro "$F" "$D" "$O" $v >"$O/registro-$v.txt" 2>&1 </dev/null &
  done
  wait
  cat "$O"/errori-*.txt 2>/dev/null | grep -E '^QML:|Error|Traceback' | sort -u >"$O/errori.txt"
  if [ ! -f "$O/scuro.png" ] || [ ! -f "$O/chiaro.png" ] || ! ls "$O"/scuro-*.png >/dev/null 2>&1; then
    echo "CATTURA NON RIUSCITA: $O (guarda registro-*.txt e errori-*.txt)"; return 1
  fi
  magick montage "$O/scuro.png" "$O/chiaro.png" -tile 2x1 -geometry 1000x+8+8 -background '#444' "$O/sopra.png"
  magick montage -label '%t' "$O"/scuro-*.png -tile 6x -geometry 330x+4+4 -background '#444' -fill white "$O/sotto.png"
  magick "$O/sopra.png" "$O/sotto.png" -background '#444' -append "$O/foglio.png"
  echo "$O/foglio.png  errori QML: $(wc -l <"$O/errori.txt")"; head -5 "$O/errori.txt"
  [ ! -s "$O/errori.txt" ]
}
if [ "$1" != --dentro ]; then
  F=$(readlink -f "$1"); mkdir -p "$2"; U=$(readlink -f "$2"); shift 2; esito=0; fogli=()
  [ $# = 0 ] && set -- -
  while [ $# -gt 0 ]; do          # due stati per volta: di più rallenta il PC e falsa i tempi
    pid=()
    for D in "$1" "${2:-}"; do
      [ -z "$D" ] && continue
      n=$(basename "$D" .py); [ "$D" = - ] && n=finestra || D=$(readlink -f "$D")
      uno "$F" "$U/$n" "$D" & pid+=($!); fogli+=("$n")
    done
    for p in "${pid[@]}"; do wait $p || esito=1; done
    shift; [ $# -gt 0 ] && shift
  done
  if [ ${#fogli[@]} -gt 1 ]; then
    a=(); for n in "${fogli[@]}"; do [ -f "$U/$n/sopra.png" ] && a+=(-label "$n" "$U/$n/sopra.png"); done
    magick montage "${a[@]}" -tile 2x -geometry 1000x+6+6 -background '#444' -fill white -pointsize 28 "$U/riassunto.png" && echo "$U/riassunto.png"
  fi
  exit $esito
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
T0=$SECONDS
[ -n "$C" ] && wait $C
while [ $((SECONDS - T0)) -lt 4 ]; do sleep 0.1; done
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
