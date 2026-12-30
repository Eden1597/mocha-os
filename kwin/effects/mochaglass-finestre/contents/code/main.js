"use strict";
// Mocha OS: finestre di vetro.
//  1. Una finestra aperta subito dopo un clic nasce da quel punto (e si richiude li'),
//     con un breve riflesso di luce; senza clic recente si apre dal centro, come l'effetto "Scala".
//  2. Le finestre che stanno DIETRO quella attiva (sovrapposte, stesso schermo) diventano vetro
//     appannato; passandoci sopra col mouse si puliscono. Le finestre affiancate restano nitide,
//     l'altro monitor non viene mai toccato. Meta+Alt+F accende/spegne.
// Sostituisce l'effetto "Scala" di KWin (spento in kwinrc).

const blacklist = {
    "ksmserver ksmserver": [],
    "ksmserver-logout-greeter ksmserver-logout-greeter": [],
    "ksplashqml ksplashqml": [],
    "spectacle org.kde.spectacle": ["region-editor"],
};

const CLICK_MS = 2500;      // un'apertura entro questo tempo da un clic parte dal punto del clic
const state = {
    frostOn: effect.readConfig("Frost", true),
    anima: effect.readConfig("Anima", true),     // spenta da Studio con «Dissolvenza» o «Nessuno»: restano solo i vetri dietro
    shader: effect.addFragmentShader(Effect.MapTexture, "frost.frag"),
    press: null,            // ultimo clic {x, y, t}
    hovered: null,
    pending: false,
};

function animWindow(w) {
    if (w.windowClass == "plasmashell plasmashell" || w.windowClass == "plasmashell org.kde.plasmashell") {
        return w.hasDecoration;
    }
    const tags = blacklist[w.windowClass];
    if (tags && (tags.length === 0 || tags.includes(w.tag))) return false;
    if (/^Mocha Hover/.test(w.caption || "")) return false;       // la anima mochahover
    if (w.hasDecoration) return true;
    if (w.popupWindow || w.lockScreen || w.outline || w.notification || w.appletPopup) return false;
    if (!w.managed) return false;
    return w.normalWindow || w.dialog;
}

function centre(w) {
    const g = w.frameGeometry || w.geometry || { x: 0, y: 0, width: 0, height: 0 };
    return { x: g.x + g.width / 2, y: g.y + g.height / 2 };
}

function inside(p, g) {
    if (!p || !g) return false;     // finestre senza geometria (interne, appena chiuse)
    return p.x >= g.x && p.y >= g.y && p.x < g.x + g.width && p.y < g.y + g.height;
}

// ------------------------------------------------------------------ apertura e chiusura
// Una finestra, un solo animatore. "Scala" e "Dissolvenza" di KDE, se accese insieme a questo effetto, finiscono in
// un altro momento: all'apertura la sfocatura si spegne per un paio di fotogrammi, in chiusura la finestra gia'
// svanita ricompare debole a grandezza piena. Chi prenota la finestra le ferma. Va fatto PRIMA di
// WindowForceBlurRole, perche' "Scala", fermandosi, lo toglie. "Planata" e "A pezzi" sono scelte di Studio: restano.
function prenota(w, role) {
    if (effects.isEffectLoaded("glide")) return;
    if (role === Effect.WindowClosedGrabRole && effects.isEffectLoaded("fallapart")) return;
    effect.grab(w, role);
}

