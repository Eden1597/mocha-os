#!/bin/bash
# Fotografa una finestra di Mocha OS in un desktop virtuale, separato da quello vero (circa 20 secondi per stato).
# Uso: foto.sh FINESTRA.qml CARTELLA_USCITA [STATO.py …]
# Ogni STATO.py è un file di dati finti (vedi monta.py). Per ciascuno esce CARTELLA/STATO/foglio.png:
# sfondo scuro, sfondo chiaro, apertura fotogramma per fotogramma. Con più stati esce anche riassunto.png.
# La foto finale è scattata circa 4 secondi dopo l'avvio; i fotogrammi coprono i primi 1,8.
# Esce con 1 se una cattura manca, se il QML dà errori o se resta aperto qualche processo della prova.
#
# Accendere un desktop virtuale blocca per un attimo quello vero (60-110 ms, anche il mouse). Perciò se ne accende
# UNO SOLO per chiamata, per tutti gli stati e i due sfondi, a bassa priorità, e mai due foto.sh insieme.
# Alla fine si chiude tutto ciò che è nato nella prova: i servizi avviati dal suo D-Bus (knighttimed, portali,
# ksecretd) non muoiono con lui. Si riconoscono dal segno MOCHA_FOTO, che solo i nostri processi ereditano.
Q=$(dirname "$(readlink -f "$0")")

