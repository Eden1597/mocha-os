"use strict";
// Pillola OSD di Mocha OS quando si fissa/sblocca una finestra sopra le altre.
function watch(w) {
    if (!w || !w.normalWindow || w.mochaOnTop) return;
    w.mochaOnTop = true;
    w.keepAboveChanged.connect(function () {
        const name = (w.caption || "").split(" — ").pop().split(" - ").pop();
        callDBus("org.kde.plasmashell", "/org/kde/osdService", "org.kde.osdService", "showText",
                 w.keepAbove ? "window-pin" : "window-unpin",
                 (w.keepAbove ? "Sempre in primo piano: " : "Non più fissata: ") + name);
    });
}
workspace.windowList().forEach(watch);
workspace.windowAdded.connect(watch);