function opened(w) {
    if (!state.anima || effects.hasActiveFullScreenEffect || !animWindow(w) || !w.visible) return;
    if (effect.isGrabbed(w, Effect.WindowAddedGrabRole)) return;
    prenota(w, Effect.WindowAddedGrabRole);
    const c = centre(w);
    let origin = c;
    const p = state.press;
    if (p && Date.now() - p.t < CLICK_MS && w.screen && inside(p, w.screen.geometry)) {
        origin = { x: p.x, y: p.y };
        state.press = null;      // un clic vale per una finestra sola
    }
    w.mochaOrigin = origin;
    const fromClick = origin !== c;
    const d = animationTime(fromClick ? 270 : 180);
    const anims = [
        // Dissolvenza, scala e spostamento devono finire INSIEME: alla prima che finisce, `animationEnded` toglie
        // WindowForceBlurRole, e finché la finestra è ancora scalata KWin spegnerebbe la sfocatura (lampo di
        // trasparenza, in ogni app sfocata). OutExpo su tutta la durata equivale a OutCubic sul primo 60%.
        { type: Effect.Opacity, from: 0, to: 1, curve: QEasingCurve.OutExpo },
        { type: Effect.Scale, from: fromClick ? 0.18 : 0.85, to: 1, curve: fromClick ? QEasingCurve.OutBack : QEasingCurve.OutCubic },
    ];
    if (fromClick) {
        anims.push({ type: Effect.Translation, from: { value1: origin.x - c.x, value2: origin.y - c.y },
                     to: { value1: 0, value2: 0 }, curve: QEasingCurve.OutCubic });
        anims.push({ type: Effect.Brightness, from: 1.35, to: 1, duration: Math.round(d * 1.3), curve: QEasingCurve.OutQuad });
    }
    w.setData(Effect.WindowForceBlurRole, true);
    w.setData(Effect.WindowForceBackgroundContrastRole, true);
    w.mochaIn = animate({ window: w, duration: d, curve: QEasingCurve.OutCubic, animations: anims });
}

// Le finestre degli strumenti di Mocha si ritirano: si allontanano verso il fondo e svaniscono solo quando sono
// ormai piccole, come nella presentazione. Tutto finisce insieme (vedi sopra: la sfocatura).
function diMocha(w) {
    return /mochaglass|mocha-os|mochastore/i.test(w.windowClass || "");
}

function ritira(w) {
    const g = w.frameGeometry, d = animationTime(320);
    w.setData(Effect.WindowForceBlurRole, true);
    w.setData(Effect.WindowForceBackgroundContrastRole, true);
    w.mochaOut = animate({ window: w, duration: d, animations: [
        { type: Effect.Scale, to: 0.42, curve: QEasingCurve.InOutCubic },
        { type: Effect.Translation, to: { value1: 0, value2: -Math.round((g ? g.height : 0) * 0.06) }, curve: QEasingCurve.InOutCubic },
        { type: Effect.Opacity, to: 0, curve: QEasingCurve.InQuart },
    ] });
}

function closed(w) {
    forget(w);
    if (!state.anima || effects.hasActiveFullScreenEffect || !animWindow(w) || !w.visible || w.skipsCloseAnimation) return;
    if (effect.isGrabbed(w, Effect.WindowClosedGrabRole)) return;
    prenota(w, Effect.WindowClosedGrabRole);
    if (w.mochaIn) { cancel(w.mochaIn); delete w.mochaIn; }
    if (diMocha(w)) { ritira(w); return; }
    const c = centre(w);
    const o = w.mochaOrigin || c;
    const toClick = (o.x !== c.x || o.y !== c.y);
    const d = animationTime(toClick ? 200 : 160);
    const anims = [
        { type: Effect.Opacity, to: 0, curve: QEasingCurve.InCubic },
        { type: Effect.Scale, to: toClick ? 0.18 : 0.85, curve: QEasingCurve.InCubic },
    ];
    if (toClick) {
        anims.push({ type: Effect.Translation, to: { value1: o.x - c.x, value2: o.y - c.y }, curve: QEasingCurve.InCubic });
    }
    w.setData(Effect.WindowForceBlurRole, true);
    w.setData(Effect.WindowForceBackgroundContrastRole, true);
    w.mochaOut = animate({ window: w, duration: d, curve: QEasingCurve.InCubic, animations: anims });
}

effect.animationEnded.connect(function (w) {
    w.setData(Effect.WindowForceBlurRole, null);
    w.setData(Effect.WindowForceBackgroundContrastRole, null);
});

effects.windowDataChanged.connect(function (w, role) {
    if (role == Effect.WindowAddedGrabRole && w.mochaIn && effect.isGrabbed(w, role)) {
        cancel(w.mochaIn); delete w.mochaIn;
    } else if (role == Effect.WindowClosedGrabRole && w.mochaOut && effect.isGrabbed(w, role)) {
        cancel(w.mochaOut); delete w.mochaOut;
    }
});

