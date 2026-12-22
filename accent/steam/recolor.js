// Mocha OS per Steam: ricolora TUTTE le regole di stile di Steam sulla palette Catppuccin Mocha.
// Steam scrive i colori dentro migliaia di regole con nomi di classe codificati che cambiano a ogni
// aggiornamento: invece di inseguirli, si leggono le regole e per ogni colore si scrive la versione Mocha
// in un foglio di stile aggiunto in fondo (stessa regola, colore nuovo). Cosi' vale per tutte le pagine
// e sopravvive agli aggiornamenti. I fogli caricati piu' tardi vengono ricolorati quando arrivano.
//   neutri (i grigi-blu di Steam)  -> scala Mocha crust ... text, secondo la luminosita'
//   blu scuri di Steam (pannelli)  -> superfici Mocha; blu vivi -> accento Mocha OS (--mg-accent)
//   verdi / rossi / gialli / ...   -> green / red / yellow / peach / mauve / pink / teal di Mocha
(function () {
  if (window.__mochaRecolor) return;
  window.__mochaRecolor = true;

  const RAMP = ["#11111b", "#181825", "#1e1e2e", "#313244", "#45475a", "#585b70", "#6c7086",
                "#7f849c", "#9399b2", "#a6adc8", "#bac2de", "#cdd6f4"];
  const HUES = [  // [tono minimo, tono massimo, colore Mocha]
    [345, 360, "#f38ba8"], [0, 15, "#f38ba8"], [15, 40, "#fab387"], [40, 70, "#f9e2af"],
    [70, 160, "#a6e3a1"], [160, 185, "#94e2d5"], [255, 290, "#cba6f7"], [290, 345, "#f5c2e7"],
  ];

  const hex = h => { h = h.replace("#", ""); if (h.length === 3 || h.length === 4) h = h.split("").map(c => c + c).join("");
    return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16), h.length === 8 ? parseInt(h.slice(6, 8), 16) / 255 : 1]; };
  function hsl(r, g, b) {
    r /= 255; g /= 255; b /= 255;
    const mx = Math.max(r, g, b), mn = Math.min(r, g, b), l = (mx + mn) / 2;
    if (mx === mn) return [0, 0, l];
    const d = mx - mn, s = l > 0.5 ? d / (2 - mx - mn) : d / (mx + mn);
    let h = mx === r ? (g - b) / d + (g < b ? 6 : 0) : mx === g ? (b - r) / d + 2 : (r - g) / d + 4;
    return [h * 60, s, l];
  }
  const RAMP_RGB = RAMP.map(hex), RAMP_L = RAMP_RGB.map(c => hsl(c[0], c[1], c[2])[2]);
  const lerp = (a, b, t) => a.map((v, i) => Math.round(v + (b[i] - v) * t));
  const toLin = v => { v /= 255; return v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
  const lum = c => 0.2126 * toLin(c[0]) + 0.7152 * toLin(c[1]) + 0.0722 * toLin(c[2]);

  let ACC = hex("__MG_ACCENT__".startsWith("#") ? "__MG_ACCENT__" : "#f4ad7b").slice(0, 3);
  function readAccent() {
    const v = getComputedStyle(document.documentElement).getPropertyValue("--mg-accent").trim();
    if (/^#[0-9a-f]{6}$/i.test(v)) ACC = hex(v).slice(0, 3);
  }

  // neutro -> scala Mocha: luminosita' 0..1 di Steam distribuita sulla scala (scuri piu' fitti)
  function neutral(l) {
    const t = Math.pow(Math.min(1, Math.max(0, l)), 0.85) * (RAMP.length - 1);
    const i = Math.min(RAMP.length - 2, Math.floor(t));
    return lerp(RAMP_RGB[i].slice(0, 3), RAMP_RGB[i + 1].slice(0, 3), t - i);
  }
  function shade(base, l) {   // tiene la luminosita' relativa dell'originale attorno al colore Mocha
    const k = (l - 0.55) * 0.9;
    return k >= 0 ? lerp(base, [255, 255, 255], Math.min(0.6, k)) : lerp(base, [17, 17, 27], Math.min(0.75, -k * 1.4));
  }
  function mapRGBA(r, g, b, a) {
    if (a === 0) return null;
    const [h, s, l] = hsl(r, g, b);
    // ombre e veli neri/bianchi trasparenti: restano (sono profondita', non colore)
    if (a < 0.98 && s < 0.08 && (l < 0.06 || l > 0.94)) return null;
    let out;
    if (s < 0.22 || l < 0.2 || (l > 0.82 && s < 0.6)) out = neutral(l);
    else if (h >= 185 && h < 255 && l < 0.45) out = neutral(l * 1.05); // pannelli blu scuri -> superfici Mocha
    else if (h >= 185 && h < 255) out = shade(ACC, l);          // il blu vivo di Steam -> accento
    else {
      const m = HUES.find(([a0, a1]) => h >= a0 && h < a1);
      out = shade(hex(m ? m[2] : "#cba6f7").slice(0, 3), l);
    }
    return a >= 1 ? "rgb(" + out.join(", ") + ")" : "rgba(" + out.join(", ") + ", " + +a.toFixed(3) + ")";
  }
  const COLOR_RE = /#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})\b|rgba?\(\s*[\d.]+\s*,\s*[\d.]+\s*,\s*[\d.]+\s*(?:,\s*[\d.%]+\s*)?\)/g;
  function mapColorToken(tok) {
    let c;
    if (tok[0] === "#") c = hex(tok);
    else {
      const n = tok.match(/[\d.%]+/g).map(x => x.endsWith("%") ? parseFloat(x) / 100 : parseFloat(x));
      c = [n[0], n[1], n[2], n.length > 3 ? n[3] : 1];
    }
    return mapRGBA(c[0], c[1], c[2], c[3]);
  }
  function mapValue(v) {
    let changed = false;
    const nv = v.replace(COLOR_RE, tok => { const m = mapColorToken(tok); if (m) { changed = true; return m; } return tok; });
    return changed ? nv : null;
  }
  const PROPS = ["color", "background-color", "background-image", "border-color", "border-top-color",
    "border-right-color", "border-bottom-color", "border-left-color", "outline-color", "box-shadow",
    "fill", "stroke", "caret-color", "text-shadow", "text-decoration-color", "column-rule-color"];

  function recolorRule(rule, out) {
    if (rule.cssRules && !rule.selectorText) {        // @media, @supports: si entra dentro
      const inner = [];
      for (const r of rule.cssRules) recolorRule(r, inner);
      if (inner.length && rule.conditionText !== undefined) {
        const kind = rule.constructor.name === "CSSSupportsRule" ? "@supports " : "@media ";
        out.push(kind + rule.conditionText + " {\n" + inner.join("\n") + "\n}");
      }
      return;
    }
    if (!rule.style || !rule.selectorText) return;
    const decl = [];
    for (let i = 0; i < rule.style.length; i++) {
      const p = rule.style[i];
      const v = rule.style.getPropertyValue(p);
      if (!v) continue;
      if (p.startsWith("--")) {                          // anche le variabili di colore di Steam
        if (p.startsWith("--mg-")) continue;
        const nv = mapValue(v);
        if (nv) decl.push(p + ": " + nv + " !important");
        continue;
      }
      if (!PROPS.includes(p) && p !== "background" && p !== "border") continue;
      const nv = mapValue(v);
      if (nv) decl.push(p + ": " + nv + " !important");
    }
    // :where() = specificita' zero: !important batte comunque Steam, ma lo strato Mocha OS vince sempre
    if (decl.length) out.push(wrapSel(rule.selectorText) + " { " + decl.join("; ") + " }");
  }

  // ---- secondo passaggio, solo dove ci sono fogli illeggibili (negozio, comunita') ----
  // Si guarda il colore che l'elemento ha davvero sullo schermo: se e' un colore di Steam (non Mocha),
  // gli si scrive accanto la versione Mocha. I colori gia' Mocha (palette o accento) non si toccano,
  // cosi' lo strato fatto a mano resta padrone.
  const PALETTE = RAMP_RGB.map(c => c.slice(0, 3)).concat(
    ["#f38ba8", "#fab387", "#f9e2af", "#a6e3a1", "#94e2d5", "#cba6f7", "#f5c2e7", "#7f849c"].map(c => hex(c).slice(0, 3)));
  const isMocha = c => PALETTE.concat([ACC]).some(p => Math.abs(p[0] - c[0]) + Math.abs(p[1] - c[1]) + Math.abs(p[2] - c[2]) < 14);
  function liveValue(v) {
    let changed = false;
    const nv = v.replace(COLOR_RE, tok => {
      const n = tok.match(/[\d.]+/g).map(Number);
      if (isMocha(n)) return tok;
      const m = mapRGBA(n[0], n[1], n[2], n.length > 3 ? n[3] : 1);
      if (m) { changed = true; return m; }
      return tok;
    });
    return changed ? nv : null;
  }
  const LIVE_PROPS = ["background-color", "color", "border-top-color", "border-right-color", "border-bottom-color", "border-left-color"];
  const seen = new WeakSet();
  // le correzioni non vanno sull'elemento (vincerebbero su tutto): ogni combinazione di colori diventa
  // una regola :where([data-mg="n"]) a specificita' zero, raccolta in un unico foglio
  const groups = new Map();
  let liveSheet = null, liveDirty = false;
  function liveFlush() {
    liveDirty = false;
    if (!liveSheet) {
      liveSheet = document.createElement("style");
      liveSheet.id = "mochaglass-recolor-live";
      const head = document.head || document.documentElement;
      head.insertBefore(liveSheet, head.firstChild);
    }
    let css = "";
    for (const [decl, id] of groups) css += ':where([data-mg="' + id + '"]) { ' + decl + " }\n";
    liveSheet.textContent = css;
  }
  function liveFix(el) {
    if (seen.has(el) || !el.getBoundingClientRect) return;
    seen.add(el);
    const cs = getComputedStyle(el);
    const decl = [];
    for (const p of LIVE_PROPS) {
      if (p.startsWith("border") && cs.getPropertyValue(p.replace("color", "width")) === "0px") continue;
      const v = cs.getPropertyValue(p);
      if (!v || v === "rgba(0, 0, 0, 0)") continue;
      const nv = liveValue(v);
      if (nv) decl.push(p + ": " + nv + " !important");
    }
    const bi = cs.backgroundImage;
    if (bi && bi.includes("gradient")) {
      const nv = liveValue(bi);
      if (nv) decl.push("background-image: " + nv + " !important");
    }
    if (!decl.length) return;
    const key = decl.join("; ");
    if (!groups.has(key)) { groups.set(key, groups.size + 1); liveDirty = true; }
    el.setAttribute("data-mg", groups.get(key));
  }
  let liveOn = false, queue = [];
  function liveDrain(deadline) {
    while (queue.length && (!deadline || deadline.timeRemaining() > 2)) liveFix(queue.shift());
    if (liveDirty) liveFlush();
    if (queue.length) requestIdleCallback(liveDrain);
  }
  function liveQueue(root) {
    if (!root || root.nodeType !== 1) return;
    queue.push(root, ...root.querySelectorAll("*"));
    requestIdleCallback(liveDrain);
  }
  function startLive() {
    if (liveOn || !document.body) return;
    liveOn = true;
    liveQueue(document.body);
    new MutationObserver(ms => { for (const m of ms) for (const n of m.addedNodes) liveQueue(n); })
      .observe(document.body, { childList: true, subtree: true });
  }

  const fetched = new Set();
  function fetchSheet(href) {
    if (fetched.has(href)) return;
    fetched.add(href);
    fetch(href, { credentials: "omit" }).then(r => r.ok ? r.text() : "").then(text => {
      if (!text) { startLive(); return; }
      const sheet = new CSSStyleSheet();
      try { sheet.replaceSync(text.replace(/@import[^;]+;/g, "")); } catch (e) { return; }
      const out = [];
      for (const r of sheet.cssRules) recolorRule(r, out);
      if (out.length) inject(out);
    }).catch(() => { if (document.body) startLive(); else addEventListener("DOMContentLoaded", startLive); });
  }
  function inject(out) {
    const el = document.createElement("style");
    el.id = "mochaglass-recolor-" + Date.now() + "-" + Math.random().toString(36).slice(2, 6);
    el.textContent = out.join("\n");
    const head = document.head || document.documentElement;
    head.insertBefore(el, head.firstChild);
  }

  function isOwn(sh) {
    const n = sh.ownerNode;
    if (n && n.id && n.id.startsWith("mochaglass")) return true;
    if (sh.href && /MochaGlass|mochaglass/.test(sh.href)) return true;
    try { return sh.cssRules.length > 0 && /Mocha OS|--mg-/.test(sh.cssRules[0].cssText + (n ? (n.textContent || "").slice(0, 300) : "")); }
    catch (e) { return false; }
  }

  function wrapSel(sel) {
    // gli pseudo-elementi (::before, ::-webkit-scrollbar...) non possono stare dentro :where()
    return sel.split(/,(?![^(]*\))/).map(part => {
      const m = part.match(/^(.*?)(::?(?:before|after|placeholder|selection|-webkit-[\w-]+|first-line|first-letter|marker)(?:\([^)]*\))?(?::[\w-]+)*)\s*$/i);
      const base = (m ? m[1] : part).trim();
      if (!base) return part.trim();
      return ":where(" + base + ")" + (m ? m[2] : "");
    }).join(", ");
  }

  const done = new WeakSet();
  function run() {
    readAccent();
    const out = [];
    for (const sh of Array.from(document.styleSheets)) {
      if (done.has(sh) || isOwn(sh)) continue;
      let rules;
      try { rules = sh.cssRules; } catch (e) { rules = null; }
      done.add(sh);
      if (rules) { for (const r of rules) recolorRule(r, out); continue; }
      // foglio di un altro dominio (negozio, comunita'): si scarica il testo e si legge da li'
      if (sh.href) fetchSheet(sh.href);
    }
    if (out.length) inject(out);   // prima dello strato Mocha OS fatto a mano, cosi' quello vince
  }
  // ---- ponte verso le finestre a comparsa di Big Picture (menu Steam, menu rapido, notifiche) ----
  // Millennium non mette il tema in quelle finestre: dalla finestra principale le si trova e ci si
  // copiano il foglio Mocha OS, i colori e questo stesso motore.
  function popupBridge() {
    const me = document.querySelector('script[src*="MochaGlass/recolor.js"]');
    const css = document.querySelector('link[href*="MochaGlass/mocha-os.css"]');
    const root = document.getElementById("RootColors");
    if (!me || !css) return;
    let host;
    try { host = window.opener && window.opener.SteamUIStore ? window.opener : null; } catch (e) { host = null; }
    if (!host) return;
    const dress = w => {
      try {
        const d = w && w.document;
        if (!d || !d.head || d === document || d.getElementById("mochaglass-popup-theme")) return;
        if (d.querySelector('link[href*="MochaGlass/mocha-os.css"]')) return;   // gia' fatto da Millennium
        const l = d.createElement("link");
        l.id = "mochaglass-popup-theme"; l.rel = "stylesheet"; l.href = css.href;
        d.head.appendChild(l);
        if (root) { const st = d.createElement("style"); st.id = "mochaglass-popup-colors"; st.textContent = root.textContent; d.head.appendChild(st); }
        const s = d.createElement("script"); s.src = me.src; d.head.appendChild(s);
      } catch (e) { /* finestra chiusa o di un altro dominio */ }
    };
    const sweep = () => {
      try {
        const wi = host.SteamUIStore.ActiveWindowInstance;
        const ctx = wi && wi.m_FocusNavContext;
        for (const t of (ctx && ctx.m_rgGamepadNavigationTrees) || []) dress(t.m_window);
        if (ctx) dress(ctx.m_activeWindow);
      } catch (e) {}
    };
    sweep();
    setInterval(sweep, 2500);
  }
  const isGamepad = () => document.body && document.body.classList.contains("GamepadUIPopupWindowBody");
  if (isGamepad()) popupBridge();
  else addEventListener("load", () => { if (isGamepad()) popupBridge(); });

  // ---- bagliore delle copertine: al passaggio del mouse la copertina si illumina del suo colore
  // (media dei pixel piu' saturi). Se l'immagine non si puo' leggere resta l'accento.
  const coverRGB = (img) => {
    try {
      const c = document.createElement("canvas"); c.width = c.height = 12;
      const g = c.getContext("2d", { willReadFrequently: true });
      g.drawImage(img, 0, 0, 12, 12);
      const d = g.getImageData(0, 0, 12, 12).data;
      let r = 0, gg = 0, b = 0, w = 0;
      for (let i = 0; i < d.length; i += 4) {
        const mx = Math.max(d[i], d[i + 1], d[i + 2]), mn = Math.min(d[i], d[i + 1], d[i + 2]);
        const k = (mx - mn) / 255 * (mx / 255) + 0.02;     // conta di piu' i colori vivi e chiari
        r += d[i] * k; gg += d[i + 1] * k; b += d[i + 2] * k; w += k;
      }
      if (!w) return null;
      let [R, G, B] = [r / w, gg / w, b / w];
      const avg = (R + G + B) / 3;                          // colori piu' vivi: il bagliore non e' mai grigio
      [R, G, B] = [R, G, B].map((v) => Math.max(0, avg + (v - avg) * 2.4));
      const m = Math.max(R, G, B);
      if (m < 170) { const f = 170 / Math.max(m, 1); R *= f; G *= f; B *= f; }   // mai un bagliore spento
      return [R, G, B].map((v) => Math.round(Math.min(255, v))).join(", ");
    } catch (e) { return null; }
  };
  document.addEventListener("mouseover", (ev) => {
    const box = ev.target && ev.target.closest && ev.target.closest(".LibraryItemBox, .RecentGame, .PlayNextSuggestion");
    if (!box || box.dataset.mgCover) return;
    const img = box.querySelector("img");
    if (!img || !img.complete || !img.naturalWidth || img.src.startsWith("data:")) return;
    box.dataset.mgCover = "1";
    const rgb = coverRGB(img);
    if (rgb) box.style.setProperty("--mg-cover-rgb", rgb);
  }, { passive: true });

  run();
  let pending = null;
  new MutationObserver(() => { clearTimeout(pending); pending = setTimeout(run, 120); })
    .observe(document.head || document.documentElement, { childList: true, subtree: true });
  window.__mochaRecolorRun = run;
})();
