#!/bin/bash
# Parte "utente" del passaggio a Kitty: predefinito, dock e Ctrl+Alt+T.
command -v kitty >/dev/null || { echo "Kitty non installato"; exit 1; }
python3 ~/.local/share/mochaglass-accent/apps-accent.py >/dev/null 2>&1 || true
kwriteconfig6 --file kdeglobals --group General --key TerminalApplication kitty
kwriteconfig6 --file kdeglobals --group General --key TerminalService kitty.desktop
gdbus call --session --dest org.kde.plasmashell --object-path /PlasmaShell --method org.kde.PlasmaShell.evaluateScript '
var all = panels();
for (var i = 0; i < all.length; i++) { var ws = all[i].widgets();
 for (var j = 0; j < ws.length; j++) { var w = ws[j]; w.currentConfigGroup = ["General"];
  var l = w.readConfig("launchers", ""); var s = Array.isArray(l) ? l.join(",") : String(l);
  if (s.indexOf("com.mitchellh.ghostty.desktop") < 0 && s.indexOf("org.kde.konsole.desktop") < 0) continue;
  s = s.replace("applications:com.mitchellh.ghostty.desktop", "applications:kitty.desktop").replace("applications:org.kde.konsole.desktop", "applications:kitty.desktop");
  w.writeConfig("launchers", s.split(",")); } }' >/dev/null && echo "Dock: terminale = Kitty"
src=/usr/share/applications/kitty.desktop; dst=~/.local/share/applications/kitty.desktop
if [ -f "$src" ]; then
    grep -v '^X-KDE-Shortcuts=' "$src" | sed '0,/^\[Desktop Entry\]/s//[Desktop Entry]\nX-KDE-Shortcuts=Ctrl+Alt+T/' > "$dst"
fi
rm -f ~/.local/share/applications/com.mitchellh.ghostty.desktop
for c in com.mitchellh.ghostty.desktop kitty.desktop; do for a in _launch new-window; do
  gdbus call --session --dest org.kde.kglobalaccel --object-path /kglobalaccel --method org.kde.KGlobalAccel.unregister $c $a >/dev/null 2>&1; done; done
update-desktop-database -q ~/.local/share/applications; kbuildsycoca6 --noincremental >/dev/null 2>&1
echo "Terminale predefinito: Kitty"
