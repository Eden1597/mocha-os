#!/bin/bash
# Parte "utente" delle app nuove: app predefinite per tipo di file, dock, voci di sistema fuori dal menu.
A=~/.local/share/applications; mkdir -p $A
predef() { local app=$1; shift; for m in "$@"; do xdg-mime default "$app" "$m"; done; }
command -v kate >/dev/null && predef org.kde.kate.desktop text/plain text/markdown text/x-python text/x-shellscript application/json application/x-yaml text/x-csrc text/x-c++src text/css application/xml text/x-log
command -v haruna >/dev/null && predef org.kde.haruna.desktop video/mp4 video/x-matroska video/webm video/quicktime video/x-msvideo video/mpeg video/ogg video/x-flv
command -v elisa >/dev/null && predef org.kde.elisa.desktop audio/flac audio/vnd.wave audio/opus audio/x-m4a      # la musica al lettore di musica, non a quello dei video
[ -f /usr/share/applications/org.mozilla.firefox.desktop ] && predef org.mozilla.firefox.desktop text/html application/xhtml+xml      # le pagine si guardano: per il codice c'è «Apri con»
# Kate: aspetto Mocha (tema dell'editor Mocha OS, minimappa, niente barra laterale piena di icone)
kwriteconfig6 --file katerc --group "KTextEditor Renderer" --key "Color Theme" "Mocha OS"
kwriteconfig6 --file katerc --group "KTextEditor Renderer" --key "Auto Color Theme Selection" false
kwriteconfig6 --file katerc --group "KTextEditor View" --key "Scroll Bar MiniMap All" true
kwriteconfig6 --file katerc --group "KTextEditor View" --key "Show Scrollbar Mini Map" true
kwriteconfig6 --file katerc --group "KTextEditor View" --key "Smooth Scroll" true
kwriteconfig6 --file katerc --group General --key "Show Welcome View for new window" false
kwriteconfig6 --file katerc --group General --key "Restore Window Configuration" true
# Haruna: riprende i video dal punto in cui li avevi lasciati (i colori seguono quelli di sistema)
kwriteconfig6 --file haruna/haruna.conf --group Playback --key SeekToLastPosition 1
# dock: KWrite -> Kate, KCalc -> Kalk
gdbus call --session --dest org.kde.plasmashell --object-path /PlasmaShell --method org.kde.PlasmaShell.evaluateScript '
var map = {"applications:org.kde.kwrite.desktop": "applications:org.kde.kate.desktop",
           "applications:org.kde.kcalc.desktop": "applications:org.kde.kalk.desktop",
           "applications:org.kde.dragonplayer.desktop": "applications:org.kde.haruna.desktop",
           "applications:org.kde.korganizer.desktop": "applications:org.kde.merkuro.calendar.desktop"};
var all = panels();
for (var i = 0; i < all.length; i++) { var ws = all[i].widgets();
 for (var j = 0; j < ws.length; j++) { var w = ws[j]; w.currentConfigGroup = ["General"];
  var l = w.readConfig("launchers", ""); var s = Array.isArray(l) ? l.join(",") : String(l); var t = s;
  for (var k in map) t = t.split(k).join(map[k]);
  if (t !== s) w.writeConfig("launchers", t.split(",")); } }' >/dev/null && echo "Dock aggiornato"
# strumenti di sistema che non servono nel menu (restano installati e raggiungibili dalle Impostazioni)
for d in org.kde.kdebugsettings org.kde.kjournaldbrowser org.kde.kmenuedit org.kde.kwalletmanager5 org.kde.kcharselect; do
    src=/usr/share/applications/$d.desktop
    [ -f "$src" ] && { grep -v '^NoDisplay=' "$src" | sed '0,/^\[Desktop Entry\]/s//[Desktop Entry]\nNoDisplay=true/' > "$A/$d.desktop"; }
done
update-desktop-database -q $A; kbuildsycoca6 --noincremental >/dev/null 2>&1
echo "App predefinite aggiornate"
