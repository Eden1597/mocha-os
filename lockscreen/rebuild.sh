#!/usr/bin/env bash
# Ricostruisce la copia locale della shell Plasma con la lockscreen Mocha OS.
# Gira al login e quando la shell di sistema cambia (aggiornamenti di Plasma).
set -u
SYS=/usr/share/plasma/shells/org.kde.plasma.desktop
LOC=$HOME/.local/share/plasma/shells/org.kde.plasma.desktop
SRC=$HOME/.local/share/mochaglass-lockscreen
STAMP=$SRC/.stamp
NEW=$(cat "$SYS/metadata.json" "$SYS/contents/lockscreen/LockScreenUi.qml" "$SYS/contents/logout/"*.qml "$SRC/"*.qml "$SRC/"*.js "$SRC/"*.py "$SRC/logout/"* "$SRC/shell/"* "$SYS/contents/configuration/"*.qml "$SYS/contents/configuration/panelconfiguration/"*.qml "$SYS/contents/explorer/"*.qml "$SYS/contents/views/DesktopEditMode.qml" "$SYS/contents/lockscreen/MainBlock.qml" 2>/dev/null | sha256sum | cut -d' ' -f1)
if [ "${1:-}" != "--force" ] && [ -f "$STAMP" ] && [ "$(cat "$STAMP")" = "$NEW" ] && [ -d "$LOC" ]; then
  exit 0
fi
TMP=$(mktemp -d)
cp -r "$SYS" "$TMP/shell"
# senza lo Studio: file di stile vuoto = tutti i valori di ripiego
[ -s "$SRC/MochaStyleData.js" ] || printf '.pragma library\nvar s = {};\n' > "$SRC/MochaStyleData.js"
cp "$SRC/Aurora.qml" "$SRC/MochaActionButton.qml" "$SRC/ModernClock.qml" "$SRC/Ambient.qml" "$SRC/Continuo.qml" "$SRC/Utente.qml" "$SRC/MochaForme.js" "$SRC/Lingua.js" "$SRC/MochaStyleData.js" "$TMP/shell/contents/lockscreen/"
# meteo per la vista a riposo: lo scrive il widget meteo; si conserva l'ultimo, altrimenti vuoto
if [ -s "$LOC/contents/lockscreen/MochaWeather.js" ]; then
  cp "$LOC/contents/lockscreen/MochaWeather.js" "$TMP/shell/contents/lockscreen/"
else
  printf '.pragma library\nvar w = {};\n' > "$TMP/shell/contents/lockscreen/MochaWeather.js"
fi
# dove sta l'isola: lo scrive l'isola, si conserva
if [ -s "$LOC/contents/lockscreen/MochaIsola.js" ]; then cp "$LOC/contents/lockscreen/MochaIsola.js" "$TMP/shell/contents/lockscreen/"
else cp "$SRC/MochaIsola.js" "$TMP/shell/contents/lockscreen/"; fi
# icone degli utenti nella forma delle icone del tema
python3 "$SRC/forma.py" "$TMP/shell/contents/lockscreen"
if python3 "$SRC/lockui.py" "$TMP/shell/contents/lockscreen/LockScreenUi.qml"
then
  # schermata Spegni/Riavvia/Esci: se la patch non si applica resta quella standard
  # campo password e pulsante di sblocco (facoltativo, come il logout)
  python3 "$SRC/mainblock.py" "$TMP/shell/contents/lockscreen/MainBlock.qml" || echo "campo password: patch non applicabile" >&2
  python3 "$SRC/logout/patch.py" "$TMP/shell/contents/logout" || echo "logout: patch non applicabile, resta quella standard" >&2
  # «Configura…», «Aggiungi widget», pannello e modalità di modifica: o tutte, o restano quelle standard
  if patch -d "$TMP/shell/contents" -p1 -F1 --dry-run -s -f < "$SRC/shell/finestre.patch" >/dev/null 2>&1; then
    patch -d "$TMP/shell/contents" -p1 -F1 -s -f --no-backup-if-mismatch < "$SRC/shell/finestre.patch"
  else
    echo "finestre di configurazione: patch non applicabile, restano quelle standard" >&2
  fi
  rm -rf "$LOC.old"; [ -d "$LOC" ] && mv "$LOC" "$LOC.old"
  mkdir -p "$(dirname "$LOC")"; mv "$TMP/shell" "$LOC"; rm -rf "$LOC.old"
  echo "$NEW" > "$STAMP"
  echo "lockscreen Mocha OS ricostruita"
else
  # la nuova versione di Plasma non è compatibile con la patch: si torna alla lockscreen standard
  rm -rf "$LOC"
  echo "patch non applicabile: ripristinata la lockscreen standard" >&2
  t() { python3 "$HOME/.local/share/mochaglass-lingue/lingua.py" "$@" 2>/dev/null || echo "$1"; }
  notify-send -a "Mocha OS" "$(t "Schermata di blocco")" "$(t "Plasma è stato aggiornato: per ora c'è la schermata di blocco di KDE.")" 2>/dev/null || true
fi
rm -rf "$TMP"
