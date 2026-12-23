"use strict";
// ---------------------------------------------------------------- cifratura: ChaCha20-Poly1305 (RFC 8439)
// Il browser offre la sua solo alle pagine https; qui siamo su http nella rete di casa, quindi è scritta a mano.
const Cifra = (() => {
  const u32 = (b, i) => (b[i] | b[i + 1] << 8 | b[i + 2] << 16 | b[i + 3] << 24) >>> 0;
  function blocco(k, n, c, out) {
    const s = new Uint32Array(16);
    s[0] = 0x61707865; s[1] = 0x3320646e; s[2] = 0x79622d32; s[3] = 0x6b206574;
    for (let i = 0; i < 8; i++) s[4 + i] = k[i];
    s[12] = c; s[13] = n[0]; s[14] = n[1]; s[15] = n[2];
    let a0 = s[0], a1 = s[1], a2 = s[2], a3 = s[3], b0 = s[4], b1 = s[5], b2 = s[6], b3 = s[7],
        c0 = s[8], c1 = s[9], c2 = s[10], c3 = s[11], d0 = s[12], d1 = s[13], d2 = s[14], d3 = s[15];
    for (let r = 0; r < 10; r++) {
      a0 = a0 + b0 | 0; d0 ^= a0; d0 = d0 << 16 | d0 >>> 16; c0 = c0 + d0 | 0; b0 ^= c0; b0 = b0 << 12 | b0 >>> 20;
      a0 = a0 + b0 | 0; d0 ^= a0; d0 = d0 << 8 | d0 >>> 24; c0 = c0 + d0 | 0; b0 ^= c0; b0 = b0 << 7 | b0 >>> 25;
      a1 = a1 + b1 | 0; d1 ^= a1; d1 = d1 << 16 | d1 >>> 16; c1 = c1 + d1 | 0; b1 ^= c1; b1 = b1 << 12 | b1 >>> 20;
      a1 = a1 + b1 | 0; d1 ^= a1; d1 = d1 << 8 | d1 >>> 24; c1 = c1 + d1 | 0; b1 ^= c1; b1 = b1 << 7 | b1 >>> 25;
      a2 = a2 + b2 | 0; d2 ^= a2; d2 = d2 << 16 | d2 >>> 16; c2 = c2 + d2 | 0; b2 ^= c2; b2 = b2 << 12 | b2 >>> 20;
      a2 = a2 + b2 | 0; d2 ^= a2; d2 = d2 << 8 | d2 >>> 24; c2 = c2 + d2 | 0; b2 ^= c2; b2 = b2 << 7 | b2 >>> 25;
      a3 = a3 + b3 | 0; d3 ^= a3; d3 = d3 << 16 | d3 >>> 16; c3 = c3 + d3 | 0; b3 ^= c3; b3 = b3 << 12 | b3 >>> 20;
      a3 = a3 + b3 | 0; d3 ^= a3; d3 = d3 << 8 | d3 >>> 24; c3 = c3 + d3 | 0; b3 ^= c3; b3 = b3 << 7 | b3 >>> 25;
      a0 = a0 + b1 | 0; d3 ^= a0; d3 = d3 << 16 | d3 >>> 16; c2 = c2 + d3 | 0; b1 ^= c2; b1 = b1 << 12 | b1 >>> 20;
      a0 = a0 + b1 | 0; d3 ^= a0; d3 = d3 << 8 | d3 >>> 24; c2 = c2 + d3 | 0; b1 ^= c2; b1 = b1 << 7 | b1 >>> 25;
      a1 = a1 + b2 | 0; d0 ^= a1; d0 = d0 << 16 | d0 >>> 16; c3 = c3 + d0 | 0; b2 ^= c3; b2 = b2 << 12 | b2 >>> 20;
      a1 = a1 + b2 | 0; d0 ^= a1; d0 = d0 << 8 | d0 >>> 24; c3 = c3 + d0 | 0; b2 ^= c3; b2 = b2 << 7 | b2 >>> 25;
      a2 = a2 + b3 | 0; d1 ^= a2; d1 = d1 << 16 | d1 >>> 16; c0 = c0 + d1 | 0; b3 ^= c0; b3 = b3 << 12 | b3 >>> 20;
      a2 = a2 + b3 | 0; d1 ^= a2; d1 = d1 << 8 | d1 >>> 24; c0 = c0 + d1 | 0; b3 ^= c0; b3 = b3 << 7 | b3 >>> 25;
      a3 = a3 + b0 | 0; d2 ^= a3; d2 = d2 << 16 | d2 >>> 16; c1 = c1 + d2 | 0; b0 ^= c1; b0 = b0 << 12 | b0 >>> 20;
      a3 = a3 + b0 | 0; d2 ^= a3; d2 = d2 << 8 | d2 >>> 24; c1 = c1 + d2 | 0; b0 ^= c1; b0 = b0 << 7 | b0 >>> 25;
    }
    const f = [a0, a1, a2, a3, b0, b1, b2, b3, c0, c1, c2, c3, d0, d1, d2, d3];
    for (let i = 0; i < 16; i++) { const v = f[i] + s[i] | 0; out[i * 4] = v; out[i * 4 + 1] = v >>> 8; out[i * 4 + 2] = v >>> 16; out[i * 4 + 3] = v >>> 24; }
  }
  function flusso(chiave, nonce, da, dati) {
    const k = new Uint32Array(8), n = new Uint32Array(3), b = new Uint8Array(64), out = new Uint8Array(dati.length);
    for (let i = 0; i < 8; i++) k[i] = u32(chiave, i * 4);
    for (let i = 0; i < 3; i++) n[i] = u32(nonce, i * 4);
    for (let p = 0; p < dati.length; p += 64) {
      blocco(k, n, da++, b);
      const m = Math.min(64, dati.length - p);
      for (let i = 0; i < m; i++) out[p + i] = dati[p + i] ^ b[i];
    }
    return out;
  }
  // Poly1305 con cinque parti da 26 bit; i prodotti (al massimo 2^55 circa) si dividono in due per restare esatti
  function poly(chiave, parti) {
    const r = [u32(chiave, 0) & 0x3ffffff, (u32(chiave, 3) >>> 2) & 0x3ffff03, (u32(chiave, 6) >>> 4) & 0x3ffc0ff,
               (u32(chiave, 9) >>> 6) & 0x3f03fff, (u32(chiave, 12) >>> 8) & 0x00fffff];
    const rb = r.map(x => x & 0x1fff), ra = r.map(x => x >>> 13);           // r = ra * 2^13 + rb
    const h = [0, 0, 0, 0, 0], b = new Uint8Array(17);
    const d = new Float64Array(5);
    for (const t of parti) for (let p = 0; p < t.length; p += 16) {
      b.fill(0);                                                             // i pezzi sono riempiti di zeri fino a 16 (RFC 8439)
      b.set(t.subarray(p, Math.min(p + 16, t.length)));
      h[0] += u32(b, 0) & 0x3ffffff; h[1] += (u32(b, 3) >>> 2) & 0x3ffffff; h[2] += (u32(b, 6) >>> 4) & 0x3ffffff;
      h[3] += (u32(b, 9) >>> 6) & 0x3ffffff; h[4] += (u32(b, 12) >>> 8) | 0x1000000;
      let porta = 0;
      for (let i = 0; i < 5; i++) {
        let lo = 0, hi = 0;
        for (let j = 0; j < 5; j++) {
          const q = i - j, m = q < 0 ? 5 : 1, x = q < 0 ? q + 5 : q;
          lo += h[j] * rb[x] * m; hi += h[j] * ra[x] * m;                     // ognuno sotto 2^45
        }
        // lo + hi * 2^13, con il riporto, senza mai superare 2^53
        const lo2 = lo + porta, hl = hi % 8192, hh = (hi - hl) / 8192;         // hi*2^13 = hh*2^26 + hl*2^13
        const somma = lo2 + hl * 8192, basso = somma % 0x4000000;
        d[i] = basso; porta = (somma - basso) / 0x4000000 + hh;
      }
      let v = d[0] + porta * 5, x = v % 0x4000000; h[0] = x; v = d[1] + (v - x) / 0x4000000;
      x = v % 0x4000000; h[1] = x; h[2] = d[2] + (v - x) / 0x4000000; h[3] = d[3]; h[4] = d[4];
    }
    let H = 0n;
    for (let i = 4; i >= 0; i--) H = (H << 26n) + BigInt(h[i]);
    H %= (1n << 130n) - 5n;
    let S = 0n;
    for (let i = 15; i >= 0; i--) S = S << 8n | BigInt(chiave[16 + i]);
    H = (H + S) & ((1n << 128n) - 1n);
    const out = new Uint8Array(16);
    for (let i = 0; i < 16; i++) { out[i] = Number(H & 255n); H >>= 8n; }
    return out;
  }
  function firma(chiave, nonce, extra, ct) {
    const l = new Uint8Array(16), v = new DataView(l.buffer);
    v.setUint32(0, extra.length, true); v.setUint32(8, ct.length, true);
    return poly(flusso(chiave, nonce, 0, new Uint8Array(32)), [extra, ct, l]);
  }
  return {
    chiudi(chiave, nonce, extra, dati) {
      const ct = flusso(chiave, nonce, 1, dati), out = new Uint8Array(ct.length + 16);
      out.set(ct); out.set(firma(chiave, nonce, extra, ct), ct.length);
      return out;
    },
    apri(chiave, nonce, extra, busta) {
      const ct = busta.subarray(0, busta.length - 16), a = busta.subarray(busta.length - 16), b = firma(chiave, nonce, extra, ct);
      let diff = busta.length < 16 ? 1 : 0;
      for (let i = 0; i < 16; i++) diff |= a[i] ^ b[i];
      if (diff) throw new Error("firma");
      return flusso(chiave, nonce, 1, ct);
    }
  };
})();

