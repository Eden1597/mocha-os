#!/bin/bash
# Installa (o aggiorna) i widget a vetro di Mocha OS in ~/.local/share/plasma/plasmoids.
# Ogni widget riceve una copia di common/ (Plasma non permette import tra pacchetti diversi).
set -e
R="$(cd "$(dirname "$0")" && pwd)"
D="$HOME/.local/share/plasma/plasmoids"
for w in "$R"/org.cristiano.mg*; do
  id=$(basename "$w"); rm -rf "$D/$id"; mkdir -p "$D/$id"
  cp -r "$w"/. "$D/$id/"
  mkdir -p "$D/$id/contents/ui/common"; cp "$R"/common/*.qml "$D/$id/contents/ui/common/"
  [ -d "$R/code" ] && mkdir -p "$D/$id/contents/code" && cp "$R"/code/*.py "$D/$id/contents/code/"
  echo "installato: $id"
done

# finestra video flottante (code/videowin.py): KWin la tiene sopra le altre finestre
if ! grep -q '^\[mochaglass-video\]' ~/.config/kwinrulesrc 2>/dev/null; then
    rules=$(kreadconfig6 --file kwinrulesrc --group General --key Order)
    G=mochaglass-video
    kwriteconfig6 --file kwinrulesrc --group $G --key Description "Mocha OS: video flottante sempre sopra"
    kwriteconfig6 --file kwinrulesrc --group $G --key wmclass mochaglass-video
    kwriteconfig6 --file kwinrulesrc --group $G --key wmclassmatch 1
    kwriteconfig6 --file kwinrulesrc --group $G --key above true
    kwriteconfig6 --file kwinrulesrc --group $G --key aboverule 3
    kwriteconfig6 --file kwinrulesrc --group General --key Order "${rules:+$rules,}$G"
    qdbus-qt6 org.kde.KWin /KWin reconfigure 2>/dev/null || true
fi
