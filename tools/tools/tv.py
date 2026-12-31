"""Mocha TV: il PC visto dal divano. Tutto schermo, si usa con le frecce + Invio o con un controller.

  mt.py tv                 apre Mocha TV
  mt.py tv widevine        installa il modulo Widevine (Netflix, Prime Video, Disney+... dentro Mocha TV)
  mt.py tv stato           dice se Widevine c'è e quale versione
"""
import glob
import hashlib
import json
import os
import re
import struct
import subprocess
import sys
import threading
import time

from PySide6.QtCore import QObject, Property, Signal, Slot

import core
import steamlib
from tools import catalogo, piattaforme
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

VIDEO_EXT = (".mp4", ".mkv", ".webm", ".avi", ".mov", ".m4v")
TV_DIR = os.path.join(core.HOME, ".local/share/mochaglass-tv")
WIDEVINE_DIR = os.path.join(TV_DIR, "widevine")
RECENT = os.path.join(core.STATE, "tv-recenti.json")
# YouTube nella sua versione per TV: si usa con le frecce
TV_UA = ("Mozilla/5.0 (SMART-TV; Linux; Tizen 6.0) AppleWebKit/537.36 (KHTML, like Gecko) "
         "76.0.3809.146/6.0 TV Safari/537.36")
# siti di streaming: solo nome e un colore (niente loghi).
# drm=True: servono Widevine (si guardano in Mocha TV se il modulo c'è, altrimenti nella finestra TV di Firefox)
STREAMING = [
    {"id": "https://www.youtube.com/tv", "name": "YouTube", "sub": trad("Versione TV, con le frecce"), "tint": "#f38ba8", "ua": "tv", "zoom": 1.0},
    {"id": "https://www.netflix.com", "name": "Netflix", "sub": trad("Film e serie"), "tint": "#eba0ac", "drm": True, "ua": "chrome", "zoom": 1.25},
    {"id": "https://www.primevideo.com", "name": "Prime Video", "sub": trad("Film e serie"), "tint": "#74c7ec", "drm": True, "ua": "chrome", "zoom": 1.25},
    {"id": "https://www.disneyplus.com", "name": "Disney+", "sub": trad("Film e serie"), "tint": "#b4befe", "drm": True, "ua": "chrome", "zoom": 1.25},
    {"id": "https://www.raiplay.it", "name": "RaiPlay", "sub": trad("TV italiana"), "tint": "#89b4fa", "zoom": 1.4},
    {"id": "https://www.mediasetinfinity.mediaset.it", "name": "Mediaset Infinity", "sub": trad("TV italiana"), "tint": "#94e2d5", "drm": True, "ua": "chrome", "zoom": 1.25},
    {"id": "https://www.twitch.tv", "name": "Twitch", "sub": trad("Dirette"), "tint": "#cba6f7", "zoom": 1.4},
]
FF_PROFILE = os.path.join(TV_DIR, "firefox")
FF_PREFS = {
    "media.eme.enabled": True, "media.gmp-widevinecdm.enabled": True, "media.gmp-widevinecdm.visible": True,
    "browser.shell.checkDefaultBrowser": False, "browser.aboutwelcome.enabled": False,
    "browser.startup.homepage_override.mstone": "ignore", "startup.homepage_welcome_url": "",
    "datareporting.policy.dataSubmissionEnabled": False, "toolkit.telemetry.reportingpolicy.firstRun": False,
    "full-screen-api.warning.timeout": 0, "browser.tabs.warnOnClose": False, "layout.css.prefers-color-scheme.content-override": 0,
    "layout.css.devPixelsPerPx": "1.3", "browser.sessionstore.resume_from_crash": False,
}


# ------------------------------------------------------------------ Widevine (il modulo DRM di Google)
def version_key(path):
    """Versione presa dalla cartella (es. .../4.10.3112.0/...) per scegliere la piu' recente."""
    m = re.search(r"/(\d+(?:\.\d+)+)/", path)
    return [int(x) for x in m.group(1).split(".")] if m else [0]


def widevine_path():
    """libwidevinecdm.so da usare: quello installato da Mocha TV, altrimenti quello scaricato da Firefox."""
    pats = [os.path.join(WIDEVINE_DIR, "*", "_platform_specific", "linux_x64", "libwidevinecdm.so"),
            os.path.join(FF_PROFILE, "gmp-widevinecdm", "*", "libwidevinecdm.so"),
            os.path.join(core.HOME, ".mozilla", "firefox", "*", "gmp-widevinecdm", "*", "libwidevinecdm.so")]
    for pat in pats:
        found = sorted(glob.glob(pat), key=version_key)
        if found:
            return found[-1]
    return ""


def widevine_offer():
    """Pacchetto ufficiale indicato dal servizio aggiornamenti di Mozilla (lo stesso che scarica Firefox)."""
    import urllib.request
    ver = (subprocess.run(["firefox", "--version"], capture_output=True, text=True).stdout.split() or ["", "", "140.0"])[-1]
    url = ("https://aus5.mozilla.org/update/3/GMP/%s/20260101000000/Linux_x86_64-gcc3/en-US/release/Linux/default/default/update.xml" % ver)
    xml = urllib.request.urlopen(url, timeout=20).read().decode()
    m = re.search(r'<addon id="gmp-widevinecdm"([^>]*)>', xml)
    if not m:
        raise RuntimeError(trad("il servizio di Mozilla non indica nessun pacchetto Widevine"))
    attrs = dict(re.findall(r'(\w+)="([^"]*)"', m.group(1)))
    return {"url": attrs["URL"], "size": int(attrs["size"]), "sha512": attrs["hashValue"], "version": attrs["version"]}


def crx_payload(data):
    """Un .crx3 e' un'intestazione firmata seguita da uno zip: restituisce lo zip."""
    if data[:4] == b"Cr24":
        version, header = struct.unpack("<II", data[4:12])
        if version == 3:
            return data[12 + header:]
    return data


