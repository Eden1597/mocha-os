#!/usr/bin/env python3
"""Finestra "iPhone": mostra lo schermo dell'iPhone (AirPlay via UxPlay) e lo comanda
con mouse e tastiera del PC (Bluetooth via hid.py). L'aspetto è quello del video di presentazione:
cornice scura arrotondata, nome del telefono, ×, schermo.

  puntatore sullo schermo   -> mouse e tastiera vanno all'iPhone (se la finestra è attiva; un clic la attiva)
  spingi oltre il bordo     -> torni al PC (anche con Ctrl destro)
  chiudi la finestra        -> spegne ricevitore AirPlay e mouse/tastiera Bluetooth

UxPlay manda i fotogrammi (I420 + caps serializzate con gdppay) su TCP locale; qui li leggo con
GStreamer e li disegno con SDL3, che sa anche bloccare il puntatore su Wayland senza permessi
speciali. Cornice e scritte sono disegnate con cairo e Pango, solo quando cambiano.
"""
import ctypes as C
import os, signal, socket, struct, subprocess, sys, time

import gi
gi.require_version("Gst", "1.0")
gi.require_version("GstApp", "1.0")
gi.require_version("GstVideo", "1.0")
gi.require_version("Pango", "1.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gio, GLib, Gst, GstApp, GstVideo, Pango, PangoCairo  # noqa: E402
import cairo  # noqa: E402
import math  # noqa: E402
import pwd  # noqa: E402
NOME = "PC di " + ((pwd.getpwuid(os.getuid()).pw_gecos.split(",")[0].split() or [os.environ.get("USER", "casa")])[0])      # come in hid.py

RUN = os.environ.get("XDG_RUNTIME_DIR", "/tmp")
SOCK = os.path.join(RUN, "mochaglass-hid.sock")
STATE = os.path.join(RUN, "mochaglass-hid.state")
PORT = 47123          # canale video locale da UxPlay (solo 127.0.0.1)
ACCENT_FILE = os.path.expanduser("~/.local/share/mochaglass-accent/current")
SPEED = float(os.environ.get("MOCHA_IPHONE_VELOCITA", "1"))   # moltiplicatore del movimento del mouse
RELEASE_KEY = 228    # Ctrl destro (scancode USB HID)
PAD, TESTA, RAGGIO = 12, 54, 26        # cornice: bordo, intestazione, angolo (come nel video)
SPINTA = 90          # quanto si spinge oltre il bordo per tornare al PC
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
SDL_RenderFillRect = fn(sdl, "SDL_RenderFillRect", B, P, C.POINTER(FRect))
SDL_GetWindowFlags = fn(sdl, "SDL_GetWindowFlags", C.c_uint64, P)
SDL_SetWindowMinimumSize = fn(sdl, "SDL_SetWindowMinimumSize", B, P, I, I)
SDL_WarpMouseInWindow = fn(sdl, "SDL_WarpMouseInWindow", None, P, F, F)
SDL_GetDisplayForWindow = fn(sdl, "SDL_GetDisplayForWindow", U32, P)
SDL_GetDisplayUsableBounds = fn(sdl, "SDL_GetDisplayUsableBounds", B, U32, C.POINTER(Rect))
HITTEST = C.CFUNCTYPE(C.c_int, P, C.POINTER(Point), P)
SDL_SetWindowHitTest = fn(sdl, "SDL_SetWindowHitTest", B, P, HITTEST, P)
SDL_WaitEventTimeout = fn(sdl, "SDL_WaitEventTimeout", B, P, C.c_int32)
SDL_PollEvent = fn(sdl, "SDL_PollEvent", B, P)
SDL_SetWindowRelativeMouseMode = fn(sdl, "SDL_SetWindowRelativeMouseMode", B, P, B)
SDL_SetWindowKeyboardGrab = fn(sdl, "SDL_SetWindowKeyboardGrab", B, P, B)
SDL_GetRelativeMouseState = fn(sdl, "SDL_GetRelativeMouseState", U32, PF, PF)

EV_QUIT, EV_FOCUS_LOST, EV_CLOSE = 0x100, 0x20F, 0x210
EV_MOTION, EV_RESIZED, EV_PIXEL, EV_EXPOSED, EV_LEAVE, EV_FOCUS = 0x400, 0x206, 0x207, 0x204, 0x20D, 0x20E
EV_KEY_DOWN, EV_KEY_UP = 0x300, 0x301
EV_BTN_DOWN, EV_BTN_UP, EV_WHEEL = 0x401, 0x402, 0x403
PIXELFORMAT_IYUV = 0x56555949
PIXELFORMAT_ARGB = 0x16362004
HID_BTN = {1: 0x01, 2: 0x04, 3: 0x02, 4: 0x08, 5: 0x10}   # SDL -> bit HID (sx, dx, centrale)


def hexcol(h, a=255):
    h = h.strip().lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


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
                "appsink name=sink max-buffers=1 drop=true sync=false" % PORT)
            self.sink = self.pipe.get_by_name("sink")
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
        SDL_SetRenderVSync(self.ren, 1)
        self.tex, self.tex_size = None, (0, 0)
        self.telaio, self.telaio_misura, self.telaio_com = None, (0, 0), None
        self.video = None          # rettangolo dell'immagine, in punti della finestra
        self.size = (SCHERMO0[0] + 2 * PAD, SCHERMO0[1] + TESTA + PAD)
        self.mirror = Mirror()
        self.streaming, self.inizio = False, 0.0
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        self.captured, self.attiva = False, False
        self.capture_at = 0.0
        self.pronto = True         # il puntatore è stato fuori dallo schermo: rientrando si riaggancia
        self.stima = None          # dove dovrebbe essere il puntatore dell'iPhone, in punti dello schermo
        self.spinta, self.passi, self.passo_at = 0.0, [], 0.0
        self.sopra_x = False
        self.toast, self.toast_until = "", 0.0
        self.buttons, self.mods, self.keys = 0, 0, []
        self.fx = self.fy = self.wheel = self.pan = 0.0
        self.state = ""
        self.scale = 1.0
        self.sporco, self.sistema_at = True, 0.0

    def zona(self, _win, p, _data):
        """Che cosa fa un clic in quel punto: 1 sposta la finestra, 2-9 la ridimensiona, 0 niente."""
        x, y = p.contents.x, p.contents.y
        w, h = self.size
        b = 7
        su, giu, sx, dx = y < b, y >= h - b, x < b, x >= w - b
        for si, z in ((su and sx, 2), (su and dx, 4), (giu and dx, 6), (giu and sx, 8), (su, 3), (dx, 5), (giu, 7), (sx, 9)):
            if si:
                return z
        return 1 if y < TESTA and not self.su_x(x, y) else 0

    def su_x(self, x, y):
        return math.hypot(x - (self.size[0] - 28), y - TESTA / 2) <= 18

    # ---- invio verso hid.py
    def send(self, data):
        try:
            self.sock.sendto(data, SOCK)
        except OSError:
            pass

    def send_mouse(self, force=False):
        dx, dy = int(self.fx), int(self.fy)
        wh, pn = int(self.wheel), int(self.pan)
        if not (dx or dy or wh or pn or force):
            return
        self.fx -= dx; self.fy -= dy; self.wheel -= wh; self.pan -= pn
        self.send(b"M" + struct.pack("<Bhhbb", self.buttons,
                                     max(-32000, min(32000, dx)), max(-32000, min(32000, dy)),
                                     max(-127, min(127, wh)), max(-127, min(127, pn))))

    def send_keys(self):
        self.send(b"K" + bytes([self.mods, 0] + (self.keys + [0] * 6)[:6]))

    def release_all(self):
        self.buttons, self.mods, self.keys = 0, 0, []
        self.fx = self.fy = self.wheel = self.pan = 0.0
        self.passi = []
        self.send_mouse(force=True)
        self.send_keys()

    def capture(self, on, dove=None):
        """Il mouse passa all'iPhone (dove = punto dello schermo da cui entra) o torna al PC (dove = bordo da cui esce)."""
        if on == self.captured:
            return
        self.captured, self.sporco = on, True
        SDL_SetWindowRelativeMouseMode(self.win, on)
        SDL_SetWindowKeyboardGrab(self.win, on)
        SDL_GetRelativeMouseState(None, None)      # azzera il movimento accumulato
        self.spinta = 0.0
        if on:
            self.capture_at = time.monotonic()
            if self.stima is None:                 # la prima volta si va nell'angolo: così so da dove parto
                self.passi = [(-60, -60)] * 40
                self.stima = [0.0, 0.0]
            if dove:
                self.vai_a(*dove)
            if not self.toast:
                self.say("Spingi oltre il bordo per tornare al PC", 4)
        else:
            self.pronto = False
            self.release_all()
            if dove:
                SDL_WarpMouseInWindow(self.win, *dove)

    def vai_a(self, x, y):
        """Porta il puntatore dell'iPhone in quel punto, a passi piccoli: iOS accelera quelli grandi."""
        dx, dy = x - self.stima[0], y - self.stima[1]
        n = max(1, math.ceil(max(abs(dx), abs(dy)) / 24))
        self.passi += [(dx / n, dy / n)] * n
        self.stima = [x, y]

    def muovi(self, dx, dy):
        """Movimento del mouse mentre comanda l'iPhone. Spingendo oltre il bordo si torna al PC."""
        if not self.video or self.stima is None:
            return
        self.fx += dx * SPEED
        self.fy += dy * SPEED
        fuori = 0.0
        lim = self.video[2:]
        nuovo = [self.stima[0] + dx, self.stima[1] + dy]
        for i in (0, 1):
            fuori = max(fuori, -nuovo[i], nuovo[i] - lim[i])
            self.stima[i] = min(lim[i], max(0.0, nuovo[i]))
        self.spinta = self.spinta + fuori if fuori > 0 else 0.0
        if self.spinta > SPINTA and not self.buttons:
            vx, vy, vw, vh = self.video
            x, y = self.stima
            x = vx - 6 if x <= 0 else vx + vw + 6 if x >= vw else vx + x
            y = vy - 6 if y <= 0 else vy + vh + 6 if y >= vh else vy + y
            self.capture(False, (x, y))

    def say(self, text, secs):
        self.toast, self.toast_until, self.sporco = text, time.monotonic() + secs, True

    # ---- disegno
    def misura(self):
        ow, oh, ww, wh = I(), I(), I(), I()
        SDL_GetRenderOutputSize(self.ren, C.byref(ow), C.byref(oh))
        SDL_GetWindowSize(self.win, C.byref(ww), C.byref(wh))
        self.size = (ww.value, wh.value)
        self.scale = ow.value / max(1, ww.value)
        return ow.value, oh.value

    def scritta(self, c, testo, x, y, px, col=TESTO, peso=400, largo=None, centro=False, famiglia="Inter"):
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
                l.set_line_spacing(1.25)
            else:
                l.set_ellipsize(Pango.EllipsizeMode.END)
        if centro:
            l.set_alignment(Pango.Alignment.CENTER)
        w, h = l.get_pixel_size()
        c.set_source_rgba(*(v / 255 for v in col[:3]), 1)
        c.move_to(x, y)
        PangoCairo.show_layout(c, l)
        return h

    @staticmethod
    def tondo(c, x, y, w, h, r):
        c.new_sub_path()
        for a, (px, py) in enumerate(((x + w - r, y + r), (x + w - r, y + h - r), (x + r, y + h - r), (x + r, y + r))):
            c.arc(px, py, r, (a - 1) * math.pi / 2, a * math.pi / 2)
        c.close_path()

    def etichetta(self, c, testo, y, forte=False):
        """Avviso breve sopra lo schermo."""
        l = PangoCairo.create_layout(c)
        f = Pango.FontDescription.from_string("Inter")
        f.set_absolute_size(13 * Pango.SCALE)
        f.set_weight(Pango.Weight(600))
        l.set_font_description(f)
        l.set_text(testo, -1)
        l.set_alignment(Pango.Alignment.CENTER)
        l.set_width(int((self.size[0] - 2 * PAD - 56) * Pango.SCALE))
        _, r = l.get_pixel_extents()
        w, h = r.width + 32, r.height + 18
        x = (self.size[0] - w) / 2
        self.tondo(c, x, y, w, h, min(18, h / 2))
        c.set_source_rgba(*(v / 255 for v in (self.accent if forte else (17, 17, 27))), 1 if forte else 0.86)
        c.fill()
        c.set_source_rgba(*(v / 255 for v in ((17, 17, 27) if forte else TESTO)), 1)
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
        if self.captured:
            c.set_source_rgba(*(v / 255 for v in self.accent), 0.9)
        else:
            c.set_source_rgba(1, 1, 1, 0.25)
        c.set_line_width(1.5)
        c.stroke()
        self.scritta(c, self.nome, 24, 14, 20, (255, 255, 255), 600, w - 24 - 56, famiglia="Inter Display")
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
        if self.video:
            self.tondo(c, *self.video, 14)
            c.set_operator(cairo.OPERATOR_CLEAR)
            c.fill()
            c.set_operator(cairo.OPERATOR_OVER)
            vy, vh = self.video[1], self.video[3]
            if self.state != "connesso":
                self.etichetta(c, "Mouse e tastiera non ancora collegati.\nSull'iPhone spegni e riaccendi il Bluetooth.", vy + vh - 74)
            if self.toast:
                self.etichetta(c, self.toast, vy + 20, True)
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
        y += 100
        x = PAD + 24
        y += self.scritta(c, "Mostra qui il tuo iPhone", x, y, 20, (255, 255, 255), 600, largo, True, "Inter Display") + 20
        for n, riga in enumerate(("Apri il Centro di Controllo", "Tocca «Duplica schermo»", "Scegli «%s»" % NOME), 1):
            c.arc(x + 14, y + 14, 14, 0, 2 * math.pi)
            c.set_source_rgba(*a, 0.16)
            c.fill()
            self.scritta(c, str(n), x, y + 5, 13, self.accent, 600, 28, True)
            self.scritta(c, riga, x + 42, y + 4, 15, TESTO, 400, largo - 42)
            y += 42
        frase = {"connesso": "Mouse e tastiera collegati. Se non vedi il puntatore, sull'iPhone accendi AssistiveTouch: Impostazioni, Accessibilità, Tocco.",
                 "in attesa": "Mouse e tastiera aspettano l'iPhone. Se non si collegano, spegni e riaccendi il suo Bluetooth."
                 }.get(self.state, "Per usare mouse e tastiera accendi il Bluetooth del PC.")
        self.scritta(c, frase, x, h - PAD - 96, 13, TENUE, 400, largo, True)

    def draw(self):
        ow, oh = self.misura()
        w, h = self.size
        s = self.scale
        if self.streaming and self.tex:
            tw, th = self.tex_size
            lw, lh = w - 2 * PAD, h - TESTA - PAD
            k = min(lw / tw, lh / th)
            self.video = (PAD + (lw - tw * k) / 2, TESTA + (lh - th * k) / 2, tw * k, th * k)
        else:
            self.video = None
        com = (ow, oh, self.video, self.state, self.captured, self.sopra_x, self.toast, self.nome)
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
        SDL_RenderPresent(self.ren)
        self.sporco = entra < 1

    # ---- video
    def adatta(self, w, h, lato):
        """Finestra su misura per uno schermo w×h, col lato lungo di «lato» punti (e dentro il monitor)."""
        k = lato / max(w, h)
        r = Rect()
        if SDL_GetDisplayUsableBounds(SDL_GetDisplayForWindow(self.win), C.byref(r)):
            k = min(k, (r.h * 0.94 - TESTA - PAD) / h, (r.w * 0.94 - 2 * PAD) / w)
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
            self.tex_size, self.stima = (w, h), None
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
        if st != self.state:
            self.state, self.sporco = st, True
            if st != "connesso":
                self.capture(False)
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
            self.capture(False)
        elif t == EV_LEAVE:
            self.pronto = True
            if self.sopra_x:
                self.sopra_x, self.sporco = False, True
        elif t == EV_MOTION and not self.captured:
            x, y = struct.unpack_from("<ff", ev, 28)
            if self.su_x(x, y) != self.sopra_x:
                self.sopra_x, self.sporco = not self.sopra_x, True
            p = self.sullo_schermo(x, y)
            if not p:
                self.pronto = True
            elif self.pronto and self.attiva and self.state == "connesso":
                self.capture(True, p)
        elif t in (EV_BTN_DOWN, EV_BTN_UP):
            btn = ev[24]
            if not self.captured:
                if t == EV_BTN_DOWN and btn == 1:
                    x, y = struct.unpack_from("<ff", ev, 28)
                    p = self.sullo_schermo(x, y)
                    if self.su_x(x, y):
                        return False
                    if p and self.state == "connesso":
                        self.capture(True, p)
                return True
            if time.monotonic() - self.capture_at < 0.25 or (t == EV_BTN_DOWN and self.passi):
                return True          # il clic che attiva la finestra non va all'iPhone
            bit = HID_BTN.get(btn, 0)
            self.buttons = (self.buttons | bit) if t == EV_BTN_DOWN else (self.buttons & ~bit)
            self.send_mouse(force=True)
        elif t == EV_WHEEL and self.captured:
            x, y, d = struct.unpack_from("<ffI", ev, 24)
            k = -1 if d == 1 else 1
            self.wheel += y * k
            self.pan += x * k
        elif t in (EV_KEY_DOWN, EV_KEY_UP) and self.captured:
            sc = struct.unpack_from("<I", ev, 24)[0]
            down, rep = ev[36], ev[37]
            if sc == RELEASE_KEY:
                if down:
                    self.capture(False)
                return True
            if rep:
                return True
            if 224 <= sc <= 231:
                bit = 1 << (sc - 224)
                self.mods = (self.mods | bit) if down else (self.mods & ~bit)
            elif 0 < sc < 256:
                if down and sc not in self.keys:
                    self.keys.append(sc)
                elif not down and sc in self.keys:
                    self.keys.remove(sc)
            self.send_keys()
        return True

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
            if self.captured:
                dx, dy = F(), F()
                SDL_GetRelativeMouseState(C.byref(dx), C.byref(dy))
                if self.passi:                      # il puntatore sta andando al punto d'ingresso
                    if now >= self.passo_at:
                        x, y = self.passi.pop(0)
                        self.fx += x * SPEED
                        self.fy += y * SPEED
                        self.passo_at = now + 0.006
                elif dx.value or dy.value:
                    self.muovi(dx.value, dy.value)
                if self.captured:
                    self.send_mouse()
            frame = self.mirror.poll()
            if frame == "fine":
                self.streaming, self.sporco = False, True
                self.capture(False)
            elif frame:
                self.new_frame(*frame)
                if not self.streaming:
                    self.streaming, self.inizio = True, now
            if now - last_state > 0.5:
                last_state = now
                self.read_state()
            if self.toast and now > self.toast_until:
                self.toast, self.sporco = "", True
            if self.sistema_at and now > self.sistema_at:
                self.sistema_at = 0.0
                if self.video and not SDL_GetWindowFlags(self.win) & 0x81:      # non a tutto schermo
                    self.misura()
                    if abs(self.video[2] - self.size[0] + 2 * PAD) > 2 or abs(self.video[3] - self.size[1] + TESTA + PAD) > 2:
                        self.adatta(*self.tex_size, max(self.video[2:]))
            if self.sporco:
                self.draw()


def main():
    Gst.init(None)
    signal.signal(signal.SIGTERM, lambda *a: sys.exit(0))
    subprocess.run(["systemctl", "--user", "start", "mochaglass-iphonehid", "mochaglass-uxplay"], check=False)
    w = Window()
    try:
        w.run()
    finally:
        w.capture(False)
        w.release_all()
        w.mirror.stop()
        SDL_Quit()
        # niente servizi senza finestra: con una "tastiera" collegata l'iPhone nasconde la sua
        subprocess.run(["systemctl", "--user", "stop", "mochaglass-iphonehid", "mochaglass-uxplay"], check=False)


if __name__ == "__main__":
    main()
