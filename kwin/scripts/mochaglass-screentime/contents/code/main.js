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

// Su quali schermi una finestra sta sotto l'isola (in alto al centro): lì musica e timer si fanno piccoli.
let coperti = "";
const presto = new QTimer();
presto.singleShot = true;
presto.interval = 250;
presto.timeout.connect(function () {
    const nomi = workspace.screens.filter(function (s) {
        const o = s.geometry, m = o.x + o.width / 2;
        return workspace.windowList().some(function (w) {
            const g = w.frameGeometry;
            return w.normalWindow && !w.deleted && !w.minimized && w.desktopFileName
                && (w.onAllDesktops || w.desktops.indexOf(workspace.currentDesktop) >= 0)
                && g.x < m + 290 && g.x + g.width > m - 290 && g.y < o.y + 110 && g.y + g.height > o.y;
        });
    }).map(function (s) { return s.name; });
    const t = JSON.stringify(nomi);
    if (t === coperti) return;
    coperti = t;
    callDBus("org.cristiano.MochaAuto", "/org/cristiano/MochaAuto", "org.cristiano.MochaAuto", "Covered", t);
});
function mosse() { calma.start(); presto.start(); }
function segui(w) {
    if (!w || !w.normalWindow) return;
    w.interactiveMoveResizeFinished.connect(mosse);
    w.minimizedChanged.connect(mosse);
    w.fullScreenChanged.connect(mosse);
    w.maximizedChanged.connect(mosse);
    w.frameGeometryChanged.connect(function () { presto.start(); });      // anche affiancate con la tastiera
}
workspace.windowList().forEach(segui);
workspace.windowAdded.connect(function (w) { segui(w); mosse(); });
workspace.windowRemoved.connect(mosse);
workspace.windowActivated.connect(mosse);
workspace.currentDesktopChanged.connect(mosse);
workspace.screensChanged.connect(mosse);
mosse();
