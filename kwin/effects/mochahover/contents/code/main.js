"use strict";
// Mocha Hover e' una finestra di plasmashell senza decorazione: l'effetto "Scala" di KWin la
// ignora apposta, quindi comparirebbe e sparirebbe di colpo. Qui la animiamo per intero.
// Stile e durata arrivano dal titolo della finestra: "Mocha Hover [stile durata_ms]".

// Anche i popup dei pannelli (calendario, menu, vassoio...) e le notifiche: l'effetto standard
// "a scorrimento" li faceva comparire tagliati sotto i pannelli flottanti, quindi e' spento
// (kwinrc slidingpopupsEnabled=false) e qui scendono leggermente sfumando.
function config(window) {
    const m = /^Mocha Hover \[(\w+) (\d+)\]/.exec(window.caption || "");
    if (m) {
        return (m[1] === "none" || +m[2] === 0) ? null : { fx: m[1], ms: +m[2] };
    }
    if (window.appletPopup) {
        // solo dissolvenza: spostando o scalando il popup la sfocatura dietro (che resta ferma)
        // non coincideva piu' con la finestra e la trasparenza "tremava" per un attimo
        return { fx: "fade", ms: 170 };
    }
    if (window.notification) {
        return { fx: "notify", ms: 340 };
    }
    return null;
}

function opened(window) {
    const c = config(window);
    if (!c || !effect.grab(window, Effect.WindowAddedGrabRole)) {
        return;
    }
    const d = animationTime(c.ms);
    const anims = [{ type: Effect.Opacity, from: 0.0, to: 1.0, duration: Math.round(d * 0.75), curve: QEasingCurve.OutCubic }];
    if (c.fx === "zoom") {
        anims.push({ type: Effect.Scale, from: 0.95, to: 1.0, curve: QEasingCurve.OutCubic });
    } else if (c.fx === "bounce") {
        anims.push({ type: Effect.Scale, from: 0.92, to: 1.0, curve: QEasingCurve.OutBack });
    } else if (c.fx === "slide" || c.fx === "drop") {
        anims.push({ type: Effect.Translation, from: { value1: 0, value2: c.fx === "drop" ? -10 : -20 }, to: { value1: 0, value2: 0 }, curve: QEasingCurve.OutCubic });
        if (c.fx === "drop") anims.push({ type: Effect.Scale, from: 0.98, to: 1.0, curve: QEasingCurve.OutCubic });
    } else if (c.fx === "rise") {
        anims.push({ type: Effect.Translation, from: { value1: 0, value2: 10 }, to: { value1: 0, value2: 0 }, curve: QEasingCurve.OutCubic });
        anims.push({ type: Effect.Scale, from: 0.98, to: 1.0, curve: QEasingCurve.OutCubic });
    } else if (c.fx === "notify") {
        // entra da destra con un piccolo rimbalzo, come una scheda di vetro che si appoggia
        anims.push({ type: Effect.Translation, from: { value1: 56, value2: 0 }, to: { value1: 0, value2: 0 }, curve: QEasingCurve.OutBack });
        anims.push({ type: Effect.Scale, from: 0.94, to: 1.0, curve: QEasingCurve.OutBack });
    }
    window.mochaOpen = animate({ window: window, duration: d, curve: QEasingCurve.OutCubic, animations: anims });
}

function closed(window) {
    const c = config(window);
    if (!c || !effect.grab(window, Effect.WindowClosedGrabRole)) {
        return;
    }
    if (window.mochaOpen) {
        cancel(window.mochaOpen);
        delete window.mochaOpen;
    }
    const anims = [{ type: Effect.Opacity, from: 1.0, to: 0.0 }];
    if (c.fx === "slide" || c.fx === "drop") {
        anims.push({ type: Effect.Translation, from: { value1: 0, value2: 0 }, to: { value1: 0, value2: c.fx === "drop" ? -6 : -12 } });
    } else if (c.fx === "rise") {
        anims.push({ type: Effect.Translation, from: { value1: 0, value2: 0 }, to: { value1: 0, value2: 6 } });
    } else if (c.fx === "notify") {
        anims.push({ type: Effect.Translation, from: { value1: 0, value2: 0 }, to: { value1: 72, value2: 0 } });
        anims.push({ type: Effect.Scale, from: 1.0, to: 0.95 });
    } else if (c.fx !== "fade") {
        anims.push({ type: Effect.Scale, from: 1.0, to: 0.97 });
    }
    animate({ window: window, duration: animationTime(Math.round(c.ms * 0.65)), curve: QEasingCurve.InOutCubic, animations: anims });
}

effects.windowAdded.connect(opened);
effects.windowClosed.connect(closed);

// ------------------------------------------------------------------ dock e barre che si nascondono
// Quando un'app prende tutto lo schermo la dock e le due barre si ritirano, e tornano dal bordo. KWin le nasconde di
// colpo: a farle scorrere sarebbe "Finestre a comparsa scorrevoli", spento per i popup (vedi sopra). Qui scivolano
// verso il loro bordo e tornano da li'. Se cambi idea a meta' strada tornano indietro da dove sono.
function fuori(w) {
    const g = w.geometry, s = w.screen ? w.screen.geometry : null;
    if (!g || !s) return null;
    const lati = [
        { d: g.y - s.y, x: 0, y: -g.height, ok: g.width >= g.height },
        { d: s.y + s.height - g.y - g.height, x: 0, y: g.height, ok: g.width >= g.height },
        { d: g.x - s.x, x: -g.width, y: 0, ok: g.width < g.height },
        { d: s.x + s.width - g.x - g.width, x: g.width, y: 0, ok: g.width < g.height },
    ].filter(l => l.ok).sort((a, b) => a.d - b.d);
    return { value1: lati[0].x, value2: lati[0].y };
}

function scorri(w, viene) {
    const mia = viene ? "mochaDentro" : "mochaFuori", altra = viene ? "mochaFuori" : "mochaDentro";
    if (w[altra]) {
        const torna = redirect(w[altra], Effect.Backward);
        if (torna) return;
        cancel(w[altra]);
        delete w[altra];
    }
    if (w[mia]) {
        if (redirect(w[mia], Effect.Forward)) return;
        cancel(w[mia]);
        delete w[mia];
    }
    const via = fuori(w), qui = { value1: 0, value2: 0 };
    if (!via || effects.hasActiveFullScreenEffect) return;
    w[mia] = animate({ window: w, duration: animationTime(viene ? 280 : 240), curve: viene ? QEasingCurve.OutCubic : QEasingCurve.InCubic, animations: [
        { type: Effect.Translation, from: viene ? via : qui, to: viene ? qui : via },
        { type: Effect.Opacity, from: viene ? 0 : 1, to: viene ? 1 : 0 },
    ] });
}

function segui(w) {
    if (!w.dock || w.mochaSeguita || !w.windowHiddenChanged) return;
    w.mochaSeguita = true;
    w.windowHiddenChanged.connect(function () { scorri(w, w.visible); });
}
effects.windowAdded.connect(segui);
effects.stackingOrder.forEach(segui);
