#!/bin/bash
# Parte "utente" del cambio di terminale (lanciata da terminale-ghostty.sh): Ghostty predefinito e nel dock.
command -v ghostty >/dev/null || { echo "Ghostty non installato"; exit 1; }
kwriteconfig6 --file kdeglobals --group General --key TerminalApplication ghostty
kwriteconfig6 --file kdeglobals --group General --key TerminalService com.mitchellh.ghostty.desktop
gdbus call --session --dest org.kde.plasmashell --object-path /PlasmaShell --method org.kde.PlasmaShell.evaluateScript '
for (const p of panels()) for (const w of p.widgets()) {
  w.currentConfigGroup = ["General"];
  const l = w.readConfig("launchers", "");
  const s = Array.isArray(l) ? l.join(",") : String(l);
  if (s.indexOf("org.kde.konsole.desktop") < 0) continue;
  w.writeConfig("launchers", s.replace("applications:org.kde.konsole.desktop", "applications:com.mitchellh.ghostty.desktop").split(","));
}' >/dev/null && echo "Dock: Konsole sostituito da Ghostty"
# Ctrl+Alt+T apre Ghostty (KDE vuole X-KDE-Shortcuts dentro il .desktop)
src=/usr/share/applications/com.mitchellh.ghostty.desktop; dst=~/.local/share/applications/com.mitchellh.ghostty.desktop
if [ -f "$src" ]; then
    grep -v '^X-KDE-Shortcuts=' "$src" | sed '0,/^\[Desktop Entry\]/s//[Desktop Entry]\nX-KDE-Shortcuts=Ctrl+Alt+T/' > "$dst"
    gdbus call --session --dest org.kde.kglobalaccel --object-path /kglobalaccel --method org.kde.KGlobalAccel.unregister com.mitchellh.ghostty.desktop _launch >/dev/null 2>&1
fi
kbuildsycoca6 >/dev/null 2>&1
echo "Terminale predefinito: Ghostty"