def install_widevine(log=print):
    import io
    import urllib.request
    import zipfile
    offer = widevine_offer()
    log("Widevine %s · %.1f MB · %s" % (offer["version"], offer["size"] / 1e6, offer["url"].split("/")[2]))
    data = urllib.request.urlopen(offer["url"], timeout=120).read()
    if len(data) != offer["size"] or hashlib.sha512(data).hexdigest() != offer["sha512"]:
        raise RuntimeError(trad("il file scaricato non corrisponde alla firma pubblicata: non lo installo"))
    dest = os.path.join(WIDEVINE_DIR, offer["version"])
    tmp = dest + ".tmp"
    with zipfile.ZipFile(io.BytesIO(crx_payload(data))) as z:
        names = z.namelist()
        if "_platform_specific/linux_x64/libwidevinecdm.so" not in names:
            raise RuntimeError(trad("il pacchetto non contiene il modulo per Linux"))
        z.extractall(tmp)
    if os.path.exists(dest):
        import shutil
        shutil.rmtree(dest)
    os.replace(tmp, dest)
    log(trad("Installato in ") + dest)
    return dest


# ------------------------------------------------------------------ contenuti
def videos(limit=30):
    base = subprocess.run(["xdg-user-dir", "VIDEOS"], capture_output=True, text=True).stdout.strip() or os.path.join(core.HOME, "Video")
    files = [f for f in glob.glob(os.path.join(base, "**", "*"), recursive=True) if f.lower().endswith(VIDEO_EXT)]
    files.sort(key=lambda f: -os.path.getmtime(f))
    files = files[:limit]
    missing = [f for f in files if not os.path.exists(thumb_path(f))]
    if missing:      # le anteprime mancanti si preparano in sottofondo: ci sono dalla prossima apertura
        threading.Thread(target=make_thumbs, args=(missing,), daemon=True).start()
    out = []
    for f in files:
        t = thumb_path(f)
        out.append({"id": f, "name": os.path.splitext(os.path.basename(f))[0], "sub": os.path.basename(os.path.dirname(f)),
                    "tint": "#a6e3a1", "hero": t if os.path.exists(t) else ""})
    return out


THUMBS = os.path.join(core.HOME, ".cache/mochaglass-tv/anteprime")


def thumb_path(f):
    st = os.stat(f)
    key = hashlib.sha1(("%s|%d|%d" % (f, st.st_size, int(st.st_mtime))).encode()).hexdigest()[:16]
    return os.path.join(THUMBS, key + ".jpg")


def make_thumbs(files):
    os.makedirs(THUMBS, exist_ok=True)
    for f in files:
        out = thumb_path(f)
        tmp = out + ".tmp.jpg"
        # un fotogramma al 15% del video (dopo titoli e schermate nere)
        dur = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f],
                             capture_output=True, text=True).stdout.strip()
        at = float(dur) * 0.15 if re.match(r"^[\d.]+$", dur or "") else 5
        r = subprocess.run(["nice", "-n", "15", "ffmpeg", "-v", "error", "-y", "-ss", "%.1f" % at, "-i", f, "-frames:v", "1",
                            "-vf", "scale=960:-2", "-q:v", "4", tmp], capture_output=True)
        if r.returncode == 0 and os.path.exists(tmp):
            os.replace(tmp, out)


