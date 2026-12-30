"use strict";
// Su Wayland una finestra non sa dove si trova: glielo dice KWin, solo a quelle di Mocha (sfocato.py ascolta).
// Durante un trascinamento parla ogni 32 pixel; a finestre ferme non fa niente.
const PASSO = 32;
function dillo(w, sempre) {
    const g = w.frameGeometry, p = w.mochaPosto;
    if (!sempre && p && p.w === g.width && p.h === g.height && Math.abs(p.x - g.x) + Math.abs(p.y - g.y) < PASSO) return;
    w.mochaPosto = { x: g.x, y: g.y, w: g.width, h: g.height };
    callDBus("org.mochaos.Vetri.p" + w.pid, "/Vetri", "org.mochaos.Vetri", "posto",
             String(w.caption || ""), Math.round(g.x), Math.round(g.y), Math.round(g.width), Math.round(g.height));
}
function segui(w) {
    if (!w || w.mochaSegui || !(w.normalWindow || w.dialog) || !/^(mochaglass|mocha-os|mochaos|mochastore)/i.test(w.resourceClass || "")) return;
    w.mochaSegui = true;
    w.frameGeometryChanged.connect(function () { dillo(w, false); });
    w.interactiveMoveResizeFinished.connect(function () { dillo(w, true); });
    dillo(w, true);
}
workspace.windowList().forEach(segui);
workspace.windowAdded.connect(segui);
