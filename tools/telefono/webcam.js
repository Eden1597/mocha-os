"use strict";
// Il telefono come webcam: prende la fotocamera e manda il video al PC con WebRTC. L'accordo passa dalla busta cifrata di sempre.
const caso = () => [...crypto.getRandomValues(new Uint8Array(8))].map(x => x.toString(16).padStart(2, "0")).join("");
const pagina = caso();
const dorme = ms => new Promise(r => setTimeout(r, ms));
let avvisoFine = 0;
function avviso(t) { const a = $("avviso"); a.textContent = t; a.classList.add("su-avviso"); clearTimeout(avvisoFine); avvisoFine = setTimeout(() => a.classList.remove("su-avviso"), 3200); }
function mostra(p) { for (const x of ["attesa", "cam"]) $(x).hidden = x !== p; }
function fermo(titolo, testo, riprova) { mostra("attesa"); $("giro").hidden = true; $("attesaTitolo").textContent = titolo; $("attesaTesto").textContent = testo; $("riprova").hidden = !riprova; }
function perso() { spegni(); localStorage.removeItem("ponte"); fermo("Telefono non collegato", "Sul PC apri Telefono, poi «Telefono come webcam», e inquadra il codice."); }

const st = { n: 0, camera: "posteriore", sfoca: false, puoSfocare: false, driver: true, codec: "H264", errore: "" };
let flusso = null, rtc = null, parte = false, inOnda = false, lucchetto = null, ascolta = false, turno = 0;
const ERRORI = { driver: "Sul PC manca la fotocamera virtuale", pezzi: "Sul PC mancano dei pezzi per il video", accordo: "Il PC non ha accettato il video: riprova",
  video: "Il video si è interrotto: riprova", sfoca: "La sfocatura non funziona: spegnila e riprova",
  ferma: "Al PC non arrivavano più immagini: riavvia la webcam" };

function disegna() {
  $("avvia").hidden = inOnda || parte; $("ferma").hidden = !inOnda && !parte; $("ferma").textContent = inOnda ? "Ferma" : "Annulla"; $("segno").hidden = !inOnda;
  $("titolo").textContent = inOnda ? "Il PC ti vede" : parte ? "Mi collego…" : "Pronta";
  $("sotto").textContent = inOnda ? "Nelle videochiamate scegli «Fotocamera di Mocha»." : "Il video va solo a questo PC, cifrato.";
  $("gira").textContent = st.camera === "anteriore" ? "Usa la posteriore" : "Usa l'anteriore";
  $("sfoca").hidden = !st.puoSfocare; $("sfoca").setAttribute("aria-pressed", st.sfoca);
  $("video").classList.toggle("specchio", st.camera === "anteriore");      // solo qui, come in uno specchio: il PC riceve l'immagine dritta
}
async function prendi() {
  const v = { width: { ideal: 1280 }, height: { ideal: 720 }, frameRate: { ideal: 30, max: 30 } };
  const da = st.camera;
  const s = await navigator.mediaDevices.getUserMedia({ audio: false, video: Object.assign({ facingMode: da === "anteriore" ? "user" : "environment" }, v) });
  s.da = da;
  s.getVideoTracks()[0].onended = () => { if (flusso === s) { spegni(); avviso("La fotocamera si è spenta"); } };
  return s;
}
let cambi = Promise.resolve();
function cambia() {                                 // l'iPhone apre una fotocamera sola per volta: prima si lascia quella di adesso
  cambi = cambi.then(async () => {
    if (!flusso || flusso.da === st.camera) return;
    const mio = turno, vecchio = flusso; flusso = null; for (const t of vecchio.getTracks()) { t.onended = null; t.stop(); }
    try {
      const s = await prendi();
      if (mio !== turno) { for (const t of s.getTracks()) { t.onended = null; t.stop(); } return; }      // intanto è stata fermata: la fotocamera non resta accesa
      flusso = s; $("video").srcObject = s;
      if (rtc) await rtc.getSenders()[0].replaceTrack(flusso.getVideoTracks()[0]);
    } catch (e) { if (mio === turno) { spegni(); avviso("Non riesco a cambiare fotocamera"); } }
  });
  return cambi;
}
async function sveglio() { try { lucchetto = await navigator.wakeLock.request("screen"); } catch (e) { } }

