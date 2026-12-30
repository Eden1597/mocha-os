#!/usr/bin/env bash
# Imposta il colore d'accento di Plasma in base agli sfondi applicati (tutti i monitor).
#   accent.sh [--force]        --force: anche se sfondi e scelte sono quelli dell'ultima volta
#   accent.sh colore SFONDO…   dice solo che colore verrebbe da quegli sfondi, senza cambiare niente (temi.py)
# Con MOCHA_SCENA=FILE (temi.py, dietro la copertina di cambio.py) crea FILE appena il desktop ha i colori nuovi:
# il resto (cursori delle app X11, Firefox, Telegram...) lo fa dopo, a passaggio finito.
set -u
D=$HOME/.local/share/mochaglass-accent
STAMP=$D/.stamp
SCENA=${MOCHA_SCENA:-}
# uno alla volta: durante un tema chi arriva dopo aspetta qui, poi trova tutto gia' fatto (stesso .stamp) ed esce.
# Con un tema il lucchetto lo tiene temi.py, che lo passa gia' chiuso
SOLO=; if [ "${1:-}" = colore ]; then SOLO=1; shift; fi
if [ -z "$SCENA$SOLO" ]; then exec 9>"$D/.lucchetto"; flock -w 90 9; fi
# 1. sfondi attualmente applicati, letti direttamente da Plasma
read_walls() {
  gdbus call --session --dest org.kde.plasmashell --object-path /PlasmaShell \
    --method org.kde.PlasmaShell.evaluateScript \
    'var ds=desktops(),o=[];for(var i=0;i<ds.length;i++){var d=ds[i];if(d.screen<0)continue;d.currentConfigGroup=["Wallpaper","org.kde.image","General"];o.push(d.readConfig("Image",""))}print(o.join("|"))' 2>/dev/null \
    | sed -E "s/^\('//; s/',?\)$//; s#file://##g"
}
if [ -n "$SOLO" ]; then WALLS=$(IFS="|"; echo "$*"); set --; else WALLS=$(read_walls); fi
[ -z "$WALLS" ] && exit 0
# preferenze di Mocha Studio (modo, colore fisso, correzioni, cosa colorare)
MG_MODE=auto; MG_COLOR=#80d7f0; MG_HUE=0; MG_SAT=1; MG_LIGHT=0.72; MG_ICONS=1; MG_CURSOR=1; MG_APPS=1
CONF=$HOME/.config/mochaglass/studio/accent.env
[ -f "$CONF" ] && . "$CONF"
[ -n "$SOLO" ] && MG_MODE=auto
export MG_MODE MG_HUE MG_SAT MG_LIGHT
KEY=$( { echo "$WALLS"; cat "$CONF" 2>/dev/null; } | sha256sum | cut -d' ' -f1)
[ -z "$SOLO" ] && [ "${1:-}" != "--force" ] && [ -f "$STAMP" ] && [ "$(cat "$STAMP")" = "$KEY" ] && exit 0
# 2. palette comune degli sfondi (k-means)
IFS='|' read -ra LIST <<<"$WALLS"
# miniature 220x220 in cache (file normali e pacchetti KDE): l'analisi richiede ~0,1 s
mapfile -t THUMBS < <(python3 "$D/thumb.py" "${LIST[@]}")
[ ${#THUMBS[@]} -eq 0 ] && exit 0
SERIE=; [ "$MG_MODE" = fixed ] || SERIE=$(python3 "$D/accento_serie.py" "${LIST[@]}")      # lo sfondo di serie resta pesca
if [ "$MG_MODE" = fixed ]; then HEX=$MG_COLOR
elif [ -n "$SERIE" ] && [ "$MG_MODE" != tuned ]; then HEX=$SERIE
else
HEX=$(if [ -n "$SERIE" ]; then echo " 1: $SERIE"; else magick "${THUMBS[@]}" +append -kmeans 10 -format %c histogram:info:- 2>/dev/null; fi | python3 -c '
import sys, re, colorsys, os
best=None
for line in sys.stdin:
    m=re.search(r"^\s*(\d+):.*#([0-9A-Fa-f]{6})", line)
    if not m: continue
    n=int(m.group(1)); h=m.group(2)
    r,g,b=(int(h[i:i+2],16)/255 for i in (0,2,4))
    hh,l,s=colorsys.rgb_to_hls(r,g,b)
    if s<0.18 or l<0.08 or l>0.92: continue
    score=(n**0.5)*s*(1-min(1,abs(l-0.5)*1.4))
    if best is None or score>best[0]: best=(score,hh,l,s)
if best is None: print("#b4befe"); sys.exit()
_,hh,l,s=best
# adattato al tema scuro: luminoso e saturo il giusto, come la palette Catppuccin
l=float(os.environ.get("MG_LIGHT","0.72")); s=max(0.55,min(0.85,s*1.25))
if os.environ.get("MG_MODE")=="tuned":
    s=max(0.05,min(1.0,s*float(os.environ.get("MG_SAT","1"))))
    hh=(hh+float(os.environ.get("MG_HUE","0"))/360.0)%1.0
r,g,b=colorsys.hls_to_rgb(hh,l,s)
print("#%02x%02x%02x"%(round(r*255),round(g*255),round(b*255)))
')
fi
[ -z "$HEX" ] && exit 0
[ -n "$SOLO" ] && echo "$HEX" && exit 0
# un colore fisso scuro renderebbe illeggibili pulsanti e scritte: si schiarisce quanto basta, stessa tinta
if [ "$MG_MODE" = fixed ]; then CHIARO=$(python3 "$D/leggibile.py" "$HEX" 2>/dev/null); [ -n "$CHIARO" ] && HEX=$CHIARO; fi
# il filo di luce del cambio di sfondo (mochavivo) prende subito il colore che sta arrivando
echo "$HEX" > "$D/arrivo.tmp" && mv "$D/arrivo.tmp" "$D/arrivo"
# cambiare colori ferma Plasma per un attimo: si aspetta che lo sfondo abbia finito di passare
# (giorno e notte dello stesso tema passano piu' piano)
PRIMA=$(cat "$D/.sfondi" 2>/dev/null)
if [ -z "$SCENA" ] && [ -n "$PRIMA" ] && [ "$PRIMA" != "$WALLS" ]; then
  uguali() { sed -E 's#/(giorno|notte)/span-[^|]*#/X#g' <<<"$1"; }
  if [ "$(uguali "$PRIMA")" = "$(uguali "$WALLS")" ]; then sleep 2.6; else sleep 1.1; fi
fi
echo "$WALLS" > "$D/.sfondi"
# schermata di blocco: lo stesso sfondo del primo monitor (come fa la rotazione degli sfondi).
# Image puo' essere anche un pacchetto KDE; l'anteprima vuole un file vero.
# Va scritta PRIMA di "current": la schermata di accesso (mochaglass-login-sync) parte quando
# cambia "current" e legge lo sfondo da qui; dopo, copierebbe quello vecchio
LOCKIMG=${LIST[0]}; LOCKPRE=$(python3 "$D/resolve-wallpaper.py" "${LIST[0]}")
if [ -n "$LOCKPRE" ]; then
    kwriteconfig6 --file kscreenlockerrc --group Greeter --group Wallpaper --group org.kde.image --group General --key Image "file://$LOCKIMG"
    kwriteconfig6 --file kscreenlockerrc --group Greeter --group Wallpaper --group org.kde.image --group General --key PreviewImage "file://$LOCKPRE"
  fi
# i widget Mocha (toggle, menu, Hover) leggono questo file: subito
echo "$HEX" > "$D/current"
# da che parte arriva la luce dello sfondo: le ombre delle finestre la seguono
nice python3 "$D/luce.py" >/dev/null 2>&1 &
# le icone richiedono un secondo o due: si preparano intanto che cambiano i colori
ICONE=
if [ "$MG_ICONS" = 1 ]; then python3 "$D/icons.py" "$HEX" >/dev/null 2>&1 & ICONE=$!
elif [ -n "$SCENA" ]; then python3 "$D/shapes.py" >/dev/null 2>&1 & ICONE=$!      # cartelle col loro colore, ma la forma del tema serve lo stesso
fi
# 3. applica (lo schema resta Catppuccin Mocha OS, cambia solo l accento)
# accento + cambio di nome dello schema (copie Alt/Alt2 gia' accentate): cosi' pannello,
# calendario, menu e le cartelle delle app (colorate con il colore di selezione) lo vedono subito
python3 "$D/apply-scheme.py" "$HEX" >/dev/null 2>&1
# avviso completo dei colori cambiati (come Impostazioni di sistema): senza, plasmashell
# e i widget del pannello restano col colore vecchio
python3 "$D/notify-colors.py" >/dev/null 2>&1
# schermata di caricamento del desktop (Mocha OS): legge l'accento da qui
SPL="$HOME/.local/share/plasma/look-and-feel/org.cristiano.mochaglass/contents/splash"
[ -d "$SPL" ] && printf '.pragma library\nvar accent = "%s";\n' "$HEX" > "$SPL/Accent.js"
# 4. cursore: prima i vettoriali (Plasma/KWin, ~0,2 s) e si ricarica il tema; poi gli Xcursor
# per le app X11/GTK (~2 s). Stesso nome tema: per ricaricarlo si passa un attimo da quello di base
if [ "$MG_CURSOR" = 1 ]; then
  ( if python3 "$D/cursors.py" "$HEX" scalable >/dev/null 2>&1; then
      if [ "$(kreadconfig6 --file kcminputrc --group Mouse --key cursorTheme)" = "MochaAccent-cursors" ]; then
        plasma-apply-cursortheme catppuccin-mocha-lavender-cursors >/dev/null 2>&1
      fi
      plasma-apply-cursortheme MochaAccent-cursors >/dev/null 2>&1
    fi ) &
fi
# le icone, cominciate prima dello schema
if [ -n "$ICONE" ]; then
  wait "$ICONE"
  dbus-send --session --type=signal /KIconLoader org.kde.KIconLoader.iconChanged int32:0 2>/dev/null
  kbuildsycoca6 >/dev/null 2>&1      # senza, la dock tiene le icone di prima
fi
if [ -n "$SCENA" ]; then wait; : > "$SCENA"; sleep 4; fi      # la copertina si apre adesso: niente lavoro pesante intanto
# 5. quello che non si vede subito
[ "$MG_CURSOR" = 1 ] && python3 "$D/cursors.py" "$HEX" xcursor >/dev/null 2>&1 &
# GTK: gtk-accent.sh aspetta che kde-gtk-config abbia riscritto gtk.css
"$D/gtk-accent.sh" "$HEX" &
# sfondo sfocato (schermata Spegni/Riavvia/Esci), poi Konsole, Firefox e Telegram,
# che lo usa per le chat
( FIRST=$(python3 "$D/resolve-wallpaper.py" "${LIST[0]}")
  [ -n "$FIRST" ] && magick "$FIRST[0]" -resize 1920x1080^ -gravity center -extent 1920x1080 -blur 0x22 -modulate 92,115 -quality 88 "$D/backdrop.jpg.tmp" 2>/dev/null && mv "$D/backdrop.jpg.tmp" "$D/backdrop.jpg"
  [ "$MG_APPS" = 1 ] && python3 "$D/apps-accent.py" "$HEX" >/dev/null 2>&1 ) &
wait
echo "$KEY" > "$STAMP"
echo "accento: $HEX"
# se gli sfondi sono cambiati di nuovo mentre lavoravamo, si riparte con quelli nuovi
[ "$(read_walls)" != "$WALLS" ] && flock -u 9 && exec env -u MOCHA_SCENA "$0"
exit 0
