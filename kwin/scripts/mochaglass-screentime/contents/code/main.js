"use strict";
// Manda a mochaglass-auto l'app in primo piano: l'id .desktop se c'e', altrimenti la classe.
function report(w) {
    let app = "";
    if (w && w.normalWindow && !w.specialWindow) {
        app = w.desktopFileName || w.resourceClass || "";
    }
    callDBus("org.cristiano.MochaAuto", "/org/cristiano/MochaAuto", "org.cristiano.MochaAuto", "Active", app);
}
workspace.windowActivated.connect(report);
report(workspace.activeWindow);

// Dove stanno le finestre, per «Dove eravamo › Riapri questo momento»: app e posto, mai i titoli.
// Un solo messaggio quando tutto si è fermato da un attimo.
const calma = new QTimer();
calma.singleShot = true;
calma.interval = 1500;
calma.timeout.connect(function () {
    const posti = workspace.windowList().filter(function (w) {
        return w.normalWindow && !w.skipTaskbar && w.desktopFileName && !w.deleted;
    }).map(function (w) {
        const g = w.frameGeometry;
        return { app: w.desktopFileName, x: Math.round(g.x), y: Math.round(g.y), w: Math.round(g.width), h: Math.round(g.height),
                 minimized: w.minimized, fullScreen: w.fullScreen, keepAbove: w.keepAbove, desktops: w.desktops.map(function (d) { return d.id; }) };
    });
    callDBus("org.cristiano.MochaAuto", "/org/cristiano/MochaAuto", "org.cristiano.MochaAuto", "Places", JSON.stringify(posti));
});
function mosse() { calma.start(); }
function segui(w) {
    if (!w || !w.normalWindow) return;
    w.interactiveMoveResizeFinished.connect(mosse);
    w.minimizedChanged.connect(mosse);
}
workspace.windowList().forEach(segui);
workspace.windowAdded.connect(function (w) { segui(w); mosse(); });
workspace.windowRemoved.connect(mosse);
workspace.windowActivated.connect(mosse);
mosse();
