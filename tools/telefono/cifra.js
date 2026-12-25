"use strict";
// Comune alla pagina di Mocha e a quella della webcam: cifratura e collegamento col PC.
const $ = id => document.getElementById(id);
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
