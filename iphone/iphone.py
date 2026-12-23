#!/usr/bin/env python3
"""Finestra "iPhone": mostra lo schermo duplicato dell'iPhone (AirPlay via UxPlay) e,
quando ci clicchi sopra, manda mouse e tastiera del PC all'iPhone (Bluetooth via hid.py).

  clic sull'immagine  -> prendi il controllo (puntatore del PC bloccato e nascosto)
  Ctrl destro         -> torna al PC
  chiudi la finestra  -> spegne ricevitore AirPlay e mouse/tastiera Bluetooth

UxPlay manda i fotogrammi (I420 + caps serializzate con gdppay) su TCP locale;
qui li leggo con GStreamer e li disegno con SDL3, che sa anche bloccare il puntatore
su Wayland senza permessi speciali.
"""
import ctypes as C
import os, signal, socket, struct, subprocess, sys, time

import gi
gi.require_version("Gst", "1.0")
gi.require_version("GstApp", "1.0")
gi.require_version("GstVideo", "1.0")
from gi.repository import Gst, GstApp, GstVideo  # noqa: E402
import pwd  # noqa: E402
NOME = "PC di " + ((pwd.getpwuid(os.getuid()).pw_gecos.split(",")[0].split() or [os.environ.get("USER", "casa")])[0])      # come in hid.py

RUN = os.environ.get("XDG_RUNTIME_DIR", "/tmp")
SOCK = os.path.join(RUN, "mochaglass-hid.sock")
STATE = os.path.join(RUN, "mochaglass-hid.state")
PORT = 47123          # canale video locale da UxPlay (solo 127.0.0.1)
ACCENT_FILE = os.path.expanduser("~/.local/share/mochaglass-accent/current")
FONTS = "/usr/share/fonts/rsms-inter-fonts/"
SPEED = 1.0          # moltiplicatore del movimento del mouse
RELEASE_KEY = 228    # Ctrl destro (scancode USB HID)
W0, H0 = 420, 860    # dimensione iniziale (telefono in verticale)

sdl = C.CDLL("libSDL3.so.0")
ttf = C.CDLL("libSDL3_ttf.so.0")


class Color(C.Structure):
    _fields_ = [("r", C.c_uint8), ("g", C.c_uint8), ("b", C.c_uint8), ("a", C.c_uint8)]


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
SDL_RenderLine = fn(sdl, "SDL_RenderLine", B, P, F, F, F, F)
SDL_RenderPresent = fn(sdl, "SDL_RenderPresent", B, P)
SDL_RenderTexture = fn(sdl, "SDL_RenderTexture", B, P, P, C.POINTER(FRect), C.POINTER(FRect))
SDL_CreateTexture = fn(sdl, "SDL_CreateTexture", P, P, U32, I, I, I)
SDL_SetTextureScaleMode = fn(sdl, "SDL_SetTextureScaleMode", B, P, I)
SDL_UpdateYUVTexture = fn(sdl, "SDL_UpdateYUVTexture", B, P, P, P, I, P, I, P, I)
SDL_CreateTextureFromSurface = fn(sdl, "SDL_CreateTextureFromSurface", P, P, P)
SDL_GetTextureSize = fn(sdl, "SDL_GetTextureSize", B, P, PF, PF)
SDL_DestroyTexture = fn(sdl, "SDL_DestroyTexture", None, P)
SDL_DestroySurface = fn(sdl, "SDL_DestroySurface", None, P)
SDL_WaitEventTimeout = fn(sdl, "SDL_WaitEventTimeout", B, P, C.c_int32)
SDL_PollEvent = fn(sdl, "SDL_PollEvent", B, P)
SDL_SetWindowRelativeMouseMode = fn(sdl, "SDL_SetWindowRelativeMouseMode", B, P, B)
SDL_SetWindowKeyboardGrab = fn(sdl, "SDL_SetWindowKeyboardGrab", B, P, B)
SDL_GetRelativeMouseState = fn(sdl, "SDL_GetRelativeMouseState", U32, PF, PF)
TTF_Init = fn(ttf, "TTF_Init", B)
TTF_OpenFont = fn(ttf, "TTF_OpenFont", P, C.c_char_p, F)
TTF_RenderText_Blended = fn(ttf, "TTF_RenderText_Blended", P, P, C.c_char_p, C.c_size_t, Color)