const enc = new TextEncoder(), dec = new TextDecoder();
const deb64 = s => Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/")), c => c.charCodeAt(0));
function unisci(...p) { const o = new Uint8Array(p.reduce((n, x) => n + x.length, 0)); let i = 0; for (const x of p) { o.set(x, i); i += x.length; } return o; }
function impacca(testa, corpo) { const t = enc.encode(JSON.stringify(testa)), l = new Uint8Array(4); new DataView(l.buffer).setUint32(0, t.length, true); return unisci(l, t, corpo || new Uint8Array(0)); }
function spacca(b) { const n = new DataView(b.buffer, b.byteOffset).getUint32(0, true); return [JSON.parse(dec.decode(b.subarray(4, 4 + n))), b.subarray(4 + n)]; }

// ---------------------------------------------------------------- collegamento col PC
class Perso extends Error {}                       // il PC non ci conosce più
async function busta(id, chiave, testa, corpo, ms) {
  const nonce = crypto.getRandomValues(new Uint8Array(12)), i = enc.encode(id);
  const pieno = unisci(i, nonce, Cifra.chiudi(chiave, nonce, unisci(enc.encode("tel"), i), impacca(testa, corpo)));
  const stop = new AbortController(), t = setTimeout(() => stop.abort(), ms || 30000);
  try {
    const r = await fetch("/c", { method: "POST", body: pieno, signal: stop.signal, cache: "no-store" });
    if (r.status === 410) throw new Perso();
    if (!r.ok) throw new Error("no");
    const b = new Uint8Array(await r.arrayBuffer());
    return spacca(Cifra.apri(chiave, b.subarray(0, 12), unisci(enc.encode("pc"), nonce), b.subarray(12)));
  } finally { clearTimeout(t); }
}
const io = { id: "", k: null, s: "", n: 0, ospite: false, saluto: null };
function ciao() {
  if (!io.saluto) io.saluto = (async () => {
    try {
      const [r] = await busta(io.id, io.k, { op: "ciao" }, null, 8000);
      io.s = r.s; io.n = 0; io.ospite = r.ospite;
      if (/^#[0-9a-f]{6}$/i.test(r.accento)) document.documentElement.style.setProperty("--acc", r.accento);
      $("pc").textContent = r.pc;
      return r;
    } finally { io.saluto = null; }
  })();
  return io.saluto;
}
async function chiedi(testa, corpo, ms) {
  for (let giro = 0; ; giro++) {
    if (!io.s) await ciao();
    const [r, b] = await busta(io.id, io.k, Object.assign({ s: io.s, n: ++io.n }, testa), corpo, ms);
    if (r.errore !== "sessione") return [r, b];
    io.s = "";
    if (giro) throw new Error("sessione");
  }
}

// ---------------------------------------------------------------- pagina
const $ = id => document.getElementById(id);
let avvisoFine = 0;
function avviso(t) { const a = $("avviso"); a.textContent = t; a.classList.add("su-avviso"); clearTimeout(avvisoFine); avvisoFine = setTimeout(() => a.classList.remove("su-avviso"), 2600); }
function mostra(p) {
  $("incolla").hidden = true;
  for (const x of ["attesa", "ponte", "tele"]) $(x).hidden = x !== p;
  $("teleTesta").hidden = io.ospite;
  if (p === "ponte") casaVedi();
  scrollTo(0, 0);
  if (p !== "attesa") localStorage.setItem("pagina", p);
}
function fermo(titolo, testo, riprova) { mostra("attesa"); $("giro").hidden = true; $("attesaTitolo").textContent = titolo; $("attesaTesto").textContent = testo; $("riprova").hidden = !riprova; }
const peso = n => n < 1e6 ? Math.max(1, Math.round(n / 1e3)) + " kB" : (n / 1e6).toLocaleString("it", { maximumFractionDigits: 1 }) + " MB";
function perso() {
  localStorage.removeItem(io.ospite ? "tele" : "ponte");
  if (io.ospite) fermo("Mocha TV è chiusa", "Riaprila e inquadra di nuovo il codice.");
  else nonAbbinato();
}
const daIcona = () => navigator.standalone === true || matchMedia("(display-mode: standalone)").matches;
function nonAbbinato() {
  if (daIcona()) { fermo("Collega l'icona", "Apri Mocha in Safari, tocca «Aggiungi l'icona», poi «Copia il codice». Torna qui e incollalo."); $("incolla").hidden = false; }
  else fermo("Telefono non collegato", "Sul PC apri Telefono e inquadra il codice con la fotocamera.");
}

// ---- l'icona sulla schermata Home (iPhone e iPad): ha una memoria sua, quindi porta con sé un codice che vale una volta
const iphone = () => /iPhone|iPad|Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1;
const casaServe = () => !io.ospite && !daIcona() && iphone();
function casaVedi() {                             // «Non ora» lo riduce a un pulsante in fondo, non lo fa sparire
  const no = !!localStorage.getItem("casa");
  $("casa").hidden = !casaServe() || no; $("casaApri").hidden = !casaServe() || !no;
}
$("casaApri").onclick = () => { localStorage.removeItem("casa"); $("casaPrima").hidden = false; $("casaPassi").hidden = true; casaVedi(); scrollTo(0, 0); };
// l'indirizzo ha sempre dentro il codice: l'icona funziona comunque la si aggiunga, anche dal menu di Safari senza passare da qui
async function preparaIcona() {
  const [r] = await chiedi({ op: "icona" });
  if (!r.codice) throw new Error("no");
  history.replaceState(null, "", "/#i=" + r.codice);
}
$("casaCopia").onclick = () => {                                       // senza https gli appunti si scrivono solo così
  const t = document.createElement("textarea"); t.value = location.hash.slice(1); t.readOnly = true; t.style.position = "fixed"; t.style.opacity = 0;
  document.body.append(t); t.select(); t.setSelectionRange(0, 999);
  avviso(document.execCommand("copy") ? "Copiato: ora incollalo nell'icona" : "Non riesco a copiare"); t.remove();
};
$("incollaVai").onclick = () => {
  const m = CODICE.exec($("incollaTesto").value.trim());
  if (!m) return avviso("Questo non è il codice di Mocha");
  $("incollaTesto").value = ""; codice = m; parti();
};
$("casaVai").onclick = async () => {
  try {
    await preparaIcona();
    $("casaPrima").hidden = true; $("casaPassi").hidden = false;
  } catch (e) { e instanceof Perso ? perso() : avviso("Il PC non risponde: riprova"); }
};
function casaChiudi() { localStorage.setItem("casa", "1"); casaVedi(); }
$("casaNo").onclick = $("casaFatto").onclick = casaChiudi;

// ---- mandare
function voce(dove, nome, sotto) {
  const v = document.createElement("div"); v.className = "voce";
  const d = document.createElement("div"), b = document.createElement("b"), s = document.createElement("small");
  b.textContent = nome; s.textContent = sotto || ""; d.append(b, s); v.append(d); dove.append(v);
  return { v, d, s };
}
let coda = Promise.resolve();
function mandaFile(f) {
  const x = voce($("invii"), f.name || "File", peso(f.size)), barra = document.createElement("progress");
  barra.max = f.size || 1; barra.value = 0; x.d.append(barra);
  coda = coda.then(async () => {
    const id = Math.random().toString(36).slice(2), P = 1024 * 1024;
    try {
      for (let da = 0; da === 0 || da < f.size; da += P) {
        const b = new Uint8Array(await f.slice(da, da + P).arrayBuffer());
        const [r] = await chiedi({ op: "file", file: id, nome: f.name, tipo: f.type, peso: f.size, da }, b, 60000);
        if (r.errore) throw new Error(r.errore);
        barra.value = r.ha;
      }
      x.s.textContent = "Sul PC"; barra.remove(); setTimeout(() => x.v.remove(), 6000);
    } catch (e) {
      if (e instanceof Perso) return perso();
      barra.remove(); x.s.textContent = e.message.includes(" ") ? e.message : "Non è arrivato";
      const b = document.createElement("button"); b.className = "tasto"; b.textContent = "Riprova"; b.onclick = () => { x.v.remove(); mandaFile(f); }; x.v.append(b);
    }
  });
}
for (const i of ["foto", "file"]) $(i).onchange = e => { for (const f of e.target.files) mandaFile(f); e.target.value = ""; };
$("mandaTesto").onclick = async () => {
  const t = $("testo").value; if (!t.trim()) return $("testo").focus();
  try { await chiedi({ op: "testo", testo: t }); $("testo").value = ""; avviso("Copiato sul PC"); } catch (e) { e instanceof Perso ? perso() : avviso("Non è arrivato: riprova"); }
};

// ---- prendere
function copia(t) {                               // negli appunti anche senza https
  const a = document.createElement("textarea"); a.value = t; a.readOnly = true; a.style.position = "fixed"; a.style.opacity = "0"; document.body.append(a);
  a.select(); a.setSelectionRange(0, t.length); let ok = false; try { ok = document.execCommand("copy"); } catch (e) { } a.remove();
  avviso(ok ? "Copiato" : "Tieni premuto il testo per copiarlo");
}
function scaricabile(dove, f, scelto) {
  const x = voce(dove, f.nome, peso(f.peso)), b = document.createElement("button"); b.className = "tasto"; b.textContent = "Prendi"; x.v.append(b);
  if (scelto) x.v.classList.add("scelto");
  b.onclick = async () => {
    x.v.classList.remove("scelto");
    b.disabled = true; const pezzi = []; let ha = 0;
    try {
      do {
        const [r, d] = await chiedi({ op: "prendi", file: f.id, da: ha }, null, 60000);
        if (r.errore || (!d.length && f.peso)) throw new Error(r.errore || "Il file è cambiato: riprova");
        pezzi.push(d.slice()); ha += d.length; x.s.textContent = Math.round(ha / (f.peso || 1) * 100) + "%";
      } while (ha < f.peso);
      const est = f.nome.split(".").pop().toLowerCase();
      const tipo = { png: "image/png", jpg: "image/jpeg", jpeg: "image/jpeg", webp: "image/webp", gif: "image/gif", pdf: "application/pdf", mp4: "video/mp4", mov: "video/quicktime" }[est] || "application/octet-stream";
      const u = URL.createObjectURL(new Blob(pezzi, { type: tipo }));
      if (tipo.startsWith("image/")) { const i = document.createElement("img"); i.src = u; i.alt = f.nome; i.style.width = "100%"; i.style.borderRadius = "16px"; i.style.marginTop = "12px"; x.v.after(i); }
      const a = document.createElement("a"); a.href = u; a.download = f.nome; document.body.append(a); a.click(); a.remove();
      x.s.textContent = tipo.startsWith("image/") ? "Tieni premuta l'immagine per salvarla in Foto" : "Scaricato"; setTimeout(() => URL.revokeObjectURL(u), 600000);
    } catch (e) { if (e instanceof Perso) return perso(); x.s.textContent = e.message.includes(" ") ? e.message : "Non è arrivato"; }
    b.disabled = false;
  };
}
$("guarda").onclick = () => guarda(false);
async function guarda(solo) {                     // solo: i file scelti sul PC arrivano da soli, quello che hai copiato lo chiedi tu
  const o = $("offerta");
  try {
    const [r] = await chiedi({ op: "guarda", solo });
    o.textContent = ""; $("guarda").textContent = solo ? "Mostra cosa c'è copiato" : "Aggiorna";
    if (r.mandati && r.mandati.length) { const p = document.createElement("p"); p.className = "sottotitolo scelto"; p.textContent = "Scelti per te sul PC"; o.append(p); for (const f of r.mandati) scaricabile(o, f, true); }
    if (r.testo) {
      const d = document.createElement("div"); d.className = "copiato"; d.textContent = r.testo; o.append(d);
      const g = document.createElement("div"); g.className = "riga"; const b = document.createElement("button"); b.className = "tasto pieno"; b.textContent = "Copia"; b.onclick = () => copia(r.testo); g.append(b);
      if (/^https?:\/\/\S+$/.test(r.testo.trim())) { const a = document.createElement("button"); a.className = "tasto"; a.textContent = "Apri"; a.onclick = () => window.open(r.testo.trim(), "_blank", "noopener"); g.append(a); }
      o.append(g);
    }
    for (const f of r.file) scaricabile(o, f);
    if (r.tipo === "vuoto" || r.tipo === "segreto") { const p = document.createElement("p"); p.className = "sottotitolo"; p.textContent = r.tipo === "vuoto" ? "Sul PC non c'è niente di copiato." : "Sul PC è copiata una password: quella non la mando."; o.append(p); }
    if (r.scaffale.length) { const p = document.createElement("p"); p.className = "sottotitolo"; p.textContent = "Nello scaffale dell'isola"; o.append(p); for (const f of r.scaffale) scaricabile(o, f); }
  } catch (e) { e instanceof Perso ? perso() : avviso("Il PC non risponde"); }
}
async function indirizzoMio(guarda) { const [r] = await chiedi({ op: "condividi", guarda }); if (r.segreto) $("segreto").textContent = location.origin + "/p/" + r.segreto; return r; }
$("guida").ontoggle = async () => {                                    // il comando già pronto: l'indirizzo dev'esserci prima del tocco, o Safari non lo copia
  if (!$("guida").open || $("aggiungi").href) return;
  try { const r = await indirizzoMio(true); if (!r.comando) return; $("aggiungi").href = r.comando; $("svelto").hidden = false; $("creaSegreto").hidden = true; } catch (e) { e instanceof Perso ? perso() : avviso("Il PC non risponde"); }
};
$("aggiungi").onclick = () => copia($("segreto").textContent);
$("aMano").onclick = () => { $("svelto").hidden = true; $("passi").hidden = false; };
$("creaSegreto").onclick = async () => {
  try { await indirizzoMio(); $("passi").hidden = false; $("creaSegreto").hidden = true; } catch (e) { e instanceof Perso ? perso() : avviso("Il PC non risponde"); }
};
$("copiaSegreto").onclick = () => copia($("segreto").textContent);

// ---- telecomando
const tv = { n: 0, aperta: false, stato: {}, vivo: false, modo: "", mandati: 0 };
let ultimoModo = "", ultimoCampo = false, ultimaPassword = false, ultimoQuale = -1, errori = 0;
async function ascoltaTv() {
  if (tv.vivo) return; tv.vivo = true;
  while (tv.vivo) {
    if (document.hidden) { tv.vivo = false; break; }
    try {
      const [r] = await chiedi({ op: "tv", visto: tv.n }, null, 35000); errori = 0;
      const prima = tv.aperta; tv.n = r.n; tv.aperta = r.aperta; tv.stato = r.stato || {}; tv.modo = r.modo || "tv";
      if (tv.modo === "pc") tv.stato = { campo: true, quale: tv.stato.quale };                    // il PC non dice se c'è un campo: si scrive dov'è il cursore
      if (io.ospite && !r.aperta) return perso();
      if (r.aperta && !prima && !lavora()) mostra("tele");
      const nuovi = r.mandati || 0; if (nuovi > tv.mandati) { avviso(nuovi === 1 ? "Un file dal PC" : nuovi + " file dal PC"); guarda(true); } tv.mandati = nuovi;
      if (!nuovi) for (const v of $("offerta").querySelectorAll(".scelto")) v.remove();      // «Annulla» sul PC
      $("vaiTeleNome").textContent = r.aperta ? "Telecomando di Mocha TV" : "Telecomando";
      disegnaTv();
    } catch (e) {
      if (e instanceof Perso) return perso();
      if (++errori > 3) { tv.vivo = false; return fermo("Il PC non risponde", "Controlla che il telefono sia nella stessa rete Wi-Fi del PC.", true); }
      await new Promise(f => setTimeout(f, 700 * errori));
    }
  }
}
const lavora = () => $("invii").childElementCount > 0 || $("testo").value !== "" || !$("passi").hidden;
function disegnaTv() {
  const s = tv.stato, pc = tv.modo === "pc";
  if (tv.modo !== ultimoModo) {                     // cambia chi ascolta: niente di quello che c'era vale per l'altro
    ultimoModo = tv.modo; daCapo(); $("parole").value = "";
    $("teleSpento").hidden = tv.modo !== "spento"; $("teleFermo").hidden = tv.modo !== "fermo"; $("teleAcceso").hidden = tv.modo === "spento" || tv.modo === "fermo";
    $("iIndietro").textContent = pc ? "Esc" : "Indietro"; $("iInizio").textContent = pc ? "Mocha TV" : "Inizio";
    puntatore(pc); if (pc) nascondi(false);
  }
  $("dove").textContent = pc ? "Comandi il PC" : s.davanti === false ? "Mocha TV è coperta da un'altra finestra" : s.titolo || "Mocha TV";
  $("scrivi").classList.toggle("chiama", !!s.campo && !pc);
  $("scriviTitolo").textContent = s.campo ? (s.password ? "Scrivi qui la password" : pc ? "Scrivi qui, compare sul PC" : "Scrivi qui, compare sulla TV") : "Scrivi sulla TV"; $("parole").setAttribute("aria-label", $("scriviTitolo").textContent);
  const altro = s.quale !== ultimoQuale || !!s.password !== ultimaPassword || !ultimoCampo; ultimoQuale = s.quale; ultimaPassword = !!s.password;
  if (altro) { daCapo(); if (s.campo) nascondi(ultimaPassword); }       // il campo nuovo può essere una password: subito nascosta
  if (s.campo && !ultimoCampo && !pc) { $("scrivi").scrollIntoView({ behavior: "smooth", block: "center" }); }
  ultimoCampo = !!s.campo;
}
let ordini = Promise.resolve();                    // i tasti partono in fila, uno dietro l'altro
const PERCHE = { bloccato: "Il PC è bloccato: sbloccalo dal PC", permesso: "Sul PC, KDE chiede il permesso", spento: "Accendi il Telecomando in Telefono, sul PC", fermo: "Scollegato: serve un sì sul PC",
  cambiato: "Ora comandi un'altra cosa: riprova", errore: "Il PC non ha potuto farlo" };
function ordina(c) {                                // -> true arrivato, false non fatto, null non si sa
  const per = tv.modo || "tv";
  ordini = ordini.then(() => chiedi(Object.assign({ op: "comando", per }, c), null, 6000)).then(([r]) => { if (!r.ok) avviso(PERCHE[r.perche] || "Mocha TV non è aperta"); return r.ok; })
    .catch(e => { if (e instanceof Perso) perso(); else avviso("Il PC non risponde"); return null; });
  if (per === "pc" && !("testo" in c || "cancella" in c || "volume" in c || "dx" in c || "scorri" in c)) daCapo();       // tasti e clic possono spostare il cursore
  return ordini;
}
let ripete = 0;
for (const b of document.querySelectorAll("[data-t]")) {
  const t = b.dataset.t, dir = ["Up", "Down", "Left", "Right"].includes(t);
  b.addEventListener("pointerdown", e => {
    e.preventDefault(); if (navigator.vibrate) navigator.vibrate(8); ordina({ tasto: t }); clearInterval(ripete); clearTimeout(ripete);
    if (dir) { let fermo = false; const giro = () => { if (!fermo) { ordina({ tasto: t }).then(() => { ripete = setTimeout(giro, 130); }); } }; ripete = setTimeout(giro, 420);
      const via = () => { fermo = true; clearTimeout(ripete); }; b.setPointerCapture(e.pointerId); b.addEventListener("pointerup", via, { once: true }); b.addEventListener("pointercancel", via, { once: true }); }
  });
  b.addEventListener("click", e => { if (e.detail === 0) ordina({ tasto: t }); });     // tastiera o lettore di schermo
  b.addEventListener("contextmenu", e => e.preventDefault());
}
for (const b of document.querySelectorAll("[data-v]")) b.onclick = () => ordina({ volume: b.dataset.v });
function puntatore(p) { $("piano").hidden = !p; $("tastiMouse").hidden = !p || tv.modo !== "pc"; $("croce").hidden = p; $("iModo").textContent = p && tv.modo === "pc" ? "Frecce" : "Puntatore"; $("modo").classList.toggle("qui", p && tv.modo !== "pc"); }
$("modo").onclick = () => puntatore($("piano").hidden);
for (const b of document.querySelectorAll("[data-m]")) b.onclick = () => ordina({ [b.dataset.m]: true });
{ // piano tattile
  const dita = new Map(); let mosso = 0, dx = 0, dy = 0, giu = 0, occupato = false, due = false;
  const manda = async () => { if (occupato || (!dx && !dy)) return; occupato = true; const m = due ? { scorri: dy } : { dx, dy }; dx = dy = 0; await ordina(m); occupato = false; manda(); };
  const p = $("piano");
  p.addEventListener("pointerdown", e => { p.setPointerCapture(e.pointerId); dita.set(e.pointerId, [e.clientX, e.clientY]); if (dita.size === 1) { mosso = 0; giu = Date.now(); due = false; } else { due = true; dx = dy = 0; } });
  p.addEventListener("pointermove", e => { const a = dita.get(e.pointerId); if (!a) return; const q = 1 / dita.size; dx += (e.clientX - a[0]) * q; dy += (e.clientY - a[1]) * q; mosso += Math.abs(e.clientX - a[0]) + Math.abs(e.clientY - a[1]); dita.set(e.pointerId, [e.clientX, e.clientY]); manda(); });
  const via = e => { if (!dita.delete(e.pointerId)) return; if (e.type === "pointerup" && !dita.size && mosso < 10 && Date.now() - giu < 350 && (!due || tv.modo === "pc")) ordina(due ? { destro: true } : { clic: true }); };
  p.addEventListener("pointerup", via); p.addEventListener("pointercancel", via);
}
function nascondi(si) { $("parole").type = si ? "password" : "text"; $("occhio").textContent = si ? "Mostra" : "Nascondi"; }
$("occhio").onclick = () => nascondi($("parole").type === "text");
// Quello che scrivi compare subito sulla TV. A ogni modifica si confronta il testo con quello già mandato e si spedisce
// la differenza: così valgono anche il tasto cancella tenuto premuto, i suggerimenti, la dettatura e «seleziona tutto».
// Una spedizione alla volta. Se una fallisce non si sa che cosa è arrivato: la volta dopo si riscrive tutto il campo.
let mandato = "", campoN = 0, incerto = false, inviando = null;
const lettere = window.Intl && Intl.Segmenter ? (g => t => Array.from(g.segment(t), x => x.segment))(new Intl.Segmenter("it", { granularity: "grapheme" })) : t => Array.from(t);
function differenza(prima, dopo) {
  const a = lettere(prima), b = lettere(dopo); let i = 0;
  while (i < a.length && i < b.length && a[i] === b[i]) i++;
  return { cancella: a.length - i, testo: b.slice(i).join("") };
}
const senzaCampo = () => { if (tv.stato.campo) return false; avviso(PERCHE[tv.modo] ? PERCHE[tv.modo] : "Prima scegli un campo di testo sulla TV"); return true; };
const scritto = () => $("parole").value.normalize("NFC");
function allinea() {
  if (inviando) return inviando;
  if (scritto() === mandato && !incerto) return Promise.resolve(true);
  if (senzaCampo()) return Promise.resolve(false);
  const giro = async () => {
    while (scritto() !== mandato || incerto) {
      const t = scritto(), n = campoN, d = differenza(mandato, t), c = {};
      if (incerto && tv.modo === "pc") { incerto = false; continue; }     // sul PC non si svuota niente alla cieca: si prosegue da qui
      if (incerto) { c.pulisci = true; if (t) c.testo = t; }
      else { if (d.cancella) c.cancella = d.cancella; if (d.testo) c.testo = d.testo; }
      const prima = mandato; mandato = t;
      const ok = await ordina(c);
      if (n !== campoN) { if (!tv.stato.campo) return false; continue; }      // intanto è cambiato campo
      if (ok === false) { mandato = prima; return false; }                     // non fatto: si riprova con la prossima lettera
      incerto = !ok; if (!ok) return false;
    }
    return true;
  };
  return inviando = giro().finally(() => { inviando = null; });
}
function daCapo() {                                 // sulla TV può essere cambiato campo: resta solo quello non ancora mandato
  const p = $("parole"), t = scritto(); campoN++; incerto = false; if (!mandato) return;
  p.value = t.startsWith(mandato) ? t.slice(mandato.length) : ""; mandato = "";
}
function cancellaUno() {
  const p = $("parole"); if (senzaCampo()) return Promise.resolve(false);
  if (!p.value) return ordina({ cancella: 1 });     // testo scritto prima, dalla TV o da un'altra volta
  p.value = lettere(p.value).slice(0, -1).join(""); return allinea();
}
$("parole").oninput = allinea;
let inArrivo = false;                              // a campo vuoto: tenendo premuto non si accumulano richieste in coda
$("parole").onkeydown = async e => {
  if (e.key !== "Backspace" || e.target.value || !tv.stato.campo || inArrivo) return;
  inArrivo = true; await ordina({ cancella: 1 }); inArrivo = false;
};
$("scrivi").onsubmit = async e => {
  e.preventDefault(); if (senzaCampo() || !await allinea()) return;             // non arrivato: il testo resta qui
  const n = campoN; if (await ordina({ invio: true }) && n === campoN) daCapo();
};
$("pulisci").onclick = () => { $("parole").value = ""; if (tv.modo === "pc") { allinea(); return; }        // sul PC toglie solo quello scritto da qui
  if (!tv.stato.campo) { mandato = ""; return; } incerto = true; allinea(); };
{ // cancella: un tocco un carattere, tenuto premuto continua
  const b = $("cancella"); let tiene = 0, giu = false;
  const giro = async () => { if (giu && await cancellaUno() && giu) tiene = setTimeout(giro, 70); };
  const via = () => { giu = false; clearTimeout(tiene); };
  b.addEventListener("pointerdown", e => { e.preventDefault(); b.setPointerCapture(e.pointerId); if (navigator.vibrate) navigator.vibrate(8); giu = true; cancellaUno(); clearTimeout(tiene); tiene = setTimeout(giro, 420); });
  for (const n of ["pointerup", "pointercancel", "lostpointercapture"]) b.addEventListener(n, via);
  b.addEventListener("mousedown", e => e.preventDefault());                              // la tastiera del telefono resta aperta
  b.addEventListener("click", e => { if (e.detail === 0) cancellaUno(); });
  b.addEventListener("contextmenu", e => e.preventDefault());
}
$("vaiTele").onclick = () => mostra("tele");
$("teleVia").onclick = () => mostra("ponte");
$("richiedi").onclick = async () => {
  try { await chiedi({ op: "chiedi" }); avviso("Ora premi «Consenti» sul PC"); } catch (e) { e instanceof Perso ? perso() : avviso("Il PC non risponde"); }
};

// ---- partenza
const CODICE = /^(?:.*#)?([ai])=([0-9a-f]{16})\.([\w-]{43})$/;
const caso = () => [...crypto.getRandomValues(new Uint8Array(8))].map(x => x.toString(16).padStart(2, "0")).join("");
const chi = caso();                               // questa pagina: può richiedere una risposta persa per strada
const dorme = ms => new Promise(r => setTimeout(r, ms));
let giri = 0;
let codice = null;                                // letto dall'indirizzo ma non ancora usato: «Riprova» riparte da qui
async function parti() {
  mostra("attesa"); $("giro").hidden = false; $("attesaTitolo").textContent = "Mi collego…"; $("attesaTesto").textContent = ""; $("riprova").hidden = true; errori = 0;
  const giro = ++giri;
  let m = codice || CODICE.exec(location.hash);
  codice = null;
  if (m && m[1] === "i" && localStorage.getItem("ponte")) m = null;      // già collegata: il codice serve solo se la memoria si perde
  if (location.hash && !location.hash.startsWith("#i=")) history.replaceState(null, "", "/");             // il codice non resta nella barra né nella cronologia
  if (m) {
    try {
      const gia = JSON.parse(localStorage.getItem("ponte") || "null");
      let r;
      for (let i = 0; ; i++) {
        [r] = await busta(m[2], deb64(m[3]), { op: "abbina", chi, gia, chiedi: !i }, null, 10000);
        if (giro !== giri) return;
        if (!r.attesa) break;
        if (i > 40) { codice = m; return fermo("Il PC non ha risposto", "Tocca Riprova, poi premi «Consenti» sul PC.", true); }
        $("attesaTitolo").textContent = "Premi «Consenti» sul PC"; $("attesaTesto").textContent = "L'icona chiede di ricollegarsi. È una sicurezza in più.";
        await dorme(1500);
      }
      io.id = r.id; io.k = deb64(r.k); io.ospite = r.ospite; io.s = "";
      localStorage.setItem(r.ospite ? "tele" : "ponte", JSON.stringify({ id: r.id, k: r.k }));
      if (m[1] === "a") for (const x of ["casa", "pagina"]) localStorage.removeItem(x);
    } catch (e) {
      if (giro !== giri) return;
      if (e instanceof Perso) return m[1] === "i" ? nonAbbinato() : fermo("Codice scaduto", "Fanne uno nuovo sullo schermo del PC.");
      codice = m; return fermo("Non riesco a collegarmi", "Controlla che il telefono sia nella stessa rete Wi-Fi del PC.", true);
    }
  } else {
    const d = JSON.parse(localStorage.getItem("ponte") || localStorage.getItem("tele") || "null");
    if (!d) return nonAbbinato();
    io.id = d.id; io.k = deb64(d.k); io.ospite = !localStorage.getItem("ponte"); io.s = "";
  }
  try { const r = await ciao(); tv.aperta = r.tv; tv.n = 0; tv.vivo = false; mostra(io.ospite || r.tv || localStorage.getItem("pagina") === "tele" ? "tele" : "ponte"); ascoltaTv();
    if (!io.ospite && !daIcona() && iphone()) preparaIcona().catch(() => {}); }
  catch (e) { e instanceof Perso ? perso() : fermo("Il PC non risponde", "Controlla che sia acceso e che il telefono sia nella stessa rete Wi-Fi.", true); }
}
$("riprova").onclick = () => parti();
document.addEventListener("visibilitychange", () => { if (!document.hidden && io.s && $("attesa").hidden) ascoltaTv(); });
window.addEventListener("hashchange", () => { if (location.hash.startsWith("#a=")) { codice = null; tv.vivo = false; parti(); } });
parti();
