"""«Telefono come webcam»: riceve il video del telefono e lo mostra alle videochiamate come «Fotocamera di Mocha».

È un programma a parte, avviato dal servizio di «Telefono» (tools/ponte.py): se si blocca, foto, file e telecomando restano in piedi.
Parla a righe JSON. Riceve {"sdp"}, {"sfoca"}, {"fine"}; risponde {"sdp"}, {"stato"}, {"errore"}.
Il video arriva con WebRTC (cifrato da telefono a PC); le impronte delle chiavi viaggiano nella busta già cifrata di «Telefono».
"""
import importlib.util
import json
import os
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

NOME = trad("Fotocamera di Mocha")
CARTELLA = os.path.expanduser("~/.local/share/mochaglass-fotocamera")
MODELLO = os.path.join(CARTELLA, "persona.onnx")
L, A = 1280, 720
ML, MA = 256, 144                       # misura del modello che riconosce la persona


def dispositivo():
    """La fotocamera virtuale, cercata per nome: il numero può cambiare."""
    base = "/sys/class/video4linux"
    try:
        for v in sorted(os.listdir(base)):
            with open(os.path.join(base, v, "name")) as fh:
                if fh.read().strip() == NOME:
                    return "/dev/" + v
    except OSError:
        pass
    return ""


def puo_sfocare():
    return os.path.exists(MODELLO) and importlib.util.find_spec("onnxruntime") is not None


def candidati_utili(sdp):
    """Tiene solo gli indirizzi privati in UDP: il video non deve uscire dalla rete di casa."""
    import ipaddress
    fuori = []
    for r in sdp.replace("\r\n", "\n").split("\n"):
        m = re.match(r"a=candidate:\S+ \d+ (\S+) \d+ (\S+) \d+ typ (\S+)", r)
        if m:
            if m.group(1).lower() != "udp" or m.group(3) != "host":
                continue
            if not m.group(2).endswith(".local"):
                try:
                    if not ipaddress.ip_address(m.group(2)).is_private:
                        continue
                except ValueError:
                    continue
        fuori.append(r)
    return "\r\n".join(fuori)