def launch(*cmd):
    subprocess.Popen(["setsid", "-f"] + list(cmd), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def remember(recent, row, item, limit=8):
    """Recenti: l'ultimo aperto in testa, senza doppioni."""
    entry = {"row": row, "id": item["id"]}
    out = [entry] + [r for r in recent if (r["row"], r["id"]) != (row, item["id"])]
    return out[:limit]


# ------------------------------------------------------------------ controller (senza Steam)
# Eventi del kernel (struct input_event): tempo, tipo, codice, valore
EV_KEY, EV_ABS = 1, 3
PAD_KEYS = {304: "Return", 305: "Back", 307: "Back", 316: "Home", 315: "Space", 314: "Back",   # A, B, Y/X, Guida, Start, Select
            544: "Up", 545: "Down", 546: "Left", 547: "Right"}                                  # croce digitale come tasti
# tasti in più, usati dalla tastiera a schermo e dal puntatore: X/Y, dorsali, Start, clic della levetta destra
PAD_EXTRA = {307: "X", 308: "Y", 310: "LB", 311: "RB", 315: "Start", 318: "Click"}


def pad_devices(proc_devices):
    """Joypad dal contenuto di /proc/bus/input/devices -> [(nome, eventN)]."""
    out = []
    for block in proc_devices.strip().split("\n\n"):
        name = re.search(r'N: Name="([^"]*)"', block)
        handlers = re.search(r"H: Handlers=(.*)", block)
        if not handlers or not re.search(r"\bjs\d+", handlers.group(1)):
            continue
        ev = re.search(r"\b(event\d+)", handlers.group(1))
        if ev:
            out.append((name.group(1) if name else "?", ev.group(1)))
    return out


class PadDecoder:
    """Trasforma gli eventi di un joypad in tasti: croce, levetta sinistra (con ripetizione), pulsanti.
    nintendo=True: A e' il tasto a destra (BTN_EAST) e conferma, B quello in basso torna indietro."""
    def __init__(self, lo=-32768, hi=32767, nintendo=False):
        self.lo, self.hi = lo, hi
        self.stick = {0: 0, 1: 0}
        self.hat = {16: 0, 17: 0}
        self.right = [0.0, 0.0]               # levetta destra: muove il puntatore
        self.keys = {**PAD_KEYS, **({304: "Back", 305: "Return"} if nintendo else {})}

    def feed(self, etype, code, value):
        keys = []
        if etype == EV_KEY and value == 1 and (code in self.keys or code in PAD_EXTRA):
            keys.append(self.keys.get(code) or PAD_EXTRA[code])
        elif etype == EV_ABS and code in (3, 4):                       # levetta destra
            pos = (value - (self.lo + self.hi) / 2) / ((self.hi - self.lo) / 2 or 1)
            self.right[code - 3] = 0.0 if abs(pos) < 0.18 else max(-1.0, min(1.0, pos))
        elif etype == EV_ABS and code in (16, 17):                     # croce come assi (ABS_HAT0X/Y)
            self.hat[code] = value
            if value:
                keys.append(("Left" if value < 0 else "Right") if code == 16 else ("Up" if value < 0 else "Down"))
        elif etype == EV_ABS and code in (0, 1):                       # levetta sinistra
            mid, span = (self.lo + self.hi) / 2, (self.hi - self.lo) / 2 or 1
            pos = (value - mid) / span
            d = -1 if pos < -0.6 else 1 if pos > 0.6 else 0
            if d != self.stick[code]:
                self.stick[code] = d
                if d:
                    keys.append(("Left" if d < 0 else "Right") if code == 0 else ("Up" if d < 0 else "Down"))
        return keys

    def held(self):
        """Direzione tenuta con la croce o la levetta (per la ripetizione), o None."""
        if self.hat[16]:
            return "Left" if self.hat[16] < 0 else "Right"
        if self.hat[17]:
            return "Up" if self.hat[17] < 0 else "Down"
        if self.stick[0]:
            return "Left" if self.stick[0] < 0 else "Right"
        if self.stick[1]:
            return "Up" if self.stick[1] < 0 else "Down"
        return None


class Pads(QObject):
    """Legge i joypad in un thread e manda tasti al thread principale."""
    key = Signal(str, int, str)          # tasto, codice del pulsante (0 = direzione), nome del controller
    stick = Signal(float, float)         # levetta destra: spostamento in questo istante (-1..1)

    def __init__(self):
        super().__init__()
        self.open_devs = {}
        threading.Thread(target=self.loop, daemon=True).start()

    def loop(self):
        import fcntl
        import select
        fmt = "llHHi"
        size = struct.calcsize(fmt)
        decoders, last_scan, repeat_at, names = {}, 0, {}, {}
        last_move = 0
        while True:
            now = time.time()
            if now - last_scan > 3:                                    # controller accesi o collegati dopo
                last_scan = now
                try:
                    devs = pad_devices(open("/proc/bus/input/devices").read())
                except OSError:
                    devs = []
                for name, ev in devs:
                    if ev in self.open_devs or "Steam" in name:
                        continue
                    try:
                        fd = os.open("/dev/input/" + ev, os.O_RDONLY | os.O_NONBLOCK)
                    except OSError:
                        continue
                    lo, hi = self.range(fd, fcntl)
                    self.open_devs[ev] = fd
                    decoders[fd] = PadDecoder(lo, hi, nintendo="Nintendo" in name)
                    names[fd] = name
                    print("tv: controller", name, ev, file=sys.stderr, flush=True)
            fds = list(self.open_devs.values())
            moving = any(d.right != [0.0, 0.0] for d in decoders.values())      # puntatore in moto: 60 passi al secondo
            ready = select.select(fds, [], [], 0.016 if moving else 0.12)[0] if fds else (time.sleep(0.5) or [])
            for fd in ready:
                try:
                    data = os.read(fd, size * 64)
                except OSError:                                         # staccato
                    for ev, f in list(self.open_devs.items()):
                        if f == fd:
                            del self.open_devs[ev]
                    decoders.pop(fd, None)
                    names.pop(fd, None)
                    os.close(fd)
                    continue
                for i in range(0, len(data) - size + 1, size):
                    _s, _u, etype, code, value = struct.unpack(fmt, data[i:i + size])
                    for k in decoders[fd].feed(etype, code, value):
                        self.emit_key(k, code if etype == EV_KEY else 0, names.get(fd, ""))
                        repeat_at[fd] = time.time() + 0.42
            for fd, dec in decoders.items():                          # croce o levetta tenuta: ripete come una tastiera
                h = dec.held()
                if h and time.time() >= repeat_at.get(fd, 0):
                    self.emit_key(h, 0, names.get(fd, ""))
                    repeat_at[fd] = time.time() + 0.13
                if dec.right != [0.0, 0.0] and time.time() - last_move >= 0.015:
                    last_move = time.time()
                    self.stick.emit(*dec.right)

    @staticmethod
    def range(fd, fcntl):
        """Minimo e massimo dell'asse X (EVIOCGABS(0))."""
        try:
            buf = bytearray(24)
            fcntl.ioctl(fd, 0x80184540, buf)
            _v, lo, hi = struct.unpack("iii", bytes(buf[:12]))
            return (lo, hi) if hi > lo else (-32768, 32767)
        except OSError:
            return -32768, 32767

    def emit_key(self, k, code=0, name=""):
        # anche con Steam aperto: Steam non traduce sempre il controller in tasti (es. il Pro Controller).
        # Se lo fa, il doppione lo scarta il filtro in Api (Dedupe).
        self.key.emit(k, code, name)


class Dedupe(QObject):
    """Una pressione del controller non deve contare due volte (nostra + quella di Steam Input, se attivo).
    I tasti che mandiamo noi hanno nativeScanCode 0; quelli veri (tastiera o Steam) no."""
    WINDOW = 0.15

    def __init__(self):
        super().__init__()
        self.real, self.pad = {}, {}

    def recent_real(self, code):
        return time.time() - self.real.get(code, 0) < self.WINDOW

    def pad_sent(self, code):
        self.pad[code] = time.time()

    def eventFilter(self, obj, ev):
        from PySide6.QtCore import QEvent
        if ev.type() in (QEvent.KeyPress, QEvent.KeyRelease) and ev.nativeScanCode():
            k = ev.key()
            if ev.type() == QEvent.KeyPress:
                self.real[k] = time.time()
            if time.time() - self.pad.get(k, 0) < self.WINDOW:      # doppione di una pressione gia' mandata
                return True
        return False


# ------------------------------------------------------------------ API per il QML
def baseDomainPy(u):
    h = re.sub(r"^[a-z]+://", "", u).split("/")[0].split(":")[0].lower()
    return ".".join(h.split(".")[-2:])


class Api(QObject):
    externalChanged = Signal()
    recentChanged = Signal()
    keyChanged = Signal()
    trovati = Signal(str, "QVariant", str)          # testo cercato, risultati, errore ("" se tutto bene)
    doveTrovato = Signal(int, "QVariant", str)      # id TMDB, servizi, errore
    chiaveProvata = Signal(bool, str)               # chiave salvata?, messaggio
    linkAnalizzato = Signal(str, "QVariant", str)   # link, scheda pronta, errore
    padTastiera = Signal(str)                       # tasto del controller mentre la tastiera a schermo è aperta
    apriTastiera = Signal(str)                      # A su un campo di testo: apre la tastiera (nome del controller)
    campoPronto = Signal(bool, str)                 # la selezione è (o non è più) su un campo: suggerimento «A per scrivere»
    togliScelta = Signal(str)                       # X sul controller, nella schermata principale
    puntatore = Signal(float, float)                # levetta destra
    puntatoreClic = Signal()
    premutoOk = Signal()                            # A, OK o clic: da qui in poi la pagina che cambia l'ha voluta chi guarda
    puntatoreVia = Signal()                         # croce o levetta sinistra: si torna alla selezione
    widevineStato = Signal(str, str)                # "scarico" | "pronto" | "errore", messaggio
    telefono = Signal("QVariantMap")                # dal servizio del Ponte: codice da inquadrare, telefoni collegati
    puntatoreSposta = Signal(float, float)          # piano tattile del telefono: spostamento in punti
    puntatoreScorri = Signal(float)

    # ---------------- il telefono come telecomando (tools/ponte.py)
    def telAvvia(self):
        if self._filo is None:
            from tools import ponte
            self.telefono.connect(self._dal_telefono)
            self._filo = ponte.Filo(self.telefono.emit, [{"op": "tv", "stato": {}}])
            from PySide6.QtCore import QTimer
            self._tel_t = QTimer(self)
            self._tel_t.timeout.connect(self._tel_stato)
            self._tel_t.start(300)

    @Slot()
    def telInizio(self):                             # dal QML: i timer vogliono l'applicazione già nata
        if core.load_json(os.path.join(core.CONF, "ponte.json"), {}).get("attivo") and not os.environ.get("MT_NOMON"):
            self.telAvvia()                          # i telefoni già abbinati vedono subito il telecomando

    @Slot()
    def telCodice(self):
        self.telAvvia()
        if not self._filo.manda({"op": "codice", "ospite": True, "numerico": True}):
            self._filo.vuole_codice = True

    @Slot()
    def telPorta(self):
        def run():
            from tools import ponte
            ok, frase = ponte.apri_porta()
            self.telefono.emit({"op": "porta", "ok": ok, "frase": frase})
        self._bg(run)

    @Slot(str)
    def telTitolo(self, t):
        self._tel_titolo = t

    @staticmethod
    def _coperto(o):
        """I campi password di Mocha TV non lo dicono con ImHints, e property("echoMode") va in errore: si chiede al QML."""
        from PySide6.QtQml import QQmlEngine, QQmlExpression
        ctx = QQmlEngine.contextForObject(o)
        if ctx is None:                              # un sito: lì ImHints basta
            return False
        v = QQmlExpression(ctx, o, "typeof echoMode === 'undefined' ? 0 : Number(echoMode)").evaluate()
        return (v[0] if isinstance(v, tuple) else v) != 0

    def _tel_stato(self):
        """Al telefono serve sapere se c'è un campo dove scrivere (e se è una password): mai cosa c'è scritto."""
        from PySide6.QtCore import QCoreApplication, Qt
        from PySide6.QtGui import QGuiApplication, QInputMethodQueryEvent
        o, segreto = self._campo(), False
        if o is not None:
            q = QInputMethodQueryEvent(Qt.ImHints)
            QCoreApplication.sendEvent(o, q)
            segreto = bool(int(q.value(Qt.ImHints) or 0) & Qt.ImhHiddenText.value) or self._coperto(o)
        # «quale» cambia quando ci si può essere spostati in un altro campo: il telefono riparte da zero
        s = {"campo": o is not None, "password": segreto, "quale": self._giro, "titolo": self._external or self._tel_titolo,
             "davanti": QGuiApplication.focusWindow() is not None or bool(self._external)}
        if s != self._tel_ultimo and self._filo.manda({"op": "tv", "stato": s}):
            self._tel_ultimo = s
        if getattr(self._filo, "vuole_codice", False) and self._filo.manda({"op": "codice", "ospite": True, "numerico": True}):
            self._filo.vuole_codice = False

    def _dal_telefono(self, m):
        if m.get("op") == "caduto":                  # il servizio è ripartito: gli si ridice tutto
            self._tel_ultimo = None
            return
        if m.get("op") != "comando":
            return
        if m.get("tasto") in ("Up", "Down", "Left", "Right", "Return", "Back", "Home", "Space"):
            self.pad_key(m["tasto"], 0, "telefono")
        if m.get("volume") in ("+", "-"):
            launch("wpctl", "set-volume", "-l", "1", "@DEFAULT_AUDIO_SINK@", "5%" + m["volume"])
        num = lambda k: max(-600.0, min(600.0, float(m[k]))) if isinstance(m.get(k), (int, float)) else 0.0
        if num("dx") or num("dy"):
            self.puntatoreSposta.emit(num("dx"), num("dy"))
        if num("scorri"):
            self.puntatoreScorri.emit(num("scorri"))
        if m.get("clic") is True:
            self._giro += 1                          # può essere caduto su un altro campo
            self.puntatoreClic.emit()
        if self._campo() is None:
            return
        if m.get("pulisci") is True:
            self._svuota()
        n = m.get("cancella")
        if isinstance(n, int) and not isinstance(n, bool) and n > 0:
            self._cancella(min(n, 500))
        if isinstance(m.get("testo"), str) and m["testo"]:
            self.scrivi(re.sub(r"[\x00-\x1f\x7f]", " ", m["testo"])[:2000])
        if m.get("invio") is True:
            from PySide6.QtCore import QTimer
            if self._tastiera:
                self.padTastiera.emit("Start")       # chiude la tastiera a schermo e preme Invio
            else:
                QTimer.singleShot(120, lambda: self.tasto("invio"))

    def _cancella(self, n):
        """Backspace n volte, subito e non in coda: il testo che segue nello stesso comando deve arrivare dopo."""
        from PySide6.QtCore import QCoreApplication, Qt
        from PySide6.QtGui import QGuiApplication, QKeyEvent
        win = QGuiApplication.focusWindow()
        for _ in range(n if win is not None else 0):
            for t in (QKeyEvent.KeyPress, QKeyEvent.KeyRelease):
                QCoreApplication.sendEvent(win, QKeyEvent(t, Qt.Key_Backspace, Qt.NoModifier))

    def _svuota(self):
        from PySide6.QtCore import QCoreApplication, Qt
        from PySide6.QtGui import QGuiApplication, QKeyEvent
        win = QGuiApplication.focusWindow()
        for code, mod in ((Qt.Key_A, Qt.ControlModifier), (Qt.Key_Backspace, Qt.NoModifier)):
            for t in (QKeyEvent.KeyPress, QKeyEvent.KeyRelease):
                if win is not None:                  # subito, non in coda: può seguire del testo
                    QCoreApplication.sendEvent(win, QKeyEvent(t, code, mod))

    # ---------------- Widevine: si installa da qui, con un sì
    @Slot()
    def installaWidevine(self):
        def run():
            self.widevineStato.emit("scarico", "")
            try:
                install_widevine(lambda m: None)
                self.widevineStato.emit("pronto", "")
            except Exception as e:
                self.log("widevine: %s" % e)
                self.widevineStato.emit("errore", trad("Non riesco a scaricarlo: controlla la connessione e riprova"))
        self._bg(run)

    @Slot()
    def riapri(self):
        """Il motore web legge Widevine solo all'avvio: Mocha TV si chiude e si riapre da sola."""
        from PySide6.QtCore import QCoreApplication
        launch("sh", "-c", "sleep 1; exec \"$0\" \"$1\" tv", sys.executable, os.path.join(core.HERE, "mt.py"))
        QCoreApplication.quit()

    # ---------------- tastiera a schermo: scrive nel campo che ha il fuoco, qui o dentro un sito
    @staticmethod
    def _campo():
        """L'oggetto col fuoco, se è un campo dove si scrive."""
        from PySide6.QtCore import QCoreApplication, Qt
        from PySide6.QtGui import QGuiApplication, QInputMethodQueryEvent
        o = QGuiApplication.focusObject()
        if o is None:
            return None
        q = QInputMethodQueryEvent(Qt.ImEnabled)
        QCoreApplication.sendEvent(o, q)
        return o if q.value(Qt.ImEnabled) else None

    @Slot(result=bool)
    def inCampo(self):
        return self._campo() is not None

    @Slot(result=float)
    def campoFondo(self):
        """Bordo basso del cursore di scrittura, in punti della finestra (NaN se non si sa): serve a non coprire il campo."""
        from PySide6.QtCore import QCoreApplication, QPointF, Qt
        from PySide6.QtGui import QInputMethodQueryEvent
        o = self._campo()
        if o is None or not hasattr(o, "mapToScene"):
            return float("nan")
        q = QInputMethodQueryEvent(Qt.ImCursorRectangle)
        QCoreApplication.sendEvent(o, q)
        r = q.value(Qt.ImCursorRectangle)
        if r is None or r.height() <= 0:
            return float("nan")
        return float(o.mapToScene(QPointF(r.x(), r.y() + r.height())).y())

    ATTESA_CAMPO = 4.0        # secondi: una lente che si allarga o la pagina di accesso che si carica

    def _aspetta_campo(self, pad, nuovo=False):
        """Dopo A o un clic del puntatore: appena c'è un campo col fuoco, apre la tastiera.
        nuovo=True (dopo Invio): il campo di adesso non conta, serve che prima perda il fuoco.
        Si ferma al tasto successivo (self._giro cambia) o quando il tempo è finito."""
        from PySide6.QtCore import QTimer
        self._giro += 1
        giro, fine, libero = self._giro, time.time() + self.ATTESA_CAMPO * (2 if nuovo else 1), not nuovo

        def guarda():
            nonlocal libero
            if giro != self._giro or self._tastiera:
                return
            campo = self._campo() is not None
            libero = libero or not campo
            if campo and libero:
                self.apriTastiera.emit(pad)
            elif time.time() < fine:
                QTimer.singleShot(150, guarda)
        QTimer.singleShot(50 if nuovo else 350, guarda)      # non subito: il campo di prima può avere ancora il fuoco

    @Slot(str)
    def dopoInvio(self, pad):
        """Accessi in due passi: mandata l'email, la tastiera si riapre da sola sulla password."""
        self._aspetta_campo(pad, nuovo=True)

    def _suggerisci(self, pad):
        """Dopo uno spostamento: se la selezione si è fermata su un campo, dice con quale tasto si scrive."""
        from PySide6.QtCore import QTimer
        giro = self._giro
        QTimer.singleShot(150, lambda: self.campoPronto.emit(self._campo() is not None, pad)
                          if giro == self._giro and not self._tastiera else None)

    @Slot(str)
    def scrivi(self, testo):
        from PySide6.QtCore import QCoreApplication
        from PySide6.QtGui import QInputMethodEvent
        o = self._campo()
        if o is not None and testo:
            e = QInputMethodEvent()
            e.setCommitString(testo)
            QCoreApplication.sendEvent(o, e)

    @Slot()
    def incolla(self):
        try:
            t = subprocess.run(["wl-paste", "-n", "-t", "text"], capture_output=True, text=True, timeout=2).stdout
        except (OSError, subprocess.TimeoutExpired):        # il programma da cui hai copiato non risponde
            return
        self.scrivi(t.strip().split("\n")[0][:500])

    @staticmethod
    def _manda(code, win):
        from PySide6.QtCore import QCoreApplication, Qt
        from PySide6.QtGui import QKeyEvent
        for t in (QKeyEvent.KeyPress, QKeyEvent.KeyRelease):
            QCoreApplication.postEvent(win, QKeyEvent(t, code, Qt.NoModifier))

    @Slot(str)
    def tasto(self, nome):
        from PySide6.QtCore import QCoreApplication, Qt
        from PySide6.QtGui import QGuiApplication, QKeyEvent
        win = QGuiApplication.focusWindow()
        code = {"cancella": Qt.Key_Backspace, "invio": Qt.Key_Return, "sinistra": Qt.Key_Left, "destra": Qt.Key_Right}[nome]
        if win is not None:
            for t in (QKeyEvent.KeyPress, QKeyEvent.KeyRelease):
                QCoreApplication.postEvent(win, QKeyEvent(t, code, Qt.NoModifier, "\r" if nome == "invio" else ""))

    # ---------------- puntatore con la levetta destra
    @Slot(float, float, str)
    def mouse(self, x, y, cosa):
        from PySide6.QtCore import QCoreApplication, QPoint, QPointF, Qt
        from PySide6.QtGui import QGuiApplication, QMouseEvent, QWheelEvent
        win = QGuiApplication.focusWindow()
        if win is None:
            return
        p = QPointF(x, y)
        g = QPointF(win.mapToGlobal(p.toPoint()))
        if cosa == "clic":
            for t, premuti in ((QMouseEvent.MouseButtonPress, Qt.LeftButton), (QMouseEvent.MouseButtonRelease, Qt.NoButton)):
                QCoreApplication.postEvent(win, QMouseEvent(t, p, g, Qt.LeftButton, premuti, Qt.NoModifier))
        elif cosa in ("su", "giu"):
            d = 40 if cosa == "su" else -40
            QCoreApplication.postEvent(win, QWheelEvent(p, g, QPoint(0, d), QPoint(0, d), Qt.NoButton, Qt.NoModifier,
                                                        Qt.NoScrollPhase, False))
        else:
            QCoreApplication.postEvent(win, QMouseEvent(QMouseEvent.MouseMove, p, g, Qt.NoButton, Qt.NoButton, Qt.NoModifier))

    # ---------------- piattaforme aggiunte da te con un link
    @Property("QVariantList", notify=recentChanged)
    def piattaforme(self):
        return piattaforme.elenco()

    @Slot(str)
    def analizzaLink(self, link):
        def run():
            try:
                self.linkAnalizzato.emit(link, piattaforme.analizza(link), "")
            except Exception as e:
                self.linkAnalizzato.emit(link, {}, str(e) if isinstance(e, ValueError) else trad("Non riesco a leggere questo link"))
        self._bg(run)

    @Slot("QVariant", str)
    def aggiungiPiattaforma(self, item, nome):
        piattaforme.salva(item, nome)
        self.recentChanged.emit()

    @Slot(str)
    def rimuoviPiattaforma(self, ident):
        piattaforme.rimuovi(ident)
        self.recentChanged.emit()

    # ---------------- cerca film e serie (TMDB): dove guardarli sui servizi legali
    @Property(bool, notify=keyChanged)
    def hasKey(self):
        return bool(catalogo.read_key())

    @Property(str, constant=True)
    def keySignup(self):
        return catalogo.SIGNUP

    def _bg(self, fn):
        threading.Thread(target=fn, daemon=True).start()

    @staticmethod
    def _errore(e):
        if isinstance(e, PermissionError):
            return trad("La chiave TMDB non funziona più: inseriscine una nuova")
        return trad("Non riesco a raggiungere TMDB: controlla la connessione")

    @Slot(str)
    def cerca(self, testo):
        def run():
            try:
                self.trovati.emit(testo, catalogo.cerca(testo), "")
            except Exception as e:
                self.trovati.emit(testo, [], self._errore(e))
        self._bg(run)

    @Slot(str, int, str)
    def dove(self, kind, ident, titolo):
        def run():
            try:
                self.doveTrovato.emit(ident, catalogo.dove(kind, ident, titolo, piattaforme.elenco()), "")
            except Exception as e:
                self.doveTrovato.emit(ident, [], self._errore(e))
        self._bg(run)

    @Slot(str)
    def salvaChiave(self, key):
        key = key.strip()
        if not catalogo.valid_shape(key):
            self.chiaveProvata.emit(False, trad("Non sembra una chiave TMDB: copia la «Chiave API» o il «Token di lettura»"))
            return

        def run():
            if catalogo.check_key(key):
                catalogo.save_key(key)
                self.keyChanged.emit()
                self.chiaveProvata.emit(True, trad("Chiave salvata"))
            else:
                self.chiaveProvata.emit(False, trad("TMDB non accetta questa chiave"))
        self._bg(run)

    @Slot(str)
    def copia(self, testo):
        # wl-copy resta in sottofondo finché non si copia altro: mai aspettarlo, o Mocha TV si ferma con lui
        launch("wl-copy", "--", testo)

    @Slot(str, result="QVariant")
    def servizioWeb(self, url):
        """Il servizio di Mocha TV (Netflix, RaiPlay...) a cui appartiene un indirizzo, con le sue impostazioni."""
        for s in self.streaming():
            if baseDomainPy(s["id"]) == baseDomainPy(url):
                return dict(s, id=url)
        return {"id": url, "name": "", "embed": True, "zoom": 1.25}

    def __init__(self):
        super().__init__()
        gs = steamlib.games()
        gs = [g for g in gs if g["installed"]] + [g for g in gs if not g["installed"]]
        self._games = [{"id": str(g["appid"]), "name": g["name"], "cover": g["cover"], "hero": g["hero"],
                        "sub": trad("Da installare") if not g["installed"] else trad("Gioco")} for g in gs[:40]]
        self._videos = videos()
        self._widevine = widevine_path()
        self._recent = core.load_json(RECENT, [])
        self._external = ""
        self.ff = None
        self.pads = Pads()
        self.pads.key.connect(self.pad_key)
        self.pads.stick.connect(self.pad_stick)
        self._tastiera = self._punta = False
        self._casa = True
        self._giro = 0                              # cresce a ogni tasto: chi aspettava un campo smette
        self._filo, self._tel_titolo, self._tel_ultimo = None, "Mocha TV", None

    # movimento VERO del puntatore dentro Mocha TV: i lettori (Netflix...) mostrano la barra dei pulsanti
    # solo per un movimento reale del mouse, non per quelli simulati dalla pagina
    @Slot(float, float)
    def nudge(self, x, y):
        from PySide6.QtCore import QCoreApplication, QPointF, Qt
        from PySide6.QtGui import QGuiApplication, QMouseEvent
        win = QGuiApplication.focusWindow()
        if win is None:
            return
        self._nudge = -getattr(self, "_nudge", 2)          # ogni volta 2 px di qua o di là: deve sembrare un movimento
        p = QPointF(x + self._nudge, y)
        QCoreApplication.postEvent(win, QMouseEvent(QMouseEvent.MouseMove, p, win.mapToGlobal(p), Qt.NoButton, Qt.NoButton, Qt.NoModifier))

    @Slot(str)
    def log(self, msg):
        print("tv:", msg, file=sys.stderr, flush=True)
        try:                                     # registro breve per capire i siti che non collaborano
            d = os.path.join(core.HOME, ".cache/mochaglass-tv"); os.makedirs(d, exist_ok=True)
            f = os.path.join(d, "navigazione.log")
            if os.path.exists(f) and os.path.getsize(f) > 200000:
                os.replace(f, f + ".1")
            with open(f, "a") as fh:
                fh.write(time.strftime("%H:%M:%S ") + msg[:2000] + "\n")
        except OSError:
            pass

    # tasti del controller: arrivano alla finestra che ha il fuoco (solo se e' Mocha TV)
    @Property(bool)
    def tastieraAperta(self):
        return self._tastiera

    @tastieraAperta.setter
    def tastieraAperta(self, v):
        self._tastiera = v

    @Property(bool)
    def puntatoreAttivo(self):
        return self._punta

    @puntatoreAttivo.setter
    def puntatoreAttivo(self, v):
        self._punta = v

    @Slot(float, float)
    def pad_stick(self, x, y):
        from PySide6.QtGui import QGuiApplication
        if QGuiApplication.focusWindow() is not None:
            self.puntatore.emit(x, y)

    @Slot(bool)
    def schermataPrincipale(self, si):
        """Davanti c'è la schermata principale, non un sito, un video o un'altra pagina."""
        self._casa = si

    @Slot(str, int, str)
    def pad_key(self, name, button=0, pad=""):
        from PySide6.QtCore import QCoreApplication, Qt
        from PySide6.QtGui import QGuiApplication, QKeyEvent
        if not hasattr(self, "_dedupe"):
            self._dedupe = Dedupe()
            QCoreApplication.instance().installEventFilter(self._dedupe)
        if name == "Home" and self._external:      # tasto Guida: chiude la finestra TV di Firefox e torna qui
            self.closeExternal()
            return
        win = QGuiApplication.focusWindow()
        if win is None:                            # Mocha TV non e' davanti: i tasti non sono per noi
            return
        self._giro += 1
        if self._tastiera and name != "Home":
            self.padTastiera.emit(PAD_EXTRA.get(button, name) if button in (307, 308, 310, 311, 315) else name)
            return
        if name not in ("Up", "Down", "Left", "Right"):       # con le frecce lo decide _suggerisci, senza lampeggiare
            self.campoPronto.emit(False, pad)
        if self._punta:
            if name in ("Return", "Click"):
                self.puntatoreClic.emit()
                if pad != "telefono":               # il clic può essere caduto su un campo
                    self._aspetta_campo(pad)
                return
            self.puntatoreVia.emit()
        if name in ("Return", "Click"):
            self.premutoOk.emit()
        campo = self._campo() is not None
        if campo and button == 315:                 # Start in un campo: conferma quello che c'è scritto
            self.tasto("invio")
            return
        if name == "Return" and campo:
            if pad != "telefono":                   # col telefono in mano la tastiera è già lì
                self.apriTastiera.emit(pad)
            return
        if name == "Return" and pad != "telefono":                        # A ha portato in un campo (es. «Cerca»): la tastiera si apre da sola
            self._aspetta_campo(pad)
        elif name in ("Up", "Down", "Left", "Right") and pad != "telefono":
            self._suggerisci(pad)
        if button == 308:                            # Y: video a tutto schermo (lo fa tvnav.js), o si esce
            self._manda(Qt.Key_F9, win)
            return
        if button == 307 and self._casa:            # X (o △) nella schermata principale: toglie una piattaforma aggiunta da te; altrove resta «indietro»
            self.togliScelta.emit(pad)
            return
        if name in PAD_EXTRA.values():              # fuori dalla tastiera non fanno niente
            return
        code = {"Return": Qt.Key_Return, "Back": Qt.Key_Escape, "Home": Qt.Key_Home, "Space": Qt.Key_Space,
                "Up": Qt.Key_Up, "Down": Qt.Key_Down, "Left": Qt.Key_Left, "Right": Qt.Key_Right}[name]
        if self._dedupe.recent_real(code):          # Steam ha appena mandato lo stesso tasto: basta quello
            return
        self._dedupe.pad_sent(code)
        for t in (QKeyEvent.KeyPress, QKeyEvent.KeyRelease):
            QCoreApplication.postEvent(win, QKeyEvent(t, code, Qt.NoModifier))

    def _rows(self):
        rows = []
        if self._games:
            rows.append({"key": "giochi", "title": trad("Giochi"), "items": self._games})
        rows.append({"key": "web", "title": trad("Guarda"), "items": [
            {"id": "cerca", "name": trad("Cerca un film o una serie"), "sub": trad("Ti dico dove guardarlo"), "tint": "#f9e2af",
             "cerca": True}] + self.streaming() + [
            {"id": "aggiungi", "name": trad("Aggiungi o togli piattaforme") if piattaforme.elenco() else trad("Aggiungi una piattaforma"),
             "sub": trad("Basta il link: anche il tuo server di casa"),
             "tint": "#a6adc8", "aggiungi": True}]})
        if self._videos:
            rows.append({"key": "video", "title": trad("I tuoi video"), "items": self._videos})
        rows.append({"key": "sistema", "title": "Mocha", "items": [
            {"id": "telefono", "name": trad("Usa il telefono"), "sub": trad("Telecomando e tastiera, senza app"), "tint": "#b4befe", "telefono": True},
            {"id": "bigpicture", "name": trad("Steam a tutto schermo"), "sub": "Big Picture", "tint": "#a6e3a1"},
            {"id": "gioco", "name": trad("Modalità gioco"), "sub": trad("Niente notifiche, massime prestazioni"), "tint": "#f9e2af"},
            {"id": "musica", "name": trad("Musica"), "sub": trad("Pausa / riprendi"), "tint": "#fab387"},
            {"id": "volume", "name": trad("Volume"), "sub": "Mixer", "tint": "#89dceb"},
            {"id": "spegni", "name": trad("Spegni"), "sub": trad("Spegni o riavvia"), "tint": "#f38ba8"},
        ]})
        return rows

    def streaming(self):
        out = []
        for s in STREAMING + piattaforme.elenco():
            s = dict(s)
            s["embed"] = not s.get("drm") or bool(self._widevine)
            if not s["embed"]:
                s["sub"] += trad(" · da attivare")
            out.append(s)
        return out

    @Property("QVariantList", notify=recentChanged)
    def rows(self):
        rows = self._rows()
        by = {(r["key"], it["id"]): it for r in rows for it in r["items"]}
        recent = [dict(by[(r["row"], r["id"])], row=r["row"]) for r in self._recent if (r["row"], r["id"]) in by]
        if recent:
            rows.insert(0, {"key": "recenti", "title": trad("Recenti"), "items": recent})
        return rows

    @Property(bool, constant=True)
    def widevine(self):
        return bool(self._widevine)

    @Property(str, notify=externalChanged)
    def external(self):
        """Nome del servizio aperto nella finestra TV di Firefox ("" se nessuno)."""
        return self._external

    @Slot(str, "QVariant")
    def remember(self, row, item):
        self._recent = remember(self._recent, row, item)
        core.save_json(RECENT, self._recent)

    @Slot(str, str)
    def open(self, row, ident):
        mt = os.path.join(core.HOME, ".local/share/mochaglass-tools/mt.py")
        if row == "giochi":
            launch("xdg-open", "steam://rungameid/" + ident)
        elif row == "web":
            self.firefox_tv(ident)
        elif row == "video":
            launch("xdg-open", ident)
        elif ident == "bigpicture":
            launch("xdg-open", "steam://open/bigpicture")
        elif ident == "gioco":
            launch(sys.executable, os.path.join(core.HOME, ".local/share/mochaglass-modes/modes.py"), "toggle", "gioco")
        elif ident == "musica":
            launch("playerctl", "play-pause")
        elif ident == "volume":
            launch(sys.executable, mt, "audio")
        elif ident == "spegni":
            launch("busctl", "--user", "call", "org.kde.LogoutPrompt", "/LogoutPrompt", "org.kde.LogoutPrompt", "promptAll")

    # finestra TV di Firefox (solo per i siti con DRM finche' Widevine non c'e')
    def firefox_tv(self, url):
        """Firefox con un profilo tutto suo, in modalità kiosk: sembra un'app della TV. Quando si chiude
        (Alt+F4, o Home / tasto Guida del controller da Mocha TV) si torna a Mocha TV."""
        self.closeExternal()
        os.makedirs(FF_PROFILE, exist_ok=True)
        with open(os.path.join(FF_PROFILE, "user.js"), "w") as fh:
            for k, v in FF_PREFS.items():
                fh.write("user_pref(%s, %s);\n" % (json.dumps(k), json.dumps(v)))
        self.ff = subprocess.Popen(["firefox", "--new-instance", "--profile", FF_PROFILE, "--kiosk", url],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        self._external = next((s["name"] for s in STREAMING if s["id"] == url), trad("il sito"))
        self.externalChanged.emit()
        from PySide6.QtCore import QTimer
        self.watch = QTimer(self)
        self.watch.timeout.connect(self._check_external)
        self.watch.start(700)

    def _check_external(self):
        if self.ff and self.ff.poll() is None:
            return
        self.watch.stop()
        self.ff = None
        self._external = ""
        self.externalChanged.emit()          # il QML torna in primo piano

    @Slot()
    def closeExternal(self):
        if self.ff and self.ff.poll() is None:
            self.ff.terminate()
            try:
                self.ff.wait(5)
            except subprocess.TimeoutExpired:
                self.ff.kill()


# ------------------------------------------------------------------ apertura automatica col controller
AUTO_OFF = os.path.join(core.CONF, "tv-controller-spento")     # se esiste: non si apre da sola


def physical_pads(proc_devices):
    """Controller veri (USB o Bluetooth) -> {chiave: nome}. Esclusi quelli virtuali (Steam, iPhone, ...)."""
    out = {}
    for block in proc_devices.strip().split("\n\n"):
        if not re.search(r"H: Handlers=.*\bjs\d+", block):
            continue
        bus = re.search(r"I: Bus=(\w+)", block)
        name = (re.search(r'N: Name="([^"]*)"', block) or [None, "?"])[1]
        if not bus or bus.group(1) not in ("0003", "0005"):          # 0003 USB, 0005 Bluetooth
            continue
        if re.search(r"steam|virtual|iphone|mocha|uinput", name, re.I):
            continue
        uniq = (re.search(r"U: Uniq=(\S*)", block) or [None, ""])[1]
        sysfs = (re.search(r"S: Sysfs=(\S*)", block) or [None, ""])[1]
        out[uniq or sysfs] = name
    return out


def busy():
    """Meglio non aprire Mocha TV: e' gia' aperta, gira un gioco, Steam a tutto schermo o schermo bloccato."""
    run = lambda *a: subprocess.run(list(a), capture_output=True, text=True)
    if run("pgrep", "-f", r"mt\.py tv$").returncode == 0:                 # Mocha TV gia' aperta
        return True
    if run("pgrep", "-f", "SteamLaunch|gamepadui|steam -bigpicture|steam -gamepadui").returncode == 0:
        return True
    locked = run("qdbus-qt6", "org.freedesktop.ScreenSaver", "/ScreenSaver", "org.freedesktop.ScreenSaver.GetActive").stdout.strip()
    return locked == "true"


def watch_controllers():
    """Servizio: quando si collega (o si accende) un controller, apre Mocha TV."""
    seen = None
    while True:
        try:
            now = physical_pads(open("/proc/bus/input/devices").read())
        except OSError:
            now = {}
        if seen is not None:
            new = [n for k, n in now.items() if k not in seen]
            if new and not os.path.exists(AUTO_OFF) and not busy():
                print("tv: controller collegato (%s): apro Mocha TV" % new[0], file=sys.stderr, flush=True)
                subprocess.Popen([sys.executable, os.path.join(core.HERE, "mt.py"), "tv"], start_new_session=True,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        seen = now
        time.sleep(2)


def main(cmd, args):
    if args and args[0] == "controller":
        if args[1:] in (["spento"], ["acceso"]):
            if args[1] == "spento":
                os.makedirs(os.path.dirname(AUTO_OFF), exist_ok=True)
                open(AUTO_OFF, "w").close()
            elif os.path.exists(AUTO_OFF):
                os.remove(AUTO_OFF)
            print("Mocha TV col controller:", args[1])
            return 0
        watch_controllers()
        return 0
    if args and args[0] in ("widevine", "stato"):
        if args[0] == "stato":
            p = widevine_path()
            print("Widevine:", p or trad("non installato"))
            return 0
        try:
            install_widevine()
            return 0
        except Exception as e:
            print("Widevine non installato:", e, file=sys.stderr)
            return 1
    p = widevine_path()
    if p:   # il motore web di Qt usa lo stesso modulo di Chrome: basta dirgli dov'e'
        flags = os.environ.get("QTWEBENGINE_CHROMIUM_FLAGS", "")
        os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = (flags + " --widevine-path=" + p).strip()
    return core.run("Tv", Api(), web=True, props={
        "tvDataDir": os.path.join(core.HOME, ".local/share/mochaglass-tv"),
        "tvCacheDir": os.path.join(core.HOME, ".cache/mochaglass-tv")})