// ------------------------------------------------------------------ sblocco continuo
// La schermata di blocco consegna l'orologio all'isola; qui le finestre risalgono e pannelli e pillole entrano dal
// loro lato. L'isola non si muove: e' gia' dove l'orologio si e' fermato. Come sopra, tutto finisce insieme.
function risali() {
    if (!state.anima || effects.hasActiveFullScreenEffect) return;
    const d = animationTime(420);
    if (d < 20) return;
    const pile = effects.stackingOrder.filter(w => w.visible && !w.minimized && !w.deleted && w.onCurrentDesktop && !w.lockScreen);
    for (const w of pile) {
        const g = w.geometry, s = w.screen ? w.screen.geometry : null;
        if (!g || !s || w.fullScreen) continue;
        let da = null, scala = 1;
        if (w.dock) {
            const cx = g.x + g.width / 2 - s.x;
            if (g.width < s.width * 0.4 && cx < s.width * 0.35) da = { value1: -g.width * 0.5, value2: 0 };
            else if (g.width < s.width * 0.4 && cx > s.width * 0.65) da = { value1: g.width * 0.5, value2: 0 };
            else da = { value1: 0, value2: (g.y + g.height / 2 < s.y + s.height / 2 ? -1 : 1) * Math.min(80, g.height) };
        } else if (animWindow(w) && (w.caption || "") !== "") {
            da = { value1: 0, value2: Math.min(160, g.height * 0.2) };
            scala = 0.94;
        }
        if (!da) continue;
        w.setData(Effect.WindowForceBlurRole, true);
        w.setData(Effect.WindowForceBackgroundContrastRole, true);
        const anims = [
            { type: Effect.Opacity, from: 0, to: 1, curve: QEasingCurve.OutExpo },
            { type: Effect.Translation, from: da, to: { value1: 0, value2: 0 }, curve: QEasingCurve.OutCubic },
        ];
        if (scala !== 1) anims.push({ type: Effect.Scale, from: scala, to: 1, curve: QEasingCurve.OutCubic });
        if (w.mochaIn) cancel(w.mochaIn);
        w.mochaIn = animate({ window: w, duration: d, animations: anims });
    }
}

// ------------------------------------------------------------------ vetro appannato
function frostable(w) {
    return w.normalWindow && w.managed && w.visible && !w.minimized && !w.deleted && !w.fullScreen
        && !w.keepAbove && w.onCurrentDesktop && !w.popupWindow;
}

function overlaps(a, b) {
    if (!a || !b) return false;
    return a.x < b.x + b.width && b.x < a.x + a.width && a.y < b.y + b.height && b.y < a.y + a.height;
}

function setFrost(w, on) {
    if (!!w.mochaFrostOn === on) return;
    w.mochaFrostOn = on;
    if (w.mochaFrost) { cancel(w.mochaFrost); delete w.mochaFrost; }
    if (on) {
        w.mochaFrost = set({ window: w, duration: animationTime(260), curve: QEasingCurve.OutCubic,
            animations: [{ type: Effect.ShaderUniform, fragmentShader: state.shader, uniform: "frost", from: 0, to: 1 }] });
    } else if (!w.deleted) {
        w.mochaFrost = animate({ window: w, duration: animationTime(180), curve: QEasingCurve.OutCubic,
            animations: [{ type: Effect.ShaderUniform, fragmentShader: state.shader, uniform: "frost", from: 1, to: 0 }] });
    }
}

function forget(w) {
    if (w.mochaFrost) { cancel(w.mochaFrost); delete w.mochaFrost; }
    w.mochaFrostOn = false;
    if (state.hovered === w) state.hovered = null;
}

