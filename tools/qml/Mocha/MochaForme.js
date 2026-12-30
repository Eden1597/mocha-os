.pragma library
// Mocha OS: le forme delle icone, uguali a quelle di mochaglass-accent/forme.py (se cambi là, cambia anche qui).
// Originale in mochaglass-lockscreen; le copie stanno in mochaglass-tools/qml/Mocha, nel menu e nella schermata di accesso.
var PUNTI = 120;
function angoli(t, r4) {
    let c = Math.cos(t), s = Math.sin(t);
    const r = r4[c >= 0 ? (s >= 0 ? 1 : 0) : (s >= 0 ? 2 : 3)];
    c = Math.abs(c); s = Math.abs(s);
    const d = 1 / Math.max(c, s);
    if (d * c > 1 - r && d * s > 1 - r) {
        const b = (1 - r) * (c + s);
        return b + Math.sqrt(Math.max(0, b * b - 2 * (1 - r) * (1 - r) + r * r));
    }
    return d;
}
function morbido(t, n) { return 1 / Math.pow(Math.pow(Math.abs(Math.cos(t)), n) + Math.pow(Math.abs(Math.sin(t)), n), 1 / n); }
function distanza(nome, t, raggio) {
    switch (nome) {
    case "quadrato": { const r = 2 * raggio / 100; return angoli(t, [r, r, r, r]); }
    case "cerchio": return 1;
    case "biscotto": return 0.945 + 0.055 * Math.cos(9 * t + Math.PI / 2);
    case "quadrifoglio": {
        const c = 0.44, a = Math.abs(Math.cos(t)), b = Math.abs(Math.sin(t)), k = Math.max(a + b, 1) * c;
        return k + Math.sqrt(Math.max(0, k * k - 2 * c * c + (1 - c) * (1 - c))) + 0.05 * Math.exp(-Math.pow(Math.min(a, b) / 0.10, 2));
    }
    case "esagono": {
        let p = 0;
        for (let k = 0; k < 6; k++) p += Math.pow(Math.max(0, Math.cos(t - k * Math.PI / 3)), 22);
        return Math.pow(p, -1 / 22);
    }
    case "foglia": return angoli(t, [0.36, 1, 0.36, 1]);
    case "goccia": return angoli(t, [1, 0.24, 1, 1]);
    case "arco": return angoli(t, [1, 0.36, 0.36, 1]);
    case "gemma": return morbido(t, 1.45);
    default: return morbido(t, 5);          // «Morbida», anche per «Originale» e per i nomi che non conosco
    }
}
function raggi(nome, raggio, n) {
    const v = [];
    let lim = 0;
    for (let i = 0; i < n; i++) {
        const t = 2 * Math.PI * i / n, r = distanza(nome, t, raggio);
        v.push(r);
        lim = Math.max(lim, r * Math.max(Math.abs(Math.cos(t)), Math.abs(Math.sin(t))));
    }
    return v.map(r => r / lim);
}
// il contorno chiuso, come elenco di [x, y], in un quadrato di lato «lato» con «margine» pixel di aria
function contorno(nome, raggio, lato, margine) {
    const v = raggi(nome, raggio, PUNTI), c = lato / 2, k = Math.max(0, c - margine), p = [];
    for (let i = 0; i <= PUNTI; i++) {
        const t = 2 * Math.PI * i / PUNTI, r = v[i % PUNTI];
        p.push([c + k * r * Math.cos(t), c + k * r * Math.sin(t)]);
    }
    return p;
}
// due iniziali con nome e cognome, una con il solo nome; «(TTY 2)» in fondo non conta
function iniziali(nome) {
    const p = String(nome || "").replace(/\s*\(.*\)\s*$/, "").trim().split(/\s+/).filter(x => x);
    if (!p.length) return "";
    const una = x => Array.from(x)[0].toLocaleUpperCase();
    return p.length > 1 ? una(p[0]) + una(p[p.length - 1]) : una(p[0]);
}
