"use strict";
// Scuoti per fare ordine: trascinando una finestra, 4 cambi di direzione rapidi (in meno di 0,8 s,
// ognuno di almeno 35 px) nascondono le altre finestre dello stesso schermo e desktop.
// Scuotendo di nuovo (qualsiasi finestra) tornano quelle nascoste.
const MIN_STEP = 35, WINDOW_MS = 800, NEEDED = 4, COOLDOWN = 1200;
let hidden = [];
let lastShake = 0;

function osd(icon, text) {
    callDBus("org.kde.plasmashell", "/org/kde/osdService", "org.kde.osdService", "showText", icon, text);
}

function onSameScreen(a, b) {
    return a.output === b.output && (a.onAllDesktops || b.onAllDesktops ||
        a.desktops.some(function (d) { return b.desktops.indexOf(d) >= 0; }));
}

function shaken(w) {
    const now = Date.now();
    if (now - lastShake < COOLDOWN) return;
    lastShake = now;
    const still = hidden.filter(function (h) { return h && h.minimized; });
    if (still.length) {
        still.forEach(function (h) { h.minimized = false; });
        hidden = [];
        workspace.activeWindow = w;
        osd("window-restore", "Finestre di nuovo al loro posto");
        return;
    }
    hidden = workspace.stackingOrder.filter(function (o) {
        return o !== w && o.normalWindow && !o.minimized && !o.skipTaskbar && o.minimizable && onSameScreen(o, w);
    });
    hidden.forEach(function (o) { o.minimized = true; });
    if (hidden.length) osd("window-minimize", "Solo questa finestra · scuoti di nuovo per riavere le altre");
}

function watch(w) {
    if (!w || !w.normalWindow || w.mochaShake) return;
    w.mochaShake = { turns: [], dir: 0, anchor: 0 };
    w.interactiveMoveResizeStarted.connect(function () {
        w.mochaShake = { turns: [], dir: 0, anchor: w.frameGeometry.x };
    });
    w.interactiveMoveResizeStepped.connect(function (g) {
        if (!w.move) return;
        const s = w.mochaShake, x = g.x, now = Date.now();
        const delta = x - s.anchor;
        if (Math.abs(delta) < MIN_STEP) {
            if (s.dir === 0 || Math.sign(delta) === s.dir) return;
        }
        const dir = Math.sign(delta);
        if (dir === 0) return;
        if (dir === s.dir) {            // stessa direzione: sposta il punto di svolta piu' avanti
            s.anchor = x;
            return;
        }
        if (Math.abs(delta) >= MIN_STEP) {
            s.turns.push(now);
            s.turns = s.turns.filter(function (t) { return now - t <= WINDOW_MS; });
            s.dir = dir;
            s.anchor = x;
            if (s.turns.length >= NEEDED) {
                s.turns = [];
                shaken(w);
            }
        }
    });
}

workspace.windowList().forEach(watch);
workspace.windowAdded.connect(watch);
workspace.windowRemoved.connect(function (w) {
    hidden = hidden.filter(function (h) { return h !== w; });
});