EV_QUIT, EV_FOCUS_LOST, EV_CLOSE = 0x100, 0x20F, 0x210
EV_KEY_DOWN, EV_KEY_UP = 0x300, 0x301
EV_BTN_DOWN, EV_BTN_UP, EV_WHEEL = 0x401, 0x402, 0x403
PIXELFORMAT_IYUV = 0x56555949
HID_BTN = {1: 0x01, 2: 0x04, 3: 0x02, 4: 0x08, 5: 0x10}   # SDL -> bit HID (sx, dx, centrale)


def hexcol(h, a=255):
    h = h.strip().lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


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
    def __init__(self):
        try:
            self.accent = hexcol(open(ACCENT_FILE).read())
        except (OSError, ValueError):
            self.accent = hexcol("#89b4fa")
        SDL_SetAppMetadata(b"iPhone", b"1.0", b"mochaglass-iphonepad")
        if not SDL_Init(0x20):
            sys.exit("SDL: %s" % SDL_GetError().decode())
        TTF_Init()
        # ridimensionabile + alta densità
        self.win = SDL_CreateWindow(b"iPhone", W0, H0, 0x20 | 0x2000)
        self.ren = SDL_CreateRenderer(self.win, None)
        SDL_SetRenderVSync(self.ren, 1)
        SDL_SetRenderDrawBlendMode(self.ren, 1)
        self.fonts, self.cache = {}, {}
        self.tex, self.tex_size = None, (0, 0)
        self.video = None          # rettangolo dell'immagine in pixel finestra
        self.mirror = Mirror()
        self.streaming = False
        self.last_frame = 0.0
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        self.captured = False
        self.capture_at = 0.0
        self.toast, self.toast_until = "", 0.0
        self.buttons, self.mods, self.keys = 0, 0, []
        self.fx = self.fy = self.wheel = self.pan = 0.0
        self.state = ""
        self.scale = 1.0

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
        self.send_mouse(force=True)
        self.send_keys()

    def capture(self, on):
        if on == self.captured:
            return
        self.captured = on
        SDL_SetWindowRelativeMouseMode(self.win, on)
        SDL_SetWindowKeyboardGrab(self.win, on)
        SDL_GetRelativeMouseState(None, None)      # azzera il movimento accumulato
        if on:
            self.capture_at = time.monotonic()
            self.say("Ctrl destro: torni al PC  ·  Super+H: schermata Home", 4)
        else:
            self.release_all()

    def say(self, text, secs):
        self.toast, self.toast_until = text, time.monotonic() + secs

    # ---- disegno
    def font(self, name, size):
        k = (name, size, self.scale)
        if k not in self.fonts:
            self.fonts[k] = TTF_OpenFont((FONTS + name).encode(), size * self.scale)
        return self.fonts[k]

    def text_tex(self, s, name, size, col):
        k = (s, name, size, col, self.scale)
        if k not in self.cache:
            surf = TTF_RenderText_Blended(self.font(name, size), s.encode(), 0, Color(*col))
            if not surf:
                return None
            tex = SDL_CreateTextureFromSurface(self.ren, surf)
            SDL_DestroySurface(surf)
            w, h = F(), F()
            SDL_GetTextureSize(tex, C.byref(w), C.byref(h))
            self.cache[k] = (tex, w.value, h.value)
            if len(self.cache) > 48:
                SDL_DestroyTexture(self.cache.pop(next(iter(self.cache)))[0])
        return self.cache[k]

    def text(self, s, cx, y, name="Inter-Regular.ttf", size=13, col=(205, 214, 244, 255)):
        """Testo centrato orizzontalmente su cx (pixel)."""
        t = self.text_tex(s, name, size, col)
        if t:
            tex, w, h = t
            SDL_RenderTexture(self.ren, tex, None, C.byref(FRect(cx - w / 2, y, w, h)))
            return w, h
        return 0, 0

    def rrect(self, x, y, w, h, r, col):
        SDL_SetRenderDrawColor(self.ren, *col)
        for i in range(int(h)):
            yy = y + i + 0.5
            dy = max(0.0, r - (i + 0.5), (i + 0.5) - (h - r))
            dx = r - (max(0.0, r * r - dy * dy) ** 0.5) if dy > 0 else 0.0
            SDL_RenderLine(self.ren, x + dx, yy, x + w - dx, yy)

    def pill(self, msg, cx, y, strong=False):
        s = self.scale
        t = self.text_tex(msg, "Inter-SemiBold.ttf", 13, (17, 17, 27, 255) if strong else (255, 255, 255, 255))
        if not t:
            return
        tex, w, h = t
        pw, ph = w + 32 * s, h + 16 * s
        col = self.accent if strong else (17, 17, 27, 200)
        self.rrect(cx - pw / 2, y, pw, ph, ph / 2, col)
        SDL_RenderTexture(self.ren, tex, None, C.byref(FRect(cx - w / 2, y + 8 * s, w, h)))

    def draw(self):
        ow, oh = I(), I()
        SDL_GetRenderOutputSize(self.ren, C.byref(ow), C.byref(oh))
        ow, oh = ow.value, oh.value
        ww, wh = I(), I()
        SDL_GetWindowSize(self.win, C.byref(ww), C.byref(wh))
        self.scale = ow / max(1, ww.value)
        s = self.scale
        SDL_SetRenderDrawColor(self.ren, 17, 17, 27, 255)
        SDL_RenderClear(self.ren)
        cx = ow / 2
        if self.streaming and self.tex:
            tw, th = self.tex_size
            k = min(ow / tw, oh / th)
            vw, vh = tw * k, th * k
            vx, vy = (ow - vw) / 2, (oh - vh) / 2
            SDL_RenderTexture(self.ren, self.tex, None, C.byref(FRect(vx, vy, vw, vh)))
            self.video = (vx / s, vy / s, vw / s, vh / s)
            if self.captured:
                # bordo sottile color accento: si capisce subito che mouse e tastiera vanno all'iPhone
                a = self.accent
                SDL_SetRenderDrawColor(self.ren, a[0], a[1], a[2], 255)
                for i in range(int(3 * s)):
                    SDL_RenderLine(self.ren, vx + i, vy + i, vx + vw - i, vy + i)
                    SDL_RenderLine(self.ren, vx + i, vy + vh - i, vx + vw - i, vy + vh - i)
                    SDL_RenderLine(self.ren, vx + i, vy + i, vx + i, vy + vh - i)
                    SDL_RenderLine(self.ren, vx + vw - i, vy + i, vx + vw - i, vy + vh - i)
            elif self.state != "connesso":
                self.pill("Mouse e tastiera non ancora collegati", cx, oh - 64 * s)
            elif time.monotonic() > self.toast_until:
                self.pill("Clicca sullo schermo per controllare l'iPhone", cx, oh - 64 * s)
        else:
            self.video = None
            y = oh * 0.30
            a = self.accent
            self.rrect(cx - 36 * s, y, 72 * s, 72 * s, 36 * s, (a[0], a[1], a[2], 40))
            self.rrect(cx - 12 * s, y + 16 * s, 24 * s, 40 * s, 6 * s, a)
            self.rrect(cx - 9 * s, y + 20 * s, 18 * s, 30 * s, 3 * s, (17, 17, 27, 255))
            y += 100 * s
            _, h = self.text("Duplica lo schermo dell'iPhone", cx, y, "Inter-SemiBold.ttf", 17, (255, 255, 255, 255))
            y += h + 14 * s
            for line in ("Sull'iPhone apri il Centro di Controllo,", "tocca Duplica schermo",
                         "e scegli «%s»." % NOME):
                _, h = self.text(line, cx, y, size=13, col=(205, 214, 244, 220))
                y += h + 4 * s
            y += 24 * s
            righe = {"connesso": ("Mouse e tastiera collegati.", "Se non vedi il puntatore, sull'iPhone accendi AssistiveTouch:", "Impostazioni › Accessibilità › Tocco."),
                     "in attesa": ("Mouse e tastiera: aspetto l'iPhone.", "Se è già abbinato, spegni e riaccendi il suo Bluetooth.", "Altrimenti collegalo dalla finestra «Telefono».")}
            for line in righe.get(self.state, ("Mouse e tastiera: accendi il Bluetooth del PC.",)):
                _, h = self.text(line, cx, y, size=12, col=(166, 173, 200, 230))
                y += h + 4 * s
        if self.toast and time.monotonic() < self.toast_until:
            self.pill(self.toast, cx, 24 * s, strong=True)
        SDL_RenderPresent(self.ren)

    # ---- video
    def new_frame(self, info, data):
        w, h = info.width, info.height
        if (w, h) != self.tex_size or not self.tex:
            if self.tex:
                SDL_DestroyTexture(self.tex)
            self.tex = SDL_CreateTexture(self.ren, PIXELFORMAT_IYUV, 1, w, h)
            SDL_SetTextureScaleMode(self.tex, 1)        # lineare: niente "granelli" quando si scala
            # adatta la finestra all'orientamento (verticale/orizzontale), alta ~85% dello schermo
            if (self.tex_size[0] > self.tex_size[1]) != (w > h) or self.tex_size == (0, 0):
                ww, wh = I(), I()
                SDL_GetWindowSize(self.win, C.byref(ww), C.byref(wh))
                if w > h:
                    nw = max(ww.value, wh.value); nh = int(nw * h / w)
                else:
                    nh = max(ww.value, wh.value); nw = int(nh * w / h)
                SDL_SetWindowSize(self.win, nw, nh)
            self.tex_size = (w, h)
        base = C.cast(C.c_char_p(data), C.c_void_p).value
        st, of = info.stride, info.offset
        SDL_UpdateYUVTexture(self.tex, None, base + of[0], st[0], base + of[1], st[1], base + of[2], st[2])
        self._keep = data          # il buffer deve vivere fino al disegno

    def read_state(self):
        try:
            st = open(STATE).read().strip()
        except OSError:
            st = ""
        if st != self.state:
            self.state = st
            if st != "connesso":
                self.capture(False)
            return True
        return False

    # ---- eventi
    def inside_video(self, ev):
        if not self.video:
            return False
        x, y = struct.unpack_from("<ff", ev, 28)
        vx, vy, vw, vh = self.video
        return vx <= x <= vx + vw and vy <= y <= vy + vh

    def handle(self, ev):
        t = struct.unpack_from("<I", ev, 0)[0]
        if t in (EV_QUIT, EV_CLOSE):
            return False
        if t == EV_FOCUS_LOST:
            self.capture(False)
        elif t in (EV_BTN_DOWN, EV_BTN_UP):
            btn = ev[24]
            if not self.captured:
                # il controllo passa all'iPhone solo cliccando sull'immagine del telefono
                if t == EV_BTN_DOWN and btn == 1 and self.inside_video(ev):
                    if self.state == "connesso":
                        self.capture(True)
                    else:
                        self.say("Spegni e riaccendi il Bluetooth dell'iPhone", 4)
                return True
            if time.monotonic() - self.capture_at < 0.25:
                return True          # il clic che ha preso il controllo non va all'iPhone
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
            if self.captured:
                dx, dy = F(), F()
                SDL_GetRelativeMouseState(C.byref(dx), C.byref(dy))
                self.fx += dx.value * SPEED
                self.fy += dy.value * SPEED
                self.send_mouse()
            now = time.monotonic()
            frame = self.mirror.poll()
            if frame == "fine":
                self.streaming = False
                self.capture(False)
            elif frame:
                self.new_frame(*frame)
                self.streaming, self.last_frame = True, now
            elif self.streaming and now - self.last_frame > 3:
                # iOS non manda fotogrammi se lo schermo è fermo: non è una disconnessione
                pass
            if now - last_state > 0.5:
                last_state = now
                self.read_state()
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