# ------------------------------------------------------------------ lo sfondo sfocato
class Sfoca:
    """Riconosce la persona e sfoca il resto. Tutto sul processore, su immagini I420."""
    def __init__(self):
        os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")              # conti piccoli: dividerli fra i processori costa di più
        os.environ.setdefault("OMP_NUM_THREADS", "1")
        import numpy as np
        import onnxruntime as ort
        o = ort.SessionOptions()
        o.intra_op_num_threads, o.inter_op_num_threads = 2, 1
        o.add_session_config_entry("session.intra_op.allow_spinning", "0")      # altrimenti tiene occupato il processore anche fra un'immagine e l'altra
        self.np, self.s = np, ort.InferenceSession(MODELLO, o, providers=["CPUExecutionProvider"])
        e = self.s.get_inputs()[0]
        self.entra, self.canali_primi = e.name, e.shape[1] == 3
        self.prima = None
        self.guide = {}
        self.squadra = ThreadPoolExecutor(3)

    def guida(self, da, a):
        """Matrice che ridimensiona in modo bilineare un lato, da «da» ad «a» punti."""
        if (da, a) not in self.guide:
            np = self.np
            p = np.clip((np.arange(a) + 0.5) * da / a - 0.5, 0, da - 1)
            i = np.minimum(p.astype(np.intp), da - 2)
            g = np.zeros((a, da), np.float32)
            g[np.arange(a), i], g[np.arange(a), i + 1] = 1 - (p - i), p - i
            self.guide[da, a] = g
        return self.guide[da, a]

    def largo(self, m, n):
        return m @ self.guida(m.shape[1], n).T

    def media(self, m, q, salta=1):
        """Media a quadretti di lato q; «salta» prende una riga ogni tante, che per una sfocatura basta."""
        righe = q // salta
        m = m[salta // 2::salta] if salta > 1 else m
        m = m[:m.shape[0] // righe * righe]
        return m.reshape(-1, righe, m.shape[1] // q, q).mean((1, 3), dtype=self.np.float32)

    def morbido(self, m, r=5):
        np = self.np
        for _ in range(2):
            for asse in (0, 1):
                p = [(0, 0), (0, 0)]
                p[asse] = (r + 1, r)
                c = np.cumsum(np.pad(m, p, "edge"), axis=asse, dtype=np.float32)
                n = 2 * r + 1
                m = (c[n:] - c[:-n]) / n if asse == 0 else (c[:, n:] - c[:, :-n]) / n
        return m

    def persona(self, y, u, v):
        np = self.np
        yy = self.media(y, 5, 5) - 16
        q = (np.arange(MA) * 5 + 2) // 2, (np.arange(ML) * 5 + 2) // 2
        uu, vv = (p[q[0]][:, q[1]].astype(np.float32) - 128 for p in (u, v))
        rgb = np.stack([1.164 * yy + 1.793 * vv, 1.164 * yy - 0.213 * uu - 0.533 * vv, 1.164 * yy + 2.112 * uu], 0 if self.canali_primi else 2)
        a = self.s.run(None, {self.entra: np.clip(rgb / 255, 0, 1).astype(np.float32)[None]})[0].reshape(MA, ML)
        a = np.clip((a - 0.25) / 0.5, 0, 1)
        a = a * a * (3 - 2 * a)
        if self.prima is not None:                                    # niente tremolio sul contorno, ma chi si muove non lascia la scia
            w = np.clip(np.abs(a - self.prima) * 2 + 0.35, 0, 1)
            a = self.prima + (a - self.prima) * w
        self.prima = a
        return a

    def fondi(self, x):
        ((g1, c1), (g2, c2)), sfondo, chi, vero, dove = x
        s = g1 @ sfondo[c1]
        s += (vero - s) * (g2 @ chi[c2])
        dove[:] = s                                                   # sempre fra 0 e 255: è una media di valori che lo sono

    def __call__(self, dati):
        np = self.np
        b = np.frombuffer(dati, np.uint8)
        n = L * A
        y, u, v = b[:n].reshape(A, L), b[n:n + n // 4].reshape(A // 2, L // 2), b[n + n // 4:n + n // 2].reshape(A // 2, L // 2)
        a = self.persona(y, u, v)
        # lo sfondo si sfoca senza la persona, altrimenti le resta un alone intorno
        fuori = 1.001 - self.guida(MA, A // 8) @ self.largo(a, L // 8)
        peso = self.morbido(fuori)
        out = np.empty(n + n // 2, np.uint8)
        fa, lavori = 0, []
        for p, q in ((y, 8), (u, 4), (v, 4)):
            alto, largo = p.shape
            sfondo = self.largo(self.morbido(self.media(p, q, 2) * fuori) / peso, largo)
            chi = self.largo(a, largo)
            gs, ga = self.guida(A // 8, alto), self.guida(MA, alto)
            fetta = 40                                                # a fette, così i conti restano nella memoria veloce del processore
            for r in range(0, alto, fetta):
                k = (alto, r)
                if k not in self.guide:                               # solo le righe piccole che servono a questa fetta
                    self.guide[k] = [(g[r:r + fetta, c[0]:c[-1] + 1], slice(c[0], c[-1] + 1)) for g in (gs, ga) for c in [g[r:r + fetta].any(0).nonzero()[0]]]
                lavori.append((self.guide[k], sfondo, chi, p[r:r + fetta], out[fa + r * largo:fa + (r + fetta) * largo].reshape(-1, largo)))
            fa += p.size
        list(self.squadra.map(self.fondi, lavori))
        return out.tobytes()


# ------------------------------------------------------------------ il video
def codec():
    """Quale formato chiedere al telefono: H.264 se il PC sa leggerlo, altrimenti VP8, che c'è sempre."""
    from gi.repository import Gst
    for n in ("vah264dec", "avdec_h264", "openh264dec"):
        if Gst.ElementFactory.find(n):
            return "H264", n
    return "VP8", "vp8dec"


class Ricevi:
    def __init__(self, di, uscita=""):
        import gi
        gi.require_version("Gst", "1.0")
        gi.require_version("GstWebRTC", "1.0")
        gi.require_version("GstSdp", "1.0")
        from gi.repository import GLib, Gst, GstSdp, GstWebRTC
        Gst.init(None)
        self.GLib, self.Gst, self.Sdp, self.Rtc = GLib, Gst, GstSdp, GstWebRTC
        self.di, self.sfoca, self.motore, self.vivo = di, False, None, False
        self.conta, self.tempo, self.stop, self.ultimo = 0, 0.0, threading.Event(), time.time()
        self.chiuso = False
        self.giro = GLib.MainLoop()
        # Uscita: sempre la stessa misura, comunque sia girato il telefono, perché le videochiamate non accettano cambi a metà.
        # Due strade con lo stesso nome: il driver per chi legge /dev/video, PipeWire per chi chiede la fotocamera al sistema, come Firefox su Fedora.
        # Non si vedono doppie: PipeWire non elenca il driver, perché quando nasce non sta ancora mandando immagini.
        coda = "queue leaky=downstream max-size-buffers=2 max-size-time=0 max-size-bytes=0"
        dove = uscita or ("tee name=t t. ! %s ! v4l2sink device=%s sync=false async=false t. ! %s ! pipewiresink name=pw mode=provide sync=false async=false client-name=Mocha"
                          % (coda, dispositivo(), coda))
        self.fuori = Gst.parse_launch(
            "appsrc name=a is-live=true do-timestamp=true format=time max-buffers=2 leaky-type=downstream "
            "caps=video/x-raw,format=I420,width=%d,height=%d,framerate=30/1,colorimetry=bt709,pixel-aspect-ratio=1/1 "
            "! videoconvert n-threads=2 ! video/x-raw,format=YUY2 ! %s" % (L, A, dove))
        self.src = self.fuori.get_by_name("a")
        pw = self.fuori.get_by_name("pw")
        if pw:
            st = Gst.Structure.new_empty("props")
            for k, v in (("media.class", "Video/Source"), ("media.role", "Camera"), ("node.name", "mocha_fotocamera"), ("node.description", NOME)):
                st.set_value(k, v)
            pw.set_property("stream-properties", st)
        self.pipe = Gst.Pipeline.new("webcam")
        self.rtc = Gst.ElementFactory.make("webrtcbin")
        if not self.rtc or not Gst.ElementFactory.find("nicesrc"):
            raise RuntimeError("pezzi")
        self.rtc.set_property("bundle-policy", GstWebRTC.WebRTCBundlePolicy.MAX_BUNDLE)
        self.rtc.set_property("latency", 40)
        self.pipe.add(self.rtc)
        self.rtc.connect("pad-added", self.arriva)
        self.rtc.connect("notify::ice-gathering-state", self.raccolto)
        self.rtc.connect("notify::connection-state", self.collegato)
        for p in (self.pipe, self.fuori):
            b = p.get_bus()
            b.add_signal_watch()
            b.connect("message::error", self.errore)
        self.detto = False

    def errore(self, _b, m):
        e, _ = m.parse_error()
        print("webcam:", e.message, file=sys.stderr, flush=True)
        self.di({"errore": "video"})
        self.giro.quit()

    # ---- l'accordo col telefono
    def offerta(self, testo):
        r, sdp = self.Sdp.SDPMessage.new_from_text(candidati_utili(testo))
        if r != self.Sdp.SDPResult.OK:
            raise ValueError("sdp")
        self.pipe.set_state(self.Gst.State.PLAYING)
        o = self.Rtc.WebRTCSessionDescription.new(self.Rtc.WebRTCSDPType.OFFER, sdp)
        self.rtc.emit("set-remote-description", o, self.Gst.Promise.new_with_change_func(self.accettata, None))

    def accettata(self, _p, *_a):
        self.rtc.emit("create-answer", None, self.Gst.Promise.new_with_change_func(self.risposta, None))

    def risposta(self, p, *_a):
        r = p.get_reply()
        x = r.get_value("answer") if r and r.has_field("answer") else None
        if x is None:
            self.di({"errore": "accordo"})
            return self.giro.quit()
        self.rtc.emit("set-local-description", x, self.Gst.Promise.new())
        self.GLib.timeout_add(2500, lambda: self.rispondi() and False)       # se la raccolta degli indirizzi non finisce, si parte con quelli trovati

    def raccolto(self, *_a):
        if self.rtc.get_property("ice-gathering-state") == self.Rtc.WebRTCICEGatheringState.COMPLETE:
            self.GLib.idle_add(lambda: self.rispondi() and False)

    def rispondi(self):
        d = self.rtc.get_property("local-description")
        if d and not self.detto:
            self.detto = True
            self.di({"sdp": candidati_utili(d.sdp.as_text())})

    def collegato(self, *_a):
        s = self.rtc.get_property("connection-state").value_nick
        self.di({"stato": s})
        if s in ("failed", "closed"):
            self.GLib.idle_add(self.giro.quit)

    # ---- le immagini
    def arriva(self, _r, pad):
        if pad.direction != self.Gst.PadDirection.SRC:
            return
        nome = pad.get_current_caps().get_structure(0).get_string("encoding-name")
        _, dec = codec()
        if nome == "H264":
            # «flexible»: senza, la scheda video trattiene le immagini in attesa di un riordino che qui non c'è mai
            catena = "rtph264depay request-keyframe=true ! h264parse ! " + (dec + " compliance=flexible ! vapostproc" if dec == "vah264dec" else dec)
        elif nome == "VP8":
            catena = "rtpvp8depay request-keyframe=true ! vp8dec"
        else:
            return
        b = self.Gst.parse_bin_from_description(
            "queue ! %s ! videoconvertscale n-threads=2 add-borders=true ! video/x-raw,format=I420,width=%d,height=%d,colorimetry=bt709,pixel-aspect-ratio=1/1 "
            "! appsink name=s emit-signals=true max-buffers=1 drop=true sync=false" % (catena, L, A), True)
        b.get_by_name("s").connect("new-sample", self.immagine)
        self.pipe.add(b)
        b.sync_state_with_parent()
        pad.link(b.get_static_pad("sink"))

    def immagine(self, s):
        if self.chiuso:
            return self.Gst.FlowReturn.EOS
        t = time.perf_counter()
        buf = s.emit("pull-sample").get_buffer()
        dati = None
        if self.sfoca:
            try:
                if self.motore is None:
                    self.motore = Sfoca()
                dati = self.motore(buf.extract_dup(0, buf.get_size()))
            except Exception as e:                                    # meglio fermarsi che mostrare la stanza nitida
                print("webcam: sfocatura:", type(e).__name__, e, file=sys.stderr, flush=True)
                self.chiuso = True
                self.di({"errore": "sfoca"})
                self.GLib.idle_add(self.giro.quit)
                return self.Gst.FlowReturn.EOS
        b = self.Gst.Buffer.new_wrapped(dati) if dati else buf.copy_region(self.Gst.BufferCopyFlags.MEMORY, 0, buf.get_size())
        if not self.vivo:
            self.vivo = True
            self.fuori.set_state(self.Gst.State.PLAYING)
            self.di({"stato": "immagini"})
        self.src.emit("push-buffer", b)
        self.conta += 1
        self.tempo += time.perf_counter() - t
        self.ultimo = time.time()
        return self.Gst.FlowReturn.OK

    def conti(self):
        """Ogni 10 secondi, quanto va veloce: nel registro del servizio."""
        if self.conta:
            print("webcam: %.1f immagini/s, %.1f ms l'una%s" % (self.conta / 10, 1000 * self.tempo / self.conta, ", sfocata" if self.sfoca else ""), file=sys.stderr, flush=True)
        self.conta, self.tempo = 0, 0.0
        if time.time() - self.ultimo > 20:                            # telefono bloccato o lontano: meglio spegnersi che lasciare un'immagine ferma
            self.di({"stato": "ferma"})
            self.giro.quit()
        return True

    def vai(self):
        self.GLib.timeout_add(10000, self.conti)
        self.giro.run()
        for p in (self.pipe, self.fuori):
            p.set_state(self.Gst.State.NULL)


def main(cmd="", args=()):
    if args and args[0] == "codec":
        import gi
        gi.require_version("Gst", "1.0")
        from gi.repository import Gst
        Gst.init(None)
        print(codec()[0])
        return 0
    import ctypes
    ctypes.CDLL(None).prctl(15, b"mocha-webcam", 0, 0, 0)             # il nome nei processi: la pillola della privacy sa che non è un'app che ti guarda
    voce = threading.Lock()

    def di(m):
        with voce:
            print(json.dumps(m), flush=True)
    if not dispositivo():
        di({"errore": "driver"})
        return 1
    try:
        r = Ricevi(di)
    except (RuntimeError, ValueError, ImportError) as e:
        print("webcam:", e, file=sys.stderr, flush=True)
        di({"errore": "pezzi"})
        return 1

    def leggi():
        for riga in sys.stdin:
            m = json.loads(riga)
            if "sfoca" in m:
                r.sfoca = m["sfoca"] is True
            if m.get("sdp"):
                try:
                    r.offerta(str(m["sdp"]))
                except ValueError:
                    di({"errore": "accordo"})
                    break
            if m.get("fine"):
                break
        r.GLib.idle_add(r.giro.quit)                                  # anche se il servizio si è fermato: niente video senza chi lo controlla
    threading.Thread(target=leggi, daemon=True).start()
    r.vai()
    sys.stdout.flush()
    os._exit(0)