function refresh() {
    state.pending = false;
    let active = effects.activeWindow;
    // popup dei pannelli, menu, Hover, isola: non sono "la finestra su cui lavori".
    // Prima l'appannatura si toglieva e rimetteva a ogni popup: un lampo sulle finestre dietro.
    if (active && !active.normalWindow) {
        if (!state.lastActive || state.lastActive.deleted) return;
        active = state.lastActive;
    }
    state.lastActive = active;
    const order = effects.stackingOrder;
    const ai = active ? order.indexOf(active) : -1;
    for (let i = 0; i < order.length; i++) {
        const w = order[i];
        if (!w.normalWindow) continue;
        let want = false;
        if (state.frostOn && active && ai >= 0 && w !== active && i < ai && frostable(w) && frostable(active)
                && w.screen === active.screen && overlaps(w.frameGeometry, active.frameGeometry)
                && w !== state.hovered) {
            want = true;
        }
        setFrost(w, want);
    }
}

function later() {
    if (state.pending) return;
    state.pending = true;
    refresh();        // gli eventi arrivano gia' raggruppati da KWin: basta ricalcolare subito
}

function windowAt(p) {
    const order = effects.stackingOrder;
    for (let i = order.length - 1; i >= 0; i--) {
        const w = order[i];
        if (w.visible && !w.minimized && w.onCurrentDesktop && !w.deleted && (w.normalWindow || w.dock)
                && inside(p, w.frameGeometry)) {
            return w.normalWindow ? w : null;
        }
    }
    return null;
}

effects.mouseChanged.connect(function (pos, oldpos, buttons, oldbuttons) {
    if (!pos || !oldpos) return;
    if ((buttons & 1) && !(oldbuttons & 1)) {
        state.press = { x: pos.x, y: pos.y, t: Date.now() };
    }
    if (!state.frostOn || (pos.x === oldpos.x && pos.y === oldpos.y)) return;
    const w = windowAt(pos);
    if (w !== state.hovered) {
        state.hovered = w;
        later();
    }
});

// in KWin 6 molti segnali sono della singola finestra: li si collega a ognuna (con prudenza)
function watch(w) {
    if (w.mochaWatched) return;
    w.mochaWatched = true;
    const on = function (name, fn) { if (w[name] && w[name].connect) w[name].connect(fn); };
    on("windowMinimized", function () { forget(w); later(); });
    on("windowUnminimized", later);
    on("windowFrameGeometryChanged", function () { if (w === effects.activeWindow || w.mochaFrostOn) later(); });
    on("windowFullScreenChanged", later);
    on("windowKeepAboveChanged", later);
}
const sig = function (name, fn) { if (effects[name] && effects[name].connect) effects[name].connect(fn); };
// Finestre di Mocha che si animano da sole: menu e toggle che crescono dalla pillola (plasmashell),
// password di sistema, attività e isola (strumenti Python). Sono superfici layer-shell: senza titolo.
// Niente dissolvenza di KWin sopra la loro, che le faceva partire in ritardo.
function selfAnimated(w) {
    if ((w.caption || "") !== "" || !w.normalWindow) return;
    if (!/^(plasmashell|python3)/.test(w.resourceClass || "")) return;
    effect.grab(w, Effect.WindowAddedGrabRole);
    effect.grab(w, Effect.WindowClosedGrabRole);
}
sig("windowAdded", function (w) { selfAnimated(w); watch(w); opened(w); later(); });
sig("windowClosed", function (w) { closed(w); later(); });
sig("windowActivated", later);
sig("desktopChanged", later);
sig("screenLockingChanged", function (bloccato) { if (!bloccato) risali(); });
sig("stackingOrderChanged", later);
sig("windowMinimized", function (w) { forget(w); later(); });      // versioni di KWin con segnali globali
sig("windowUnminimized", later);
sig("windowFrameGeometryChanged", function (w) { if (w === effects.activeWindow || w.mochaFrostOn) later(); });
effects.stackingOrder.forEach(watch);
if (effect.configChanged && effect.configChanged.connect) effect.configChanged.connect(function () { state.anima = effect.readConfig("Anima", true); });

registerShortcut("MochaGlassFrost", "Mocha OS: vetro appannato sulle finestre dietro", "Meta+Alt+F", function () {
    state.frostOn = !state.frostOn;
    refresh();
});

refresh();
