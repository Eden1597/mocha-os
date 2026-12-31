#!/usr/bin/env python3
"""Finestra "iPhone": mostra lo schermo dell'iPhone (AirPlay via UxPlay) e lo comanda
con mouse e tastiera del PC (Bluetooth via hid.py). L'aspetto è quello del video di presentazione:
cornice scura arrotondata, nome del telefono, ×, schermo.

  clic            -> tocco nello stesso punto dell'iPhone; tenendo premuto si trascina
  rotella         -> si scorre
  clic destro     -> pressione lunga
  clic centrale   -> schermata Home
  tastiera        -> scrive sull'iPhone, quando la finestra è attiva
  chiudi          -> spegne ricevitore AirPlay e tocco/tastiera Bluetooth

UxPlay manda i fotogrammi (I420 + caps serializzate con gdppay) su TCP locale; qui li leggo con
GStreamer e li disegno con SDL3. Cornice e scritte sono disegnate con cairo e Pango, solo quando cambiano.
"""
import ctypes as C
import os, select, signal, socket, statistics, struct, subprocess, sys, threading, time

import gi
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import trad  # noqa: E402
gi.require_version("Gst", "1.0")
gi.require_version("GstApp", "1.0")
gi.require_version("GstVideo", "1.0")
gi.require_version("Pango", "1.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gio, GLib, Gst, GstApp, GstVideo, Pango, PangoCairo  # noqa: E402
import cairo  # noqa: E402
import math  # noqa: E402
import pwd  # noqa: E402
NOME = trad("PC di ") + ((pwd.getpwuid(os.getuid()).pw_gecos.split(",")[0].split() or [os.environ.get("USER", "casa")])[0])      # come in hid.py

RUN = os.environ.get("XDG_RUNTIME_DIR", "/tmp")
SOCK = os.path.join(RUN, "mochaglass-hid.sock")
STATE = os.path.join(RUN, "mochaglass-hid.state")
DECODIFICA = os.path.join(RUN, "mochaglass-iphone-video.env")      # letto da mochaglass-uxplay.service; vale fino al prossimo accesso
MANCAVA = os.path.join(RUN, "mochaglass-iphone-senza-codec")
MISURA = os.path.join(RUN, "mochaglass-iphone-misura")      # se esiste: per 80 s alterna sveglia spenta e accesa, per confrontarle
PORT = 47123          # canale video locale da UxPlay (solo 127.0.0.1)
AIUTO = trad("sull'iPhone apri Impostazioni › Accessibilità: accendi Zoom e, in Tocco, spegni AssistiveTouch.")
ABBINA = trad("sull'iPhone apri Impostazioni › Bluetooth e tocca «%s». Se è già in elenco, spegni e riaccendi il Bluetooth.") % NOME
CODEC = trad("Il video dell'iPhone usa un formato coperto da brevetti, che si aggiunge a parte.")
SENZA_BT = trad("Lo schermo si vede, ma da qui non si comanda: il PC non ha un Bluetooth adatto. Basta una chiavetta Bluetooth LE.")
ACCENT_FILE = os.path.expanduser("~/.local/share/mochaglass-accent/current")
PAD, TESTA, RAGGIO = 12, 54, 26        # cornice: bordo, intestazione, angolo (come nel video)
GIRATO = os.environ.get("MOCHA_IPHONE_GIRATO") == "1"    # iPhone in orizzontale col lato alto a destra
SCHERMO0 = (390, 844)                  # schermo prima di sapere le misure vere
TESTO, TENUE, FONDO, ROSSO = (205, 214, 244), (166, 173, 200), (33, 31, 43), (243, 139, 168)

sdl = C.CDLL("libSDL3.so.0")


class Point(C.Structure):
    _fields_ = [("x", C.c_int), ("y", C.c_int)]


class Rect(C.Structure):
    _fields_ = [("x", C.c_int), ("y", C.c_int), ("w", C.c_int), ("h", C.c_int)]


class FRect(C.Structure):
    _fields_ = [("x", C.c_float), ("y", C.c_float), ("w", C.c_float), ("h", C.c_float)]


def fn(lib, name, res, *args):
    f = getattr(lib, name)
    f.restype, f.argtypes = res, list(args)
    return f


P, B, F, I, U32, U8 = C.c_void_p, C.c_bool, C.c_float, C.c_int, C.c_uint32, C.c_uint8
PF = C.POINTER(F)
PI = C.POINTER(I)
SDL_Init = fn(sdl, "SDL_Init", B, U32)
SDL_Quit = fn(sdl, "SDL_Quit", None)
SDL_GetError = fn(sdl, "SDL_GetError", C.c_char_p)
SDL_SetAppMetadata = fn(sdl, "SDL_SetAppMetadata", B, C.c_char_p, C.c_char_p, C.c_char_p)
SDL_CreateWindow = fn(sdl, "SDL_CreateWindow", P, C.c_char_p, I, I, C.c_uint64)
SDL_SetWindowSize = fn(sdl, "SDL_SetWindowSize", B, P, I, I)
SDL_GetWindowSize = fn(sdl, "SDL_GetWindowSize", B, P, PI, PI)
SDL_SetWindowTitle = fn(sdl, "SDL_SetWindowTitle", B, P, C.c_char_p)
SDL_CreateRenderer = fn(sdl, "SDL_CreateRenderer", P, P, C.c_char_p)
SDL_SetRenderVSync = fn(sdl, "SDL_SetRenderVSync", B, P, I)
SDL_GetRenderOutputSize = fn(sdl, "SDL_GetRenderOutputSize", B, P, PI, PI)
SDL_SetRenderDrawColor = fn(sdl, "SDL_SetRenderDrawColor", B, P, U8, U8, U8, U8)
SDL_SetRenderDrawBlendMode = fn(sdl, "SDL_SetRenderDrawBlendMode", B, P, U32)
SDL_RenderClear = fn(sdl, "SDL_RenderClear", B, P)
SDL_RenderPresent = fn(sdl, "SDL_RenderPresent", B, P)
SDL_RenderTexture = fn(sdl, "SDL_RenderTexture", B, P, P, C.POINTER(FRect), C.POINTER(FRect))
SDL_CreateTexture = fn(sdl, "SDL_CreateTexture", P, P, U32, I, I, I)
SDL_SetTextureScaleMode = fn(sdl, "SDL_SetTextureScaleMode", B, P, I)
SDL_UpdateYUVTexture = fn(sdl, "SDL_UpdateYUVTexture", B, P, P, P, I, P, I, P, I)
SDL_DestroyTexture = fn(sdl, "SDL_DestroyTexture", None, P)
SDL_UpdateTexture = fn(sdl, "SDL_UpdateTexture", B, P, P, P, I)
SDL_SetTextureBlendMode = fn(sdl, "SDL_SetTextureBlendMode", B, P, U32)
SDL_SetTextureAlphaMod = fn(sdl, "SDL_SetTextureAlphaMod", B, P, U8)
SDL_SetTextureColorMod = fn(sdl, "SDL_SetTextureColorMod", B, P, U8, U8, U8)
SDL_RenderFillRect = fn(sdl, "SDL_RenderFillRect", B, P, C.POINTER(FRect))
SDL_GetWindowFlags = fn(sdl, "SDL_GetWindowFlags", C.c_uint64, P)
SDL_SetWindowMinimumSize = fn(sdl, "SDL_SetWindowMinimumSize", B, P, I, I)
SDL_GetDisplayForWindow = fn(sdl, "SDL_GetDisplayForWindow", U32, P)
SDL_GetDisplayUsableBounds = fn(sdl, "SDL_GetDisplayUsableBounds", B, U32, C.POINTER(Rect))
HITTEST = C.CFUNCTYPE(C.c_int, P, C.POINTER(Point), P)
SDL_SetWindowHitTest = fn(sdl, "SDL_SetWindowHitTest", B, P, HITTEST, P)
SDL_WaitEventTimeout = fn(sdl, "SDL_WaitEventTimeout", B, P, C.c_int32)
SDL_PushEvent = fn(sdl, "SDL_PushEvent", B, P)
SDL_PollEvent = fn(sdl, "SDL_PollEvent", B, P)

EV_QUIT, EV_FOCUS_LOST, EV_CLOSE = 0x100, 0x20F, 0x210
EV_MOTION, EV_RESIZED, EV_PIXEL, EV_EXPOSED, EV_LEAVE, EV_FOCUS = 0x400, 0x206, 0x207, 0x204, 0x20D, 0x20E
EV_QUADRO = 0x8000          # è arrivata un'immagine: sveglia subito il giro
EV_KEY_DOWN, EV_KEY_UP = 0x300, 0x301
EV_BTN_DOWN, EV_BTN_UP, EV_WHEEL = 0x401, 0x402, 0x403
PIXELFORMAT_IYUV = 0x56555949
PIXELFORMAT_ARGB = 0x16362004
TACCA = 90           # punti dello schermo per ogni scatto della rotella


def hexcol(h, a=255):
    h = h.strip().lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def manca_codec():
    """Vero se su questo PC niente sa aprire il video H.264 dell'iPhone (su un sistema appena installato è normale: è coperto da brevetti)."""
    if any(Gst.ElementFactory.find(n) for n in ("vah264dec", "nvh264dec", "avdec_h264")):
        return False
    if not Gst.ElementFactory.find("openh264dec"):
        return True
    # Fedora mette al posto di openh264 una libreria vuota con lo stesso nome: si prova a creare un decodificatore
    for n in ("libopenh264.so.8", "libopenh264.so.7"):
        try:
            lib, d = C.CDLL(n), C.c_void_p()
            if lib.WelsCreateDecoder(C.byref(d)) == 0 and d.value:
                lib.WelsDestroyDecoder(d)
                return False
        except (OSError, AttributeError):
            pass
    return True


def nome_telefono():
    """Il nome dell'iPhone abbinato («iPhone di …»), preso da BlueZ."""
    try:
        r = Gio.bus_get_sync(Gio.BusType.SYSTEM).call_sync(
            "org.bluez", "/", "org.freedesktop.DBus.ObjectManager", "GetManagedObjects", None, None,
            Gio.DBusCallFlags.NO_AUTO_START, 800, None).unpack()[0]
    except GLib.Error:
        return "iPhone"
    d = [i["org.bluez.Device1"] for i in r.values() if "org.bluez.Device1" in i]
    d = [x for x in d if x.get("Icon") == "phone" and x.get("Paired")]
    d.sort(key=lambda x: not x.get("Connected"))
    return d[0].get("Alias") or "iPhone" if d else "iPhone"


def indirizzo_iphone():
    """L'indirizzo da cui l'iPhone manda il video (collegamento aperto sulla porta 7100), o None."""
    for nome, fam in (("tcp6", socket.AF_INET6), ("tcp", socket.AF_INET)):
        try:
            righe = open("/proc/net/" + nome).read().splitlines()[1:]
        except OSError:
            continue
        for r in righe:
            c = r.split()
            if c[1].endswith(":1BBC") and c[3] == "01":           # 7100, collegato
                h = c[2].split(":")[0]
                b = b"".join(bytes.fromhex(h[i:i + 8])[::-1] for i in range(0, len(h), 8))
                if fam == socket.AF_INET:
                    return fam, (socket.inet_ntop(fam, b), 0)
                if b[:12] == bytes(10) + b"\xff\xff":
                    return socket.AF_INET, (socket.inet_ntop(socket.AF_INET, b[12:]), 0)
                if b[:2] == b"\xfe\x80":                            # indirizzo locale: serve anche la scheda di rete
                    for i in open("/proc/net/route").read().splitlines()[1:]:
                        if i.split()[1] == "00000000":
                            return fam, (socket.inet_ntop(fam, b), 0, 0, socket.if_nametoindex(i.split()[0]))
                return fam, (socket.inet_ntop(fam, b), 0, 0, 0)
    return None


class Sveglia(threading.Thread):
    """Tiene sveglia l'antenna Wi-Fi dell'iPhone finché si duplica lo schermo: un segnale minuscolo ogni 10 ms.
    Senza, fra un pacchetto e l'altro si addormenta: misurati 34 ms di risposta media contro 6 (23/12/2026)."""

    def __init__(self):
        super().__init__(daemon=True)
        self.acceso, self.vivo, self.tempi = False, True, []

    def run(self):
        while self.vivo:
            dove = indirizzo_iphone() if self.acceso else None
            if not dove:
                time.sleep(0.5)
                continue
            fam, a = dove
            try:
                k = socket.socket(fam, socket.SOCK_DGRAM, socket.IPPROTO_ICMP if fam == socket.AF_INET else socket.IPPROTO_ICMPV6)
                k.setblocking(False)
                self.batti(k, a, 8 if fam == socket.AF_INET else 128)
                k.close()
            except OSError as e:
                print("sveglia Wi-Fi non riuscita:", e, file=sys.stderr, flush=True)
                time.sleep(5)

    def batti(self, k, a, tipo):
        n, inviati, fine = 0, {}, time.monotonic() + 30       # ogni 30 s ricontrolla l'indirizzo
        while self.vivo and self.acceso and time.monotonic() < fine:
            n = (n + 1) & 0xFFFF
            inviati[n] = time.monotonic()
            inviati.pop((n - 200) & 0xFFFF, None)
            try:
                k.sendto(struct.pack(">BBHHH8x", tipo, 0, 0, 0, n), a)      # 8 byte in più: vuoto, l'iPhone non risponde
            except BlockingIOError:
                pass
            prossimo = time.monotonic() + 0.01
            try:
                while True:
                    if not select.select([k], [], [], max(0, prossimo - time.monotonic()))[0]:
                        break
                    r = k.recv(64)
                    t = inviati.pop(struct.unpack(">H", r[6:8])[0], None)
                    if t:
                        self.tempi.append((time.monotonic() - t) * 1000)
            except BlockingIOError:
                pass


class Mirror:
    """Legge i fotogrammi che UxPlay pubblica sul socket shm."""

    def __init__(self):
        self.pipe = None
        self.sink = None
        self.retry = 0.0

    def stop(self):
        if self.pipe:
            self.pipe.set_state(Gst.State.NULL)
        self.pipe = self.sink = None

    def arrivato(self, _sink):
        ev = C.create_string_buffer(128)
        struct.pack_into("<I", ev, 0, EV_QUADRO)
        SDL_PushEvent(ev)
        return Gst.FlowReturn.OK

    def poll(self):
        """Ritorna (info, bytes) dell'ultimo fotogramma nuovo, oppure None."""
        now = time.monotonic()
        if not self.pipe:
            if now < self.retry:
                return None
            self.retry = now + 1.0
            # tcpserversink rimanda le caps (streamheader di gdppay) a ogni nuovo client,
            # quindi ci si può collegare anche a flusso già iniziato
            self.pipe = Gst.parse_launch(
                "tcpclientsrc host=127.0.0.1 port=%d ! gdpdepay ! "
                "appsink name=sink emit-signals=true max-buffers=1 drop=true sync=false" % PORT)
            self.sink = self.pipe.get_by_name("sink")
            self.sink.connect("new-sample", self.arrivato)
            self.pipe.set_state(Gst.State.PLAYING)
        msg = self.pipe.get_bus().pop_filtered(Gst.MessageType.ERROR | Gst.MessageType.EOS)
        if msg:
            self.stop()
            return "fine"
        sample = self.sink.try_pull_sample(0)
        if not sample:
            return None
        info = GstVideo.VideoInfo.new_from_caps(sample.get_caps())
        buf = sample.get_buffer()
        ok, m = buf.map(Gst.MapFlags.READ)
        if not ok:
            return None
        data = bytes(m.data)
        buf.unmap(m)
        return info, data


class Window:
    def __init__(self, nome=None):
        try:
            self.accent = hexcol(open(ACCENT_FILE).read())[:3]
        except (OSError, ValueError):
            self.accent = hexcol("#b4befe")[:3]
        self.nome = nome or nome_telefono()
        SDL_SetAppMetadata(b"iPhone", b"1.0", b"mochaglass-iphonepad")
        if not SDL_Init(0x20):
            sys.exit("SDL: %s" % SDL_GetError().decode())
        # ridimensionabile, alta densità, senza cornice di KDE, trasparente fuori dagli angoli
        self.win = SDL_CreateWindow(self.nome.encode(), SCHERMO0[0] + 2 * PAD, SCHERMO0[1] + TESTA + PAD,
                                    0x20 | 0x2000 | 0x10 | 0x40000000)
        SDL_SetWindowMinimumSize(self.win, 240, 320)
        self._hit = HITTEST(self.zona)               # va tenuto vivo
        SDL_SetWindowHitTest(self.win, self._hit, None)
        self.ren = SDL_CreateRenderer(self.win, None)
        SDL_SetRenderVSync(self.ren, 0)      # niente attesa: ogni immagine va subito al compositore, che sincronizza lui
        self.tex, self.tex_size = None, (0, 0)
        self.telaio, self.telaio_misura, self.telaio_com = None, (0, 0), None
        self.video = None          # rettangolo dell'immagine, in punti della finestra
        self.size = (SCHERMO0[0] + 2 * PAD, SCHERMO0[1] + TESTA + PAD)
        self.mirror = Mirror()
        self.streaming, self.inizio = False, 0.0
        self.senza_at = 0.0          # da quando l'iPhone manda video ma non esce nessuna immagine
        self.senza_codec = manca_codec()
        self.sveglia = Sveglia()
        self.sveglia.start()
        self.quadri, self.risposte, self.tocco_at, self.conti_at = [], [], 0.0, 0.0
        self.misura_at = time.monotonic() if os.path.exists(MISURA) else 0.0
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        self.attiva = False
        self.dito, self.punto = None, (0, 0)       # chi sta toccando: "clic", "lungo", "rotella" o nessuno
        self.scorri, self.scorri_a, self.scorri_at = [0.0, 0.0], [0.0, 0.0], 0.0
        self.lungo_at = 0.0
        self.cerchio, self.cerchio_at, self.cerchio_xy = None, 0.0, (0, 0)
        self.sopra_x = self.sopra_giro = False
        self.girato = GIRATO
        self.nato = self.cerca_at = time.monotonic()      # da quando esiste la finestra, da quando il controllo non è collegato
        self.muti, self.rifai = 0, False              # clic senza risposta di fila; il video va richiesto di nuovo
        self.mods, self.keys = 0, []
        self.state = ""
        self.scale = 1.0
        self.sporco, self.sistema_at, self.k = True, 0.0, 1.0

    def zona(self, _win, p, _data):
        """Che cosa fa un clic in quel punto: 1 sposta la finestra, 2-9 la ridimensiona, 0 niente."""
        x, y = p.contents.x, p.contents.y
        w, h = self.size
        b = 7
        su, giu, sx, dx = y < b, y >= h - b, x < b, x >= w - b
        for si, z in ((su and sx, 2), (su and dx, 4), (giu and dx, 6), (giu and sx, 8), (su, 3), (dx, 5), (giu, 7), (sx, 9)):
            if si:
                return z
        return 1 if y < TESTA and not self.su_x(x, y) and not self.su_giro(x, y) else 0

    def su_x(self, x, y):
        return math.hypot(x - (self.size[0] - 28), y - TESTA / 2) <= 18

    def su_giro(self, x, y):
        """Il pulsante che scambia i lati, solo con l'iPhone in orizzontale: da qui non si sa da che parte è girato."""
        return bool(self.video and self.video[2] > self.video[3]) and math.hypot(x - (self.size[0] - 66), y - TESTA / 2) <= 18

    def avviso(self):
        """La scritta sopra lo schermo, o niente."""
        if self.sopra_giro:
            return trad("Se i clic cadono dal lato opposto, premi qui")
        if self.state == "connesso":
            return trad("I clic non arrivano? ") + AIUTO[0].upper() + AIUTO[1:] if self.muti >= 3 else ""
        if self.state == "assente":
            return SENZA_BT if time.monotonic() - self.inizio < 12 else ""        # lo dice all'inizio, poi lascia libero lo schermo
        if self.state != "in attesa":
            return trad("Il controllo non risponde: il Bluetooth del PC è spento o bloccato")
        if time.monotonic() - self.cerca_at > 45:
            return trad("Il controllo non si collega: ") + ABBINA
        return trad("Collego il controllo…")

    # ---- invio verso hid.py
    def send(self, data):
        try:
            self.sock.sendto(data, SOCK)
        except OSError:
            pass

    def tocca(self, giu, x, y):
        """Un dito nel punto (x, y) dello schermo, in punti della finestra. L'iPhone vuole le misure in verticale."""
        if not self.video:
            return
        vw, vh = self.video[2:]
        x, y = min(1.0, max(0.0, x / vw)), min(1.0, max(0.0, y / vh))
        self.punto = (x * vw, y * vh)
        if vw > vh:                    # in orizzontale, col lato alto dell'iPhone a sinistra (o a destra con GIRATO)
            x, y = (y, 1 - x) if self.girato else (1 - y, x)
        self.send(b"T" + struct.pack("<BHH", bool(giu), round(x * 10000), round(y * 10000)))

    def stacca(self):
        if self.dito:
            self.dito, self.lungo_at = None, 0.0
            self.tocca(False, *self.punto)

    def rotella(self, dx, dy, x, y):
        """La rotella diventa un dito che striscia dal punto in cui sei."""
        if self.dito in ("clic", "lungo"):
            return
        if self.dito != "rotella":
            vw, vh = self.video[2:]                 # si parte lontano dal bordo, o l'iPhone la prende per un suo gesto
            x, y = (min(max(x, 0.15 * vw), 0.85 * vw) if dx else x), (min(max(y, 0.15 * vh), 0.85 * vh) if dy else y)
            self.dito, self.scorri, self.scorri_a = "rotella", [x, y], [x, y]
            self.tocca(True, x, y)
        self.scorri_a[0] += dx * TACCA
        self.scorri_a[1] += dy * TACCA
        self.scorri_at = time.monotonic()

    def anima(self, now):
        """Fa avanzare rotella e pressione lunga. Chiamata a ogni giro."""
        if self.dito == "rotella" and now >= getattr(self, "anima_at", 0):
            self.anima_at = now + 0.012
            if not self.video:
                return self.stacca()
            manca = [a - b for a, b in zip(self.scorri_a, self.scorri)]
            if max(map(abs, manca)) > 0.5:
                self.scorri = [p + m * 0.35 for p, m in zip(self.scorri, manca)]
                self.tocca(True, *self.scorri)
                lim = self.video[2:]
                if any((m < -0.5 and p < 0.04 * l) or (m > 0.5 and p > 0.96 * l) for p, m, l in zip(self.scorri, manca, lim)):      # fine corsa: rialza il dito
                    self.stacca()
            elif now - self.scorri_at > 0.09:
                self.stacca()
        elif self.dito == "lungo" and now >= self.lungo_at:
            self.stacca()

    def send_keys(self):
        self.send(b"K" + bytes([self.mods, 0] + (self.keys + [0] * 6)[:6]))

    def release_all(self):
        self.stacca()
        if self.mods or self.keys:
            self.mods, self.keys = 0, []
            self.send_keys()

    def casa(self):
        """Schermata Home: Comando+H della tastiera."""
        self.send(b"K" + bytes([0x08, 0, 0x0B, 0, 0, 0, 0, 0]))
        self.send(b"K" + bytes(8))

    # ---- disegno
    def misura(self):
        ow, oh, ww, wh = I(), I(), I(), I()
        SDL_GetRenderOutputSize(self.ren, C.byref(ow), C.byref(oh))
        SDL_GetWindowSize(self.win, C.byref(ww), C.byref(wh))
        self.size = (ww.value, wh.value)
        self.scale = ow.value / max(1, ww.value)
        return ow.value, oh.value

    def scritta(self, c, testo, x, y, px, col=TESTO, peso=400, largo=None, centro=False, famiglia="Inter", dal_basso=False):
        """Scrive e restituisce l'altezza. Con «largo» va a capo se centrato, altrimenti taglia coi puntini."""
        l = PangoCairo.create_layout(c)
        f = Pango.FontDescription.from_string(famiglia)
        f.set_absolute_size(px * Pango.SCALE)
        f.set_weight(Pango.Weight(peso))
        l.set_font_description(f)
        l.set_text(testo, -1)
        if largo:
            l.set_width(int(largo * Pango.SCALE))
            if centro:
                l.set_wrap(Pango.WrapMode.WORD_CHAR)
                l.set_line_spacing(1.25 / self.scale)      # Pango lo moltiplica per la scala dello schermo
            else:
                l.set_ellipsize(Pango.EllipsizeMode.END)
        if centro:
            l.set_alignment(Pango.Alignment.CENTER)
        w, h = l.get_pixel_size()
        c.set_source_rgba(*(v / 255 for v in col[:3]), 1)
        c.move_to(x, y - h if dal_basso else y)
        PangoCairo.show_layout(c, l)
        return h

    @staticmethod
    def tondo(c, x, y, w, h, r):
        c.new_sub_path()
        for a, (px, py) in enumerate(((x + w - r, y + r), (x + w - r, y + h - r), (x + r, y + h - r), (x + r, y + r))):
            c.arc(px, py, r, (a - 1) * math.pi / 2, a * math.pi / 2)
        c.close_path()

    def etichetta(self, c, testo, fondo):
        """Avviso breve sopra lo schermo, appoggiato a «fondo»."""
        l = PangoCairo.create_layout(c)
        f = Pango.FontDescription.from_string("Inter")
        f.set_absolute_size(13 * Pango.SCALE)
        f.set_weight(Pango.Weight(600))
        l.set_font_description(f)
        l.set_text(testo, -1)
        l.set_alignment(Pango.Alignment.CENTER)
        l.set_width(int((self.video[2] - 56) * Pango.SCALE))
        _, r = l.get_pixel_extents()
        w, h = r.width + 32, r.height + 18
        x, y = (self.size[0] - w) / 2, fondo - h
        self.tondo(c, x, y, w, h, min(18, h / 2))
        c.set_source_rgba(17 / 255, 17 / 255, 27 / 255, 0.9)
        c.fill()
        c.set_source_rgba(*(v / 255 for v in TESTO), 1)
        c.move_to(x + 16 - r.x, y + 9)
        PangoCairo.show_layout(c, l)

    def cornice(self, ow, oh):
        """La cornice con le scritte e, se c'è il video, il buco dove si vede lo schermo."""
        w, h = self.size
        img = cairo.ImageSurface(cairo.FORMAT_ARGB32, ow, oh)
        c = cairo.Context(img)
        c.scale(self.scale, self.scale)
        self.tondo(c, 0.75, 0.75, w - 1.5, h - 1.5, RAGGIO)
        c.set_source_rgba(*(v / 255 for v in FONDO), 1)
        c.fill_preserve()
        c.set_source_rgba(1, 1, 1, 0.25)
        c.set_line_width(1.5)
        c.stroke()
        self.scritta(c, self.nome, 24, 14, 20, (255, 255, 255), 600, w - 24 - (94 if self.video and self.video[2] > self.video[3] else 56), famiglia="Inter Display")
        cx, cy = w - 28, TESTA / 2
        c.arc(cx, cy, 16, 0, 2 * math.pi)
        c.set_source_rgba(*((ROSSO[0] / 255, ROSSO[1] / 255, ROSSO[2] / 255, 0.22) if self.sopra_x else (1, 1, 1, 0.06)))
        c.fill()
        c.set_source_rgba(*(v / 255 for v in (ROSSO if self.sopra_x else TESTO)), 1)
        c.set_line_width(2)
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        for s in (1, -1):
            c.move_to(cx - 5, cy - 5 * s)
            c.line_to(cx + 5, cy + 5 * s)
        c.stroke()
        if self.video and self.video[2] > self.video[3]:
            cx -= 38
            c.arc(cx, cy, 16, 0, 2 * math.pi)
            c.set_source_rgba(1, 1, 1, 0.16 if self.sopra_giro else 0.06)
            c.fill()
            c.set_source_rgba(*(v / 255 for v in TESTO), 1)
            for s in (1, -1):                       # due frecce opposte: scambia i lati
                c.move_to(cx - 6 * s, cy - 3.5 * s)
                c.line_to(cx + 6 * s, cy - 3.5 * s)
                c.line_to(cx + 2.5 * s, cy - 7 * s)
            c.stroke()
        if self.video:
            self.tondo(c, *self.video, 14)
            c.set_operator(cairo.OPERATOR_CLEAR)
            c.fill()
            c.set_operator(cairo.OPERATOR_OVER)
            if self.avviso():
                self.etichetta(c, self.avviso(), self.video[1] + self.video[3] - 20)
        else:
            self.attesa(c, w, h)
        img.flush()
        return img

    def attesa(self, c, w, h):
        """Prima che arrivi lo schermo: che cosa toccare sull'iPhone."""
        self.tondo(c, PAD, TESTA, w - 2 * PAD, h - TESTA - PAD, 14)
        c.set_source_rgba(17 / 255, 17 / 255, 27 / 255, 1)
        c.fill()
        a = [v / 255 for v in self.accent]
        cx, largo = w / 2, w - 2 * PAD - 48
        x = PAD + 24
        frase = (CODEC if self.senza_codec else
                 trad("Il video non partiva e ho cambiato metodo: sull'iPhone rifai «Duplica schermo».") if self.rifai else
                 {"connesso": trad("Controllo collegato. Se i clic non arrivano, ") + AIUTO,
                  "assente": SENZA_BT, "in attesa": trad("Per comandarlo: ") + ABBINA
                  }.get(self.state, trad("Per comandarlo dal PC accendi il Bluetooth del PC.")))
        if h - TESTA - PAD < 480:                     # finestra bassa: i passi e, se ci sta, la frase
            resta = h - TESTA - PAD - 168
            self.passi_attesa(c, x, TESTA + max(12, (resta - 60) / 2 if resta > 80 else resta / 2), largo, a)
            if resta > 80:
                self.scritta(c, frase, x, h - PAD - 10, 13, TENUE, 400, largo, True, dal_basso=True)
            return
        y = TESTA + max(24, (h - TESTA - PAD) * 0.2)
        c.arc(cx, y + 36, 36, 0, 2 * math.pi)
        c.set_source_rgba(*a, 0.16)
        c.fill()
        self.tondo(c, cx - 11, y + 17, 22, 38, 6)
        c.set_source_rgba(*a, 1)
        c.set_line_width(2.5)
        c.stroke()
        c.move_to(cx - 3, y + 49)
        c.line_to(cx + 3, y + 49)
        c.stroke()
        self.passi_attesa(c, x, y + 100, largo, a)
        self.scritta(c, frase, x, h - PAD - 30, 13, TENUE, 400, largo, True, dal_basso=True)

    def passi_attesa(self, c, x, y, largo, a):
        y += self.scritta(c, trad("Manca un pezzo per il video") if self.senza_codec else trad("Mostra qui il tuo iPhone"), x, y, 20, (255, 255, 255), 700, largo, True, "Inter Display") + 20
        passi = ((trad("Apri «Benvenuto in Mocha OS» dal menu"), trad("In Programmi premi «Aggiungi»"), trad("Chiudi e riapri questa finestra")) if self.senza_codec else
                 (trad("Apri il Centro di Controllo"), trad("Tocca «Duplica schermo»"), trad("Scegli «%s»") % NOME))
        for n, riga in enumerate(passi, 1):
            c.arc(x + 14, y + 14, 14, 0, 2 * math.pi)
            c.set_source_rgba(*a, 0.16)
            c.fill()
            self.scritta(c, str(n), x, y + 5, 13, self.accent, 600, 28, True)
            self.scritta(c, riga, x + 42, y + 5, 14, TESTO, 400, largo - 42)
            y += 42

    def draw(self):
        ow, oh = self.misura()
        w, h = self.size
        s = self.scale
        if self.streaming and self.tex:
            tw, th = self.tex_size
            lw, lh = w - 2 * PAD, h - TESTA - PAD
            k = min(lw / tw, lh / th)
            vw, vh = round(tw * k), round(th * k)       # punti interi: niente filo chiaro fra cornice e immagine
            self.video = (PAD + (lw - vw) // 2, TESTA + (lh - vh) // 2, vw, vh)
        else:
            self.video = None
        com = (ow, oh, self.video, self.state, self.sopra_x, self.nome, self.rifai, self.girato, self.avviso() if self.video else "")
        if com != self.telaio_com:
            img = self.cornice(ow, oh)
            if self.telaio_misura != (ow, oh):
                if self.telaio:
                    SDL_DestroyTexture(self.telaio)
                self.telaio, self.telaio_misura = SDL_CreateTexture(self.ren, PIXELFORMAT_ARGB, 1, ow, oh), (ow, oh)
                SDL_SetTextureBlendMode(self.telaio, 0x10)      # colori già moltiplicati per la trasparenza
            dati = bytes(img.get_data())
            SDL_UpdateTexture(self.telaio, None, dati, img.get_stride())
            self.telaio_com = com
        SDL_SetRenderDrawColor(self.ren, 0, 0, 0, 0)
        SDL_RenderClear(self.ren)
        entra = 1.0
        if self.video:
            vx, vy, vw, vh = (v * s for v in self.video)
            r = FRect(vx, vy, vw, vh)
            SDL_SetRenderDrawColor(self.ren, 17, 17, 27, 255)
            SDL_RenderFillRect(self.ren, C.byref(r))
            entra = min(1.0, (time.monotonic() - self.inizio) / 0.25)
            SDL_SetTextureAlphaMod(self.tex, int(255 * entra))
            SDL_RenderTexture(self.ren, self.tex, None, C.byref(r))
        SDL_RenderTexture(self.ren, self.telaio, None, None)
        cerchia = self.tondino(s) if self.video else False
        SDL_RenderPresent(self.ren)
        self.sporco = entra < 1 or cerchia

    def tondino(self, s):
        """Il cerchio che si allarga dove hai toccato, come nel video."""
        k = (time.monotonic() - self.cerchio_at) / 0.4
        if not 0 <= k < 1:
            return False
        if not self.cerchio:
            img = cairo.ImageSurface(cairo.FORMAT_ARGB32, 128, 128)
            c = cairo.Context(img)
            c.arc(64, 64, 61, 0, 2 * math.pi)
            c.set_source_rgba(1, 1, 1, 0.28)
            c.fill_preserve()
            c.set_source_rgba(1, 1, 1, 0.9)
            c.set_line_width(4)
            c.stroke()
            img.flush()
            self.cerchio = SDL_CreateTexture(self.ren, PIXELFORMAT_ARGB, 1, 128, 128)
            SDL_SetTextureBlendMode(self.cerchio, 0x10)
            SDL_UpdateTexture(self.cerchio, None, bytes(img.get_data()), img.get_stride())
        r = (10 + 14 * (1 - (1 - k) ** 3)) * s
        v = int(255 * (1 - k))
        SDL_SetTextureColorMod(self.cerchio, v, v, v)          # colori già moltiplicati: sfumano insieme alla trasparenza
        SDL_SetTextureAlphaMod(self.cerchio, v)
        x, y = self.cerchio_xy
        SDL_RenderTexture(self.ren, self.cerchio, None, C.byref(FRect(x * s - r, y * s - r, 2 * r, 2 * r)))
        return True

    # ---- video
    def adatta(self, w, h, lato):
        """Finestra su misura per uno schermo w×h, col lato lungo di «lato» punti (e dentro il monitor)."""
        k = lato / max(w, h)
        r = Rect()
        if SDL_GetDisplayUsableBounds(SDL_GetDisplayForWindow(self.win), C.byref(r)):
            k = min(k, (r.h * 0.94 - TESTA - PAD) / h, (r.w * 0.94 - 2 * PAD) / w)
        self.k = k
        SDL_SetWindowSize(self.win, round(w * k) + 2 * PAD, round(h * k) + TESTA + PAD)
        self.sistema_at, self.sporco = 0.0, True

    def new_frame(self, info, data):
        w, h = info.width, info.height
        if (w, h) != self.tex_size or not self.tex:
            if self.tex:
                SDL_DestroyTexture(self.tex)
            self.tex = SDL_CreateTexture(self.ren, PIXELFORMAT_IYUV, 1, w, h)
            SDL_SetTextureBlendMode(self.tex, 1)
            SDL_SetTextureScaleMode(self.tex, 1)        # lineare: niente "granelli" quando si scala
            self.misura()
            self.adatta(w, h, max(self.size[0] - 2 * PAD, self.size[1] - TESTA - PAD))
            self.tex_size = (w, h)
            self.stacca()
            print("schermo dell'iPhone: %d×%d" % (w, h), flush=True)
        base = C.cast(C.c_char_p(data), C.c_void_p).value
        st, of = info.stride, info.offset
        SDL_UpdateYUVTexture(self.tex, None, base + of[0], st[0], base + of[1], st[1], base + of[2], st[2])
        self._keep = data          # il buffer deve vivere fino al disegno
        self.sporco = True

    def read_state(self):
        try:
            st = open(STATE).read().strip()
        except OSError:
            st = ""
        if st in ("spento", "") and time.monotonic() - self.nato < 6:      # il servizio sta ancora partendo
            st = "in attesa"
        if st != self.state:
            self.state, self.sporco, self.cerca_at = st, True, time.monotonic()
            if st != "connesso":
                self.release_all()
            return True
        return False

    # ---- eventi
    def sullo_schermo(self, x, y):
        """Il punto dentro lo schermo dell'iPhone, o None."""
        if not self.video:
            return None
        vx, vy, vw, vh = self.video
        return (x - vx, y - vy) if vx <= x <= vx + vw and vy <= y <= vy + vh else None

    def handle(self, ev):
        t = struct.unpack_from("<I", ev, 0)[0]
        if t in (EV_QUIT, EV_CLOSE):
            return False
        if t in (EV_RESIZED, EV_PIXEL, EV_EXPOSED):
            self.sporco = True
            if t == EV_RESIZED:
                self.sistema_at = time.monotonic() + 0.3
        elif t == EV_FOCUS:
            self.attiva = True
        elif t == EV_FOCUS_LOST:
            self.attiva = False
            self.release_all()
        elif t == EV_LEAVE:
            if self.sopra_x or self.sopra_giro:
                self.sopra_x, self.sopra_giro, self.sporco = False, False, True
        elif t == EV_MOTION:
            x, y = struct.unpack_from("<ff", ev, 28)
            if self.su_x(x, y) != self.sopra_x:
                self.sopra_x, self.sporco = not self.sopra_x, True
            if self.su_giro(x, y) != self.sopra_giro:
                self.sopra_giro, self.sporco = not self.sopra_giro, True
            if self.dito == "clic" and self.video:
                self.tocca(True, x - self.video[0], y - self.video[1])
        elif t in (EV_BTN_DOWN, EV_BTN_UP):
            btn, giu = ev[24], t == EV_BTN_DOWN
            x, y = struct.unpack_from("<ff", ev, 28)
            if not giu:
                if btn == 1 and self.dito == "clic":
                    self.tocca(True, x - self.video[0], y - self.video[1]) if self.video else None
                    self.stacca()
                return True
            if btn == 1 and self.su_x(x, y):
                return False
            if btn == 1 and self.su_giro(x, y):
                self.stacca()
                self.girato, self.sporco = not self.girato, True
                return True
            p = self.sullo_schermo(x, y)
            if p and self.state == "connesso":
                if btn == 2:
                    self.casa()
                elif btn in (1, 3):
                    self.stacca()
                    self.dito = "clic" if btn == 1 else "lungo"
                    self.lungo_at = time.monotonic() + 0.7
                    self.tocca(True, *p)
                    if self.quadri and time.monotonic() - self.quadri[-1] > 0.25:
                        self.tocco_at = time.monotonic()      # schermo fermo: la prossima immagine è la risposta
                    self.cerchio_at, self.cerchio_xy, self.sporco = time.monotonic(), (x, y), True
        elif t == EV_WHEEL:
            dx, dy, verso, x, y = struct.unpack_from("<ffIff", ev, 24)
            p = self.sullo_schermo(x, y)
            if p and self.state == "connesso":
                self.rotella(-dx, dy, *p)           # SDL dà già il verso scelto nelle impostazioni del PC
        elif t in (EV_KEY_DOWN, EV_KEY_UP) and self.attiva and self.state == "connesso" and self.video:
            sc = struct.unpack_from("<I", ev, 24)[0]
            down, rep = ev[36], ev[37]
            if rep:
                return True
            if 224 <= sc <= 231:
                bit = 1 << (sc - 224)
                self.mods = (self.mods | bit) if down else (self.mods & ~bit)
            elif 0 < sc < 224:
                if down and sc not in self.keys:
                    self.keys.append(sc)
                elif not down and sc in self.keys:
                    self.keys.remove(sc)
            self.send_keys()
        return True

    def ripiego(self, now):
        """Se la scheda video non digerisce il video dell'iPhone (collegato da 8 s, nessuna immagine) torna alla scelta automatica."""
        if self.streaming or os.path.exists(DECODIFICA) or not indirizzo_iphone():
            self.senza_at = 0.0
        elif not self.senza_at:
            self.senza_at = now
        elif now - self.senza_at > 8:
            self.senza_at = 0.0
            self.rifai = self.sporco = True
            with open(DECODIFICA, "w") as f:
                f.write("DECODIFICA=decodebin\n")
            print("la scheda video non apre il video dell'iPhone: passo alla scelta automatica", file=sys.stderr, flush=True)
            subprocess.Popen(["systemctl", "--user", "restart", "mochaglass-uxplay"])

    def conti(self, now):
        """Ogni 10 s, se c'è stato movimento, una riga di numeri nel registro. Niente contenuti."""
        q, r, t = self.quadri, self.risposte, self.sveglia.tempi
        d = sorted((b - a) * 1000 for a, b in zip(q, q[1:]) if b - a < 0.25)      # le pause a schermo fermo non contano
        if len(d) > 30:
            print("fluidità: %d immagini, %.0f al secondo in movimento, intervallo %.0f ms, 95%% entro %.0f, oltre 50 ms: %d | tocco→immagine %s | rete %s | sveglia %s" % (
                len(q), 1000 / statistics.mean(d), statistics.median(d), d[int(len(d) * .95)], sum(x > 50 for x in d),
                "%.0f ms (%d)" % (statistics.median(r), len(r)) if r else "-", "%.0f ms" % statistics.mean(t) if t else "-",
                trad("sì") if self.sveglia.acceso else "no"), flush=True)
        self.quadri, self.risposte, self.sveglia.tempi, self.conti_at = q[-1:], [], [], now

    def run(self):
        ev = C.create_string_buffer(128)
        self.read_state()
        last_state = 0.0
        while True:
            got = SDL_WaitEventTimeout(ev, 4)
            while got:
                if not self.handle(ev.raw):
                    return
                got = SDL_PollEvent(ev)
            now = time.monotonic()
            self.anima(now)
            frame = self.mirror.poll()
            if frame == "fine":
                self.streaming, self.sporco = False, True
                self.release_all()
            elif frame:
                self.new_frame(*frame)
                self.rifai = False
                if self.tocco_at:
                    self.muti = 0
                    if now - self.tocco_at < 1:
                        self.risposte.append((now - self.tocco_at) * 1000)
                    self.tocco_at = 0.0
                self.quadri.append(now)
                if not self.streaming:
                    self.streaming, self.inizio = True, now
            if now - last_state > 0.5:
                last_state = now
                fase = int((now - self.misura_at) // 10) if self.misura_at else 99
                self.sveglia.acceso = self.streaming and (fase >= 8 or fase % 2 == 1)
                if now - self.conti_at >= 10:
                    self.conti(now)
                self.read_state()
                self.ripiego(now)
                if self.tocco_at and now - self.tocco_at > 1.5:       # clic su schermo fermo e non è cambiato niente
                    self.tocco_at, self.muti = 0.0, self.muti + 1
                if self.video and self.telaio_com and self.avviso() != self.telaio_com[-1]:
                    self.sporco = True
            if self.sistema_at and now > self.sistema_at:
                self.sistema_at = 0.0
                if self.video and not SDL_GetWindowFlags(self.win) & 0x81:      # non a tutto schermo
                    self.misura()
                    if abs(self.video[2] - self.size[0] + 2 * PAD) > 2 or abs(self.video[3] - self.size[1] + TESTA + PAD) > 2:
                        # tirando un lato solo comanda quello che è cambiato di più
                        tw, th = self.tex_size
                        kw, kh = (self.size[0] - 2 * PAD) / tw, (self.size[1] - TESTA - PAD) / th
                        k = kw if abs(kw - self.k) > abs(kh - self.k) else kh
                        self.adatta(tw, th, max(240, k * max(tw, th)))
            if self.sporco:
                self.draw()


def rileggi_codec():
    """GStreamer tiene un elenco dei decodificatori e non si accorge di un codec appena aggiunto: se l'ultima volta mancava, si rifà."""
    elenco = os.environ.get("GST_REGISTRY", "")
    if os.path.exists(MANCAVA) and elenco.startswith(RUN):
        for f in (elenco, MANCAVA):
            if os.path.exists(f):
                os.unlink(f)


def main():
    rileggi_codec()
    Gst.init(None)
    if manca_codec():
        open(MANCAVA, "w").close()
    signal.signal(signal.SIGTERM, lambda *a: sys.exit(0))
    subprocess.run(["systemctl", "--user", "start", "mochaglass-iphonehid", "mochaglass-uxplay"], check=False)
    w = Window()
    try:
        w.run()
    finally:
        w.release_all()
        w.mirror.stop()
        SDL_Quit()
        # niente servizi senza finestra: con una "tastiera" collegata l'iPhone nasconde la sua
        subprocess.run(["systemctl", "--user", "stop", "mochaglass-iphonehid", "mochaglass-uxplay"], check=False)


if __name__ == "__main__":
    main()
