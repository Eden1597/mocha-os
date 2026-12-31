// Mocha TV: navigazione "da divano" dentro i siti di streaming (Netflix, Prime Video, Disney+...).
// Frecce (o croce/levetta del controller): la selezione salta al riquadro più vicino in quella direzione.
// Invio: apre. Indietro (gestito da Mocha TV): chiude finestre e pannelli, poi torna alla pagina prima.
// Mentre un video va a tutto schermo le frecce restano al sito (avanti/indietro, volume).
(function () {
    if (window.__mochaNav) return;
    // YouTube TV ha già la sua navigazione con le frecce: non ci mettiamo in mezzo
    if (/(^|\.)youtube\.com$/.test(location.hostname) && location.pathname.startsWith("/tv")) return;
    const SEL = 'a[href], button, [role="button"], [role="link"], [role="tab"], [role="menuitem"], [role="option"], ' +
                'input, select, textarea, [tabindex]:not([tabindex="-1"]), summary';
    let cur = null, acc = "#fab387", beforeModal = null;   // beforeModal: dove tornare quando si chiude un pannello

    const style = document.createElement("style");
    function paint() {
        style.textContent = '.mocha-nav-focus{outline:4px solid ' + acc + ' !important;outline-offset:3px !important;' +
            'border-radius:10px;box-shadow:0 0 0 8px ' + acc + '33, 0 10px 30px #0008 !important;transition:outline-offset .15s}';
    }
    paint();
    (document.head || document.documentElement).appendChild(style);

    // ---- pagina intera, comprese le parti incapsulate (shadow DOM: Disney+ e altri lettori)
    function up(el) { const p = el.parentNode; return p instanceof ShadowRoot ? p.host : el.parentElement; }
    function inside(box, el) { for (let x = el; x; x = up(x)) if (x === box) return true; return false; }
    function closestDeep(el, sel) { for (let x = el; x; x = up(x)) if (x.matches && x.matches(sel)) return x; return null; }
    function deepAll(sel, root) {
        const out = [], walk = r => {
            out.push(...r.querySelectorAll(sel));
            for (const h of r.querySelectorAll("*")) if (h.shadowRoot) walk(h.shadowRoot);
        };
        walk(root || document);
        if (root && root.shadowRoot) walk(root.shadowRoot);
        return out;
    }
    function visible(el) {
        const r = el.getBoundingClientRect();
        if (r.width < 8 || r.height < 8) return false;
        if (closestDeep(el, '[aria-hidden="true"]') || el.disabled) return false;
        const cs = getComputedStyle(el);
        if (cs.visibility === "hidden" || cs.display === "none" || parseFloat(cs.opacity) < 0.05) return false;
        // fuori dallo schermo in orizzontale = nascosto dentro un carosello: non si salta lì
        if (r.right < 0 || r.left > innerWidth) return false;
        return true;
    }
    // un contenitore grande quasi quanto lo schermo (es. tutto il lettore di Netflix, che è «cliccabile»)
    // non è un pulsante: non si seleziona e non nasconde i pulsanti veri che ha dentro
    function huge(el) {
        const r = el.getBoundingClientRect();
        return r.width * r.height > innerWidth * innerHeight * 0.45;
    }
    // Elementi cliccabili uno dentro l'altro:
    //  - un gruppo con 2+ pulsanti dentro (es. la barra del lettore di Netflix) non si seleziona: contano i pulsanti
    //  - un solo cliccabile dentro un altro (es. il link dentro la copertina di un titolo): conta il più esterno
    // un avviso (es. i cookie) può coprire la pagina senza dichiararsi finestra: ciò che ci sta sotto non si sceglie
    function hitAt(x, y) {
        let r = document, h = null;
        for (;;) { const e = r.elementFromPoint(x, y); if (!e || e === h) return h; h = e; if (!e.shadowRoot) return h; r = e.shadowRoot; }
    }
    function opaque(el) { const m = /rgba?\(([^)]+)\)/.exec(getComputedStyle(el).backgroundColor); if (!m) return false;
        const p = m[1].split(/[ ,\/]+/); return p.length < 4 || parseFloat(p[3]) >= 0.5; }
    function covered(el) {
        const r = el.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2;
        if (x < 0 || y < 0 || x >= innerWidth || y >= innerHeight) return false;
        const h = hitAt(x, y);
        if (!h || inside(el, h) || inside(h, el)) return false;
        for (let c = h; c && !inside(c, el); c = up(c)) {
            const q = c.getBoundingClientRect();
            if (q.width * q.height > innerWidth * innerHeight * 0.08 && opaque(c)) return true;
        }
        return false;
    }
    // un riquadro di testo che si può solo scorrere non è un pulsante
    function prose(el) { return el.tabIndex >= 0 && !el.matches('a, button, input, select, textarea, summary, [role]') &&
                                (el.textContent || "").trim().length > 200; }
    function candidates() {
        const all = deepAll(SEL).filter(e => !huge(e) && visible(e) && !prose(e) && !covered(e));
        const set = new Set(all), parent = new Map(), kids = new Map();
        for (const e of all) {
            let p = up(e);
            while (p && !set.has(p)) p = up(p);
            if (p) { parent.set(e, p); kids.set(p, (kids.get(p) || 0) + 1); }
        }
        return all.filter(e => {
            if ((kids.get(e) || 0) >= 2) return false;
            const p = parent.get(e);
            return !(p && (kids.get(p) || 0) < 2);
        });
    }
    function modal() {      // se c'è una finestra sopra (anteprima del titolo, menu), si naviga solo lì dentro
        // un riquadro dentro la pagina (es. l'errore sul video di Twitch) o senza niente da premere non è una finestra
        const floating = d => { for (let x = d; x && x !== document.body; x = up(x)) if (getComputedStyle(x).position === "fixed") return true; return false; };
        const big = d => { const r = d.getBoundingClientRect(); return r.width * r.height > innerWidth * innerHeight * 0.25; };
        const ds = deepAll('[role="dialog"], [aria-modal="true"], .previewModal--container').filter(d => visible(d) &&
            (d.getAttribute("aria-modal") === "true" || floating(d) || big(d)) && deepAll(SEL, d).some(visible));
        return ds.length ? ds[ds.length - 1] : null;
    }
    // il pulsante principale di una scheda: Riprendi / Riproduci / Guarda (o il link al lettore)
    const PLAY_TXT = /^\s*(riprendi|riproduci|guarda|play|resume|continua|continue|watch|reproducir|ver|seguir viendo|abspielen|ansehen|fortsetzen|weiter|lecture|lire|regarder|reprendre|assistir|continuar|retomar)/i;
    function playButton(box) {
        const els = candidates().filter(e => inside(box, e));
        return els.find(e => /play|resume/i.test(e.getAttribute("data-uia") || "")) ||
               els.find(e => PLAY_TXT.test(e.getAttribute("aria-label") || "") || PLAY_TXT.test(e.textContent || "")) ||
               els.find(e => /\/(watch|play|video)\//.test(e.getAttribute("href") || "")) || null;
    }
    function mark(el) {
        el.classList.add("mocha-nav-focus");
        if (el.__mochaOld === undefined) el.__mochaOld = el.getAttribute("style");
        el.style.setProperty("outline", "4px solid " + acc, "important");
        el.style.setProperty("outline-offset", "3px", "important");
    }
    function unmark(el) {
        el.classList.remove("mocha-nav-focus");
        if (el.__mochaOld !== undefined) {
            if (el.__mochaOld === null) el.removeAttribute("style"); else el.setAttribute("style", el.__mochaOld);
            delete el.__mochaOld;
        }
    }
    function center(r) { return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; }
    function focusOn(el) {
        if (cur) unmark(cur);
        cur = el;
        mark(el);
        try { el.focus({ preventScroll: true }); } catch (e) {}
        // nel lettore la pagina non deve MAI scorrere (sposterebbe il video «oltre la pagina»);
        // altrove scorre solo se il riquadro scelto è fuori dallo schermo
        if (ctrl || playerBox()) { unscroll(); return; }
        const r = el.getBoundingClientRect();
        if (r.top < 0 || r.bottom > innerHeight)
            el.scrollIntoView({ block: "center", inline: "nearest", behavior: "smooth" });
    }
    function unscroll() {          // riporta a posto il lettore se qualcosa l'ha fatto scorrere
        if (scrollX || scrollY) scrollTo(0, 0);
        for (let x = playerBox(); x && x !== document.documentElement; x = up(x))
            if (x.scrollTop || x.scrollLeft) { x.scrollTop = 0; x.scrollLeft = 0; }
    }
    function onScreen(el) {
        const r = el.getBoundingClientRect();
        return r.top >= -r.height / 2 && r.bottom <= innerHeight + r.height / 2 && r.left >= -r.width / 2 && r.right <= innerWidth + r.width / 2;
    }
    function describe(el) {
        if (!el) return "nessuno";
        const r = el.getBoundingClientRect();
        return (el.getAttribute("data-uia") || el.getAttribute("aria-label") || el.id || el.tagName) + "@" + Math.round(r.left) + "," + Math.round(r.top);
    }
    const NO_COOKIE = /^(continua senza accettare|rifiuta( tutt[oi])?|solo (i )?necessari|reject( all)?|decline|continue without accepting|rechazar( tod[oa]s?)?|continuar sin aceptar|s[oó]lo (las )?necesarias|(alle )?ablehnen|nur (notwendige|erforderliche)|(tout )?refuser( tout)?|continuer sans accepter|(rejeitar|recusar)( tud[oa]| todos)?|continuar sem aceitar|accetta (solo )?(i )?cookie strettamente)\b.{0,14}$/i;
    function move(dir, area) {
        let box = modal();
        if (area && !(box && inside(area, box))) box = area;
        let list = candidates();
        if (area) list = list.filter(onScreen);
        if (box) {
            if (cur && cur.isConnected && !inside(box, cur)) beforeModal = cur;
            list = list.filter(e => inside(box, e));
        }
        if (!list.length) return false;
        if (!cur || !cur.isConnected || !visible(cur) || (box && !inside(box, cur))) {
            // avviso dei cookie: si parte dal pulsante che rifiuta quelli facoltativi
            const no = list.find(e => onScreen(e) && NO_COOKIE.test((e.innerText || "").trim().replace(/\s+/g, " ")));
            if (no) { focusOn(no); return true; }
            list.sort((a, b) => { const ra = a.getBoundingClientRect(), rb = b.getBoundingClientRect();
                return (Math.max(0, ra.top) + ra.left * 0.3) - (Math.max(0, rb.top) + rb.left * 0.3); });
            focusOn(list.find(e => e.getBoundingClientRect().top >= 0) || list[0]);
            return true;
        }
        const rc = cur.getBoundingClientRect(), c = center(rc);
        let best = null, bestScore = Infinity, bestMain = 0, campo = null, campoMain = Infinity;
        for (const el of list) {
            if (el === cur || inside(el, cur) || inside(cur, el)) continue;
            const r = el.getBoundingClientRect(), p = center(r);
            let main, side, overlap;
            if (dir === "Left" || dir === "Right") {
                main = dir === "Right" ? r.left - rc.right : rc.left - r.right;
                if (main < -rc.width / 2) continue;
                overlap = Math.min(r.bottom, rc.bottom) - Math.max(r.top, rc.top);
                side = Math.abs(p.y - c.y);
            } else {
                main = dir === "Down" ? r.top - rc.bottom : rc.top - r.bottom;
                if (main < -rc.height / 2) continue;
                overlap = Math.min(r.right, rc.right) - Math.max(r.left, rc.left);
                side = Math.abs(p.x - c.x);
            }
            const score = Math.max(0, main) + side * (overlap > 0 ? 0.3 : 2.5);
            if (score < bestScore) { bestScore = score; best = el; bestMain = main; }
            if ((dir === "Up" || dir === "Down") && main >= 0 && main < campoMain && side < innerWidth * 0.4 && scrivibile(el) && onScreen(el)) { campo = el; campoMain = main; }
        }
        // un campo dove scrivere non si scavalca: su Netflix si passava dal logo al fondo pagina saltando l'email
        if (campo && best !== campo && bestMain - campoMain > innerHeight * 0.15) best = campo;
        if (best) { focusOn(best); return true; }
        // in fondo a una riga: la pagina scorre un po' (carica altri titoli)
        if (!area && (dir === "Down" || dir === "Up")) { scrollBy({ top: (dir === "Down" ? 1 : -1) * innerHeight * 0.6, behavior: "smooth" }); return true; }
        return false;
    }
    // Solo il lettore vero si tiene le frecce (avanti/indietro, volume). Le anteprime che partono da sole
    // (trailer in cima alla pagina, video nella scheda del titolo) NON contano: lì le frecce restano nostre.
    const WATCH_URL = /\/(watch|play|player|video)(\/|$)/i;
    const PLAYER = '[data-uia="player"], [data-uia*="video-canvas"], .watch-video, [class*="webPlayer"], [class*="atvwebplayersdk"], ' +
                   'disney-web-player, [class*="btm-media"], [class*="hudson"], [id="player"], [class*="vjs-"], [class*="video-player"]';
    const PREVIEW = '.billboard, [class*="billboard"], [class*="previewModal"], [class*="preview"], [class*="hero"], [class*="trailer"], ' +
                    '[role="dialog"], [aria-modal="true"]';
    function playerVideo() {      // il video del lettore vero (anche in pausa), o null
        return deepAll("video").find(v => {
            if (v.getBoundingClientRect().width < innerWidth * 0.6 || closestDeep(v, PREVIEW)) return false;
            return !!document.fullscreenElement || WATCH_URL.test(location.pathname) || !!closestDeep(v, PLAYER);
        }) || null;
    }
    // il contenitore del lettore INTERO (video + barra dei pulsanti), non il solo riquadro del video:
    // su Netflix il video sta in «video-canvas» e la barra è fuori, accanto
    function playerBox() {
        const v = playerVideo();
        if (!v) return null;
        if (document.fullscreenElement) return document.fullscreenElement;
        if (WATCH_URL.test(location.pathname)) return document.body;     // pagina del lettore: è tutta lettore
        let el = closestDeep(v, PLAYER);
        while (el && up(el) && closestDeep(up(el), PLAYER)) el = closestDeep(up(el), PLAYER);
        // risale finché dentro ci sono anche dei pulsanti
        while (el && el !== document.body && deepAll("button, [role=button]", el).length < 2) el = up(el);
        return el || document.body;
    }

    // ---- «modalità pulsanti» del lettore: giù/su mostra la barra in basso, frecce tra i pulsanti, Invio preme,
    // Esc/B esce (e le frecce tornano ad avanzare/indietro nel video). Si chiude da sola dopo un po' di inattività.
    let ctrl = false, ctrlIdle = 0, ctrlTimer = null;
    function reveal() {
        const b = playerBox(); if (!b) return;
        const r = b.getBoundingClientRect();
        const opt = { bubbles: true, clientX: r.left + r.width / 2 + (Math.random() * 6 - 3), clientY: r.top + r.height * 0.85 };
        for (const t of ["pointermove", "mousemove"]) b.dispatchEvent(new (t === "pointermove" ? PointerEvent : MouseEvent)(t, opt));
        console.info("mocha-tv:reveal");          // Mocha TV muove davvero il puntatore (quello simulato non basta)
    }
    function ctrlButtons(b) {
        return candidates().filter(e => inside(b, e) && e.getBoundingClientRect().top > innerHeight * 0.55);
    }
    function ctrlEnter() {
        const b = playerBox(); if (!b) return false;
        ctrl = true; ctrlIdle = Date.now(); unscroll(); reveal();
        clearInterval(ctrlTimer);
        ctrlTimer = setInterval(() => {
            if (!ctrl || !playerBox() || Date.now() - ctrlIdle > 8000) { ctrlExit(); return; }
            reveal();
        }, 1200);
        setTimeout(() => {          // la barra compare con un'animazione: si sceglie il pulsante dopo
            const bs = ctrlButtons(b);
            const first = bs.find(e => /play|pause/i.test((e.getAttribute("data-uia") || "") + (e.getAttribute("aria-label") || "")))
                       || bs.sort((x, y) => x.getBoundingClientRect().left - y.getBoundingClientRect().left)[0];
            if (first) focusOn(first); else if (!move("Down", b)) ctrlExit();
            console.info("mocha-tv:pulsanti " + JSON.stringify({ url: location.pathname, box: (b.getAttribute("data-uia") || b.className || b.tagName).toString().slice(0, 60),
                trovati: bs.length, scelto: first ? (first.getAttribute("data-uia") || first.getAttribute("aria-label") || first.tagName) : null,
                tutti: candidates().filter(e => inside(b, e)).slice(0, 25).map(e => (e.getAttribute("data-uia") || e.getAttribute("aria-label") || e.tagName) + "@" + Math.round(e.getBoundingClientRect().top)) }));
        }, 450);
        return true;
    }
    function ctrlExit() {
        if (ctrl) console.info("mocha-tv:esco dalla barra");
        ctrl = false; clearInterval(ctrlTimer);
        if (cur) { unmark(cur); cur = null; }
    }
    function scrivibile(el) {
        return el.tagName === "TEXTAREA" || el.isContentEditable ||
               (el.tagName === "INPUT" && !/^(checkbox|radio|button|submit|reset|image|range|color|file|hidden)$/i.test(el.type));
    }
    function typing() {
        const a = document.activeElement;
        return a && (a.tagName === "INPUT" || a.tagName === "TEXTAREA" || a.isContentEditable);
    }

    addEventListener("keydown", e => {
        if (e.ctrlKey || e.altKey || e.metaKey) return;
        const k = e.key;
        if (k === "F9") {       // Y del controller: il video più grande a tutto schermo, o indietro
            e.preventDefault(); e.stopImmediatePropagation();
            if (document.fullscreenElement) { document.exitFullscreen(); return; }
            const area = v => { const r = v.getBoundingClientRect(); return r.width * r.height; };
            const v = deepAll("video").filter(v => area(v) > 40000).sort((a, b) => area(b) - area(a))[0];
            if (!v) return;
            let box = v;        // il contenitore del lettore, così restano i suoi pulsanti
            for (let x = up(v); x && area(x) < area(v) * 1.3; x = up(x)) box = x;
            (box.requestFullscreen ? box : v).requestFullscreen().catch(() => {});
            return;
        }
        const pb = playerBox();
        if (!pb && k.startsWith("Arrow") && WATCH_URL.test(location.pathname))
            console.info("mocha-tv:lettore non riconosciuto " + JSON.stringify(deepAll("video").map(v =>
                [Math.round(v.getBoundingClientRect().width), (closestDeep(v, PREVIEW) || {}).className || "", (up(v) || {}).className || ""])));
        if (pb) {
            const stop = () => { e.preventDefault(); e.stopImmediatePropagation(); };
            if (!ctrl) {
                if (k === "ArrowDown" || k === "ArrowUp") { stop(); reveal(); ctrlEnter(); }
                return;                                   // il resto (sinistra/destra, spazio, invio) al lettore
            }
            ctrlIdle = Date.now(); unscroll(); reveal();
            if (k.startsWith("Arrow")) {
                stop();
                const from = describe(cur), moved = move(k.slice(5), pb);
                console.info("mocha-tv:tasto " + k + " da " + from + " a " + describe(cur) + (moved ? "" : " (fermo)") +
                             " · schermo " + innerWidth + "x" + innerHeight + " scroll " + Math.round(scrollY));
                if (!moved && k === "ArrowUp") ctrlExit();   // su dal primo rigo: si torna al video
            } else if (k === "Enter" || k === " ") {
                stop();
                console.info("mocha-tv:invio su " + describe(cur));
                if (cur && cur.isConnected) cur.click();
            }
            return;
        }
        if (ctrl) ctrlExit();
        if (k.startsWith("Arrow")) {
            // in un campo sinistra/destra muovono il cursore; dal bordo del testo si passa al riquadro accanto
            if (typing() && (k === "ArrowLeft" || k === "ArrowRight")) {
                const a = document.activeElement, n = (a.value === undefined ? a.textContent : a.value).length;
                let pos = null; try { pos = a.selectionStart; } catch (x) {}
                if (n && pos !== null && pos !== (k === "ArrowLeft" ? 0 : n)) return;
            }
            if (move(k.slice(5))) { e.preventDefault(); e.stopImmediatePropagation(); }
        } else if ((k === "Enter" || k === " ") && !typing()) {
            const box = modal();
            // scheda aperta ma selezione rimasta fuori: Invio = Riprendi / Riproduci
            if (box && (!cur || !cur.isConnected || !inside(box, cur))) {
                const p = playButton(box);
                if (p) { e.preventDefault(); e.stopImmediatePropagation(); focusOn(p); p.click(); }
                return;
            }
            if (!cur || !cur.isConnected) return;
            e.preventDefault(); e.stopImmediatePropagation();
            const before = box;
            cur.click();
            // se si è aperta la scheda del titolo, la selezione va subito su «Riprendi»
            let tries = 0;
            const t = setInterval(() => {
                const m = modal();
                if (m && m !== before) { const p = playButton(m); if (p) { focusOn(p); clearInterval(t); return; } }
                if (++tries > 20) clearInterval(t);
            }, 100);
        }
    }, true);
    // il mouse vero toglie la selezione; NON i piccoli spostamenti che fa Mocha TV per tenere visibile la barra del lettore
    // il lettore resta nero se manca la decodifica H.264: lo dico, una volta per pagina
    let detto = false;
    const guasto = v => { if (!detto && v && v.tagName === "VIDEO" && v.error && /DECODER_ERROR_NOT_SUPPORTED/.test(v.error.message || "")) {
        detto = true; console.warn("MOCHA_VIDEO_NO"); } };
    addEventListener("error", e => guasto(e.target), true);
    setTimeout(() => document.querySelectorAll("video").forEach(guasto), 1500);      // già fallito prima di arrivare qui
    addEventListener("mousemove", e => {
        if (!e.isTrusted || !cur || ctrl) return;
        if (Math.abs(e.movementX) + Math.abs(e.movementY) < 8) return;
        unmark(cur); cur = null;
    }, { passive: true });

    window.__mochaNav = {
        // il film è già partito? (lo chiede tvavvia.js) I trailer sullo sfondo di Prime Video usano lo stesso lettore, ma muti
        scelto() { return cur && cur.isConnected ? cur : null; },
        lettore(premuto) { const v = playerVideo(); return !!v && !v.muted && (premuto || !!document.fullscreenElement || WATCH_URL.test(location.pathname)); },
        setAccent(a) { acc = a; paint(); },
        // tasto Indietro: true se ha chiuso qualcosa nella pagina (tutto schermo, finestra, menu)
        back() {
            if (ctrl) { ctrlExit(); return true; }       // prima si esce dalla barra dei pulsanti
            if (document.fullscreenElement) { document.exitFullscreen(); return true; }
            const box = modal();
            if (box) {
                const x = box.querySelector('[data-uia*="close"], [aria-label*="lose"], [aria-label*="hiudi"], [aria-label*="errar"], [aria-label*="chlie"], [aria-label*="ermer"], [aria-label*="echar"], button[class*="close"]');
                if (x) x.click();
                else document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", code: "Escape", keyCode: 27, bubbles: true }));
                setTimeout(() => { if (beforeModal && beforeModal.isConnected && visible(beforeModal)) focusOn(beforeModal);
                                   beforeModal = null; }, 250);
                return true;
            }
            return false;
        }
    };
})();