nostri() {      # processi che portano il segno di questa prova
  local e
  for e in /proc/[0-9]*/environ; do
    { tr '\0' '\n' <"$e" | grep -qxF "MOCHA_FOTO=$SEGNO"; } 2>/dev/null && { e=${e#/proc/}; echo "${e%/environ}"; }
  done
}
pulisci() {
  local p i
  for i in 1 2 3 4 5; do
    p=$(nostri); [ -z "$p" ] && break
    if [ $i -lt 3 ]; then kill $p 2>/dev/null; else kill -9 $p 2>/dev/null; fi
    sleep 0.4
  done
  rm -rf "$PREF"
  p=$(nostri); [ -z "$p" ] || { echo "RIMASTI APERTI: $p"; return 1; }
}
componi() {
  local O=$1
  cat "$O"/errori-*.txt 2>/dev/null | grep -E '^QML:|Error|Traceback' | sort -u >"$O/errori.txt"
  if [ ! -f "$O/scuro.png" ] || [ ! -f "$O/chiaro.png" ] || ! ls "$O"/scuro-*.png >/dev/null 2>&1; then
    echo "CATTURA NON RIUSCITA: $O (guarda registro.txt nella cartella d'uscita e errori-*.txt)"; return 1
  fi
  # tiene solo i fotogrammi in cui qualcosa cambia (l'apertura)
  local prima= x
  for x in "$O"/scuro-*.png; do
    if [ -n "$prima" ] && [ "$(magick compare -metric AE "$prima" "$x" null: 2>&1 | cut -d' ' -f1)" = 0 ]; then rm "$x"; else prima=$x; fi
  done
  magick montage "$O/scuro.png" "$O/chiaro.png" -tile 2x1 -geometry 1000x+8+8 -background '#444' "$O/sopra.png"
  magick montage -label '%t' "$O"/scuro-*.png -tile 6x -geometry 330x+4+4 -background '#444' -fill white "$O/sotto.png"
  magick "$O/sopra.png" "$O/sotto.png" -background '#444' -append "$O/foglio.png"
  echo "$O/foglio.png  errori QML: $(wc -l <"$O/errori.txt")"; head -5 "$O/errori.txt"
  [ ! -s "$O/errori.txt" ]
}

if [ "$1" != --dentro ]; then
  [ $# -ge 2 ] || { echo "Uso: foto.sh FINESTRA.qml CARTELLA_USCITA [STATO.py …]"; exit 1; }
  exec 9>"${XDG_RUNTIME_DIR:-/tmp}/mocha-foto.lock"
  flock -w 300 9 || { echo "Un'altra foto è ancora in corso."; exit 1; }
  renice -n 15 -p $$ >/dev/null 2>&1
  F=$(readlink -f "$1"); mkdir -p "$2"; U=$(readlink -f "$2"); shift 2; esito=0; fogli=(); coppie=()
  [ $# = 0 ] && set -- -
  for D in "$@"; do
    n=$(basename "$D" .py); if [ "$D" = - ]; then n=finestra; else D=$(readlink -f "$D"); fi
    mkdir -p "$U/$n"; rm -f "$U/$n"/{scuro,chiaro}*.png "$U/$n"/{sopra,sotto,foglio}.png "$U/$n"/errori*.txt "$U/$n"/registro-*.txt
    fogli+=("$n"); coppie+=("$D" "$U/$n")
  done
  SEGNO=$$-$(date +%s%N); PREF=$(mktemp -d)
  trap 'pulisci' EXIT; trap 'exit 130' INT TERM HUP
  # Anche la cache è di prova: con preferenze finte e cache vera, questo KWin e il Plasma vero si riscrivevano
  # a vicenda l'indice delle app (ksycoca) più volte al secondo, tenendo occupato il processore.
  mkdir -p "$PREF/cache"
  env MOCHA_FOTO="$SEGNO" XDG_CONFIG_HOME="$PREF" XDG_CACHE_HOME="$PREF/cache" timeout -k 2 $((15 + 25 * ${#fogli[@]})) \
    dbus-run-session -- bash "$Q/foto.sh" --dentro "$F" "${coppie[@]}" >"$U/registro.txt" 2>&1 </dev/null 9>&- &
  wait $!
  pulisci || esito=1        # subito, prima di comporre le immagini
  for n in "${fogli[@]}"; do componi "$U/$n" || esito=1; done
  if [ ${#fogli[@]} -gt 1 ]; then
    a=(); for n in "${fogli[@]}"; do [ -f "$U/$n/sopra.png" ] && a+=(-label "$n" "$U/$n/sopra.png"); done
    [ ${#a[@]} -gt 0 ] && magick montage "${a[@]}" -tile 2x -geometry 1000x+6+6 -background '#444' -fill white -pointsize 28 "$U/riassunto.png" && echo "$U/riassunto.png"
  fi
  exit $esito
fi

F=$2; shift 2
# copia delle preferenze (XDG_CONFIG_HOME è già una cartella di prova): il KWin di prova non scrive mai in quelle vere
for c in kwinrc kdeglobals kwinrulesrc fontconfig; do cp -r "$HOME/.config/$c" "$XDG_CONFIG_HOME/" 2>/dev/null; done
# RALLENTA=6: animazioni di KWin sei volte più lente, per vedere apertura e sfocatura fotogramma per fotogramma
[ -n "$RALLENTA" ] && kwriteconfig6 --file "$XDG_CONFIG_HOME/kdeglobals" --group KDE --key AnimationDurationFactor "$RALLENTA"
export KWIN_SCREENSHOT_NO_PERMISSION_CHECKS=1 QT_NO_XDG_DESKTOP_PORTAL=1
S=mocha-foto-$$
kwin_wayland --virtual --width "${LARGO:-1280}" --height "${ALTO:-900}" --no-lockscreen --no-global-shortcuts --socket $S &
K=$!
for _ in $(seq 60); do [ -S "$XDG_RUNTIME_DIR/$S" ] && break; sleep 0.1; done
# Senza riaggancio: alla fine le finestre di prova si chiudono, invece di cadere cercando un desktop che non c'è più
export WAYLAND_DISPLAY=$S QT_QPA_PLATFORM=wayland; unset DISPLAY QT_WAYLAND_RECONNECT
W="$HOME/.local/share/mochaglass-sfondi"
while [ $# -gt 0 ]; do
  D=$1 O=$2; shift 2; [ "$D" = - ] && D=
  for V in scuro chiaro; do
    if [ $V = scuro ]; then B="${SFONDO_SCURO:-$W/Mocha OS - Eclissi.png}"; A=${ACCENTO_SCURO:-#b4befe}; else B="${SFONDO_CHIARO:-#f4f1ea}"; A=${ACCENTO_CHIARO:-#dfaa90}; fi
    [ -f "$B" ] || case "$B" in \#*) ;; *) B=#14141f ;; esac
    python3 "$Q/sfondo.py" "$B" & P=$!
    sleep 1.5; C=
    if [ $V = scuro ]; then python3 "$Q/cattura.py" "$O/scuro.png" 30 60 & C=$!; fi
    MOCHA_ACCENTO=$A python3 "$Q/monta.py" "$F" ${D:+"$D"} 2>"$O/errori-$V.txt" & P="$P $!"
    T0=$SECONDS
    [ -n "$C" ] && wait $C
    while [ $((SECONDS - T0)) -lt 4 ]; do sleep 0.1; done
    timeout 8 python3 "$Q/cattura.py" "$O/$V.png"
    kill $P 2>/dev/null; sleep 0.4; kill -9 $P 2>/dev/null
  done
done
kill $K 2>/dev/null; sleep 0.3