async function avvia() {
  if (parte || inOnda) return;
  const mio = ++turno; parte = true; disegna();
  try {
    let s; try { s = await prendi(); }
    catch (e) { throw new Error(e.name === "NotAllowedError" ? "Il browser non può usare la fotocamera: consentila e riprova" : "La fotocamera non si apre: chiudi le altre app che la usano"); }
    if (mio !== turno) { for (const t of s.getTracks()) { t.onended = null; t.stop(); } return; }
    flusso = s; $("video").srcObject = flusso;
    const c = rtc = new RTCPeerConnection({ iceServers: [] });
    const traccia = flusso.getVideoTracks()[0]; traccia.contentHint = "motion";
    const tx = c.addTransceiver(traccia, { direction: "sendonly", streams: [flusso], sendEncodings: [{ maxBitrate: 6000000, maxFramerate: 30 }] });
    const tutti = RTCRtpSender.getCapabilities("video").codecs, scelti = tutti.filter(x => x.mimeType.toUpperCase() === "VIDEO/" + st.codec && !/packetization-mode=0/.test(x.sdpFmtpLine || ""));
    if (scelti.length && tx.setCodecPreferences) tx.setCodecPreferences(scelti);
    c.onconnectionstatechange = () => { if (rtc === c && c.connectionState === "failed") { spegni(); avviso("Collegamento perso: riprova"); } };
    await c.setLocalDescription(await c.createOffer());
    for (let i = 0; i < 30 && c.iceGatheringState !== "complete"; i++) await dorme(100);
    const [r] = await chiedi({ op: "webcam", fa: "inizia", pagina, sdp: c.localDescription.sdp }, null, 20000);
    if (r.errore) throw new Error(ERRORI[r.errore] || "Il PC non ha risposto: riprova");
    if (rtc !== c) return void chiedi({ op: "webcam", fa: "ferma", pagina }, null, 5000).catch(() => {});
    await c.setRemoteDescription({ type: "answer", sdp: r.sdp });
    for (let i = 0; i < 100 && rtc === c && !inOnda; i++) await dorme(100);      // «in onda» lo dice il PC, quando vede davvero le immagini
    if (rtc === c && !inOnda) throw new Error("Il video non arriva al PC: controlla che siate nella stessa rete Wi-Fi");
    if (rtc !== c) return;
    sveglio(); cambia();                             // se intanto è stata scelta l'altra fotocamera
  } catch (e) {
    if (mio !== turno) return;
    spegni();
    if (e instanceof Perso) return perso();
    avviso(e.message && e.message.includes(" ") ? e.message : "Il PC non risponde");
  } finally { if (mio === turno) parte = false; disegna(); }
}
function spegni() {
  if (!rtc && !flusso && !parte) return;
  turno++; parte = false;
  const c = rtc, f = flusso; rtc = flusso = null; inOnda = false;
  if (c) c.close();
  if (f) for (const t of f.getTracks()) { t.onended = null; t.stop(); }
  $("video").srcObject = null;
  if (lucchetto) { lucchetto.release().catch(() => {}); lucchetto = null; }
  chiedi({ op: "webcam", fa: "ferma", pagina }, null, 5000).catch(() => {});
  disegna();
}
function applica(r) {
  const prima = st.camera; Object.assign(st, r);
  if (r.mia && r.vivo && rtc) inOnda = true;
  else if (inOnda && !r.mia) { spegni(); avviso(ERRORI[r.errore] || "Fermata dal PC"); }
  if (st.camera !== prima) cambia();
  disegna();
}
async function segui() {
  if (ascolta) return; ascolta = true; let male = 0;
  while (!document.hidden) {
    try { applica((await chiedi({ op: "webcam", fa: "ascolta", pagina, visto: st.n }, null, 35000))[0]); male = 0; }
    catch (e) {
      if (e instanceof Perso) { ascolta = false; return perso(); }
      if (++male > 3 && !inOnda) { ascolta = false; return fermo("Il PC non risponde", "Controlla che il telefono sia nella stessa rete Wi-Fi del PC.", true); }
      await dorme(700 * Math.min(male, 5));
    }
  }
  ascolta = false;
}
async function scegli(x) {
  try { applica((await chiedi(Object.assign({ op: "webcam", fa: "scegli", pagina }, x)))[0]); } catch (e) { e instanceof Perso ? perso() : avviso("Il PC non risponde"); }
}
$("avvia").onclick = avvia;
$("ferma").onclick = spegni;
$("gira").onclick = () => scegli({ camera: st.camera === "anteriore" ? "posteriore" : "anteriore" });
$("sfoca").onclick = () => scegli({ sfoca: !st.sfoca });
document.addEventListener("visibilitychange", () => {
  if (document.hidden) return;
  if (inOnda && !(lucchetto && !lucchetto.released)) sveglio();
  if (io.s) segui();
});
addEventListener("pagehide", () => { if (rtc) spegni(); });

async function parti() {
  mostra("attesa"); $("giro").hidden = false; $("attesaTitolo").textContent = "Mi collego…"; $("attesaTesto").textContent = ""; $("riprova").hidden = true;
  if (!window.isSecureContext || !navigator.mediaDevices) return fermo("Qui la fotocamera non funziona", "Apri questa pagina in Safari o Chrome.");
  const m = /^#([ap])=([0-9a-f]{16})\.([\w-]{43})$/.exec(location.hash);
  if (location.hash) history.replaceState(null, "", "/webcam");           // la chiave non resta nella barra né nella cronologia
  try {
    if (m && m[1] === "p") localStorage.setItem("ponte", JSON.stringify({ id: m[2], k: m[3] }));
    else if (m) {
      const [r] = await busta(m[2], deb64(m[3]), { op: "abbina", chi: pagina }, null, 10000);
      localStorage.setItem("ponte", JSON.stringify({ id: r.id, k: r.k }));
    }
  } catch (e) { return e instanceof Perso ? fermo("Codice scaduto", "Inquadra quello nuovo sullo schermo del PC.") : fermo("Non riesco a collegarmi", "Inquadra di nuovo il codice sul PC.", false); }
  const d = JSON.parse(localStorage.getItem("ponte") || "null");
  if (!d) return perso();
  io.id = d.id; io.k = deb64(d.k); io.s = "";
  try {
    await ciao();
    const [r] = await chiedi({ op: "webcam", fa: "stato", pagina });
    applica(r);
    if (!r.driver) return fermo("Manca un pezzo sul PC", "Sul PC apri Telefono, poi «Telefono come webcam»: ti dice cosa fare.", true);
    mostra("cam"); segui();
  } catch (e) { e instanceof Perso ? perso() : fermo("Il PC non risponde", "Controlla che sia acceso e che il telefono sia nella stessa rete Wi-Fi.", true); }
}
$("riprova").onclick = parti;
parti();
