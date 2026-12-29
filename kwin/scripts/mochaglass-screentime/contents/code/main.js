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
    if (t !== coperti) {
        coperti = t;
        callDBus("org.cristiano.MochaAuto", "/org/cristiano/MochaAuto", "org.cristiano.MochaAuto", "Covered", t);
    }
    barre();
    pieni();
});

// Le barre in alto e la finestra che ci arriva sotto, se c'è: icone e scritte si scuriscono sul chiaro (mochaglass-auto, barra.py).
let ultime = "";
function barre() {
    const tutte = workspace.stackingOrder, area = workspace.virtualScreenGeometry;
    const t = JSON.stringify(tutte.filter(function (w) {
        return w.dock && !w.deleted && w.output && w.frameGeometry.height < 100 && w.frameGeometry.y < w.output.geometry.y + 12;
    }).map(function (b) {
        const g = b.frameGeometry, o = b.output.geometry, m = (g.x + g.width / 2 - o.x) / o.width;
        const sotto = tutte.filter(function (w) {
            const f = w.frameGeometry;
            return w.normalWindow && w.desktopFileName && !w.fullScreen && !w.deleted && !w.minimized && (w.onAllDesktops || w.desktops.indexOf(workspace.currentDesktop) >= 0)
                && f.x < g.x + g.width && f.x + f.width > g.x && f.y < g.y + g.height / 2 && f.y + f.height > g.y;
        });
        const f = sotto.length ? sotto[sotto.length - 1] : null, r = f ? f.frameGeometry : null;
        return { schermo: b.output.name, lato: g.width > o.width * 0.6 ? "center" : m < 0.4 ? "left" : m > 0.6 ? "right" : "center",
                 x: Math.round(g.x), y: Math.round(g.y), w: Math.round(g.width), h: Math.round(g.height),
                 sx: Math.round(o.x), sy: Math.round(o.y), area: [area.x, area.y, area.width, area.height],
                 finestra: f ? f.internalId + [r.x, r.y, r.width].map(Math.round).join() : "" };
    }));
    if (t === ultime) return;
    ultime = t;
    callDBus("org.cristiano.MochaAuto", "/org/cristiano/MochaAuto", "org.cristiano.MochaAuto", "Bars", t);
}
// Che cosa c'è sopra il posto dell'isola, schermo per schermo: «intero» (schermo intero) o «finestra». L'isola si ritira come le due barre.
let pieno = "";
function pieni() {
    const tutte = workspace.stackingOrder, out = {};
    workspace.screens.forEach(function (s) {
        const o = s.geometry, m = o.x + o.width / 2;
        const sotto = tutte.filter(function (w) {
            const f = w.frameGeometry;
            return w.normalWindow && !w.deleted && !w.minimized && (w.desktopFileName || w.fullScreen) && w.resourceClass !== "plasmashell"
                && (w.onAllDesktops || w.desktops.indexOf(workspace.currentDesktop) >= 0)
                && f.x < m + 100 && f.x + f.width > m - 100 && f.y < o.y + 35 && f.y + f.height > o.y;      // 36 = la barra «Sempre visibile»: lì l’isola resta
        });
        if (sotto.length) out[s.name] = sotto[sotto.length - 1].fullScreen ? "intero" : "finestra";
    });
    const t = JSON.stringify(out);
    if (t === pieno) return;
    pieno = t;
    callDBus("org.cristiano.MochaAuto", "/org/cristiano/MochaAuto", "org.cristiano.MochaAuto", "Full", t);
}
function mosse() { calma.start(); presto.start(); }
function segui(w) {
    if (w && w.dock) w.frameGeometryChanged.connect(function () { presto.start(); });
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
