"""Sfondo sfocato dietro i vetri di Mocha OS: lo stesso effetto di KWin che usa kitty.

PySide6 non ha KWindowEffects, quindi si chiama KF6WindowSystem direttamente. Se manca, le finestre restano
come prima, solo senza sfocatura (Glass.qml legge `attivo` e in quel caso è più coprente).

Nel QML:  vetri.aggiungi(vetro)     sfoca dietro un Glass, seguendo angoli, movimento e dissolvenza
          vetri.intera(finestra)    sfoca dietro tutta la finestra (Impostazioni, Store, Studio)
"""
import ctypes
import json
import math
import os

from PySide6.QtCore import ClassInfo, Property, QFileSystemWatcher, QObject, QPointF, QRect, QRectF, Slot
from PySide6.QtGui import QColor, QRegion, QWindow
from PySide6.QtQuick import QQuickItem, QQuickWindow
import shiboken6

_f = None
try:
    _f = ctypes.CDLL("libKF6WindowSystem.so.6")._ZN14KWindowEffects16enableBlurBehindEP7QWindowbRK7QRegion
    _f.argtypes = [ctypes.c_void_p, ctypes.c_bool, ctypes.c_void_p]
    _f.restype = None
except (OSError, AttributeError):
    _f = None


def _punta(o):
    return shiboken6.getCppPointer(o)[0]


def arrotonda(x, y, w, h, r):
    """Regione con gli angoli tondi, riga per riga: mai fuori dal vetro, così non spuntano bordi sfocati."""
    x0, y0, x1, y1 = math.ceil(x), math.ceil(y), math.floor(x + w), math.floor(y + h)
    if x1 <= x0 or y1 <= y0:
        return QRegion()
    r = min(r, w / 2, h / 2)
    n = min(math.ceil(r), (y1 - y0) // 2)
    reg = QRegion(QRect(x0, y0 + n, x1 - x0, y1 - y0 - 2 * n))
    for i in range(n):
        d = r - i                       # distanza del bordo esterno della riga dal centro dell'arco
        k = math.ceil(r - math.sqrt(max(0.0, r * r - d * d)))
        if x1 - x0 - 2 * k > 0:
            reg += QRect(x0 + k, y0 + i, x1 - x0 - 2 * k, 1)
            reg += QRect(x0 + k, y1 - 1 - i, x1 - x0 - 2 * k, 1)
    return reg


LUCE = os.path.join(os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state"), "mochaglass-luce")


def leggi_luce(cartella=LUCE):
    """Le luci dello sfondo trovate da luce.py: [(schermo, punto, colore)]. Vuota: nessuna luce, vetri di sempre."""
    try:
        with open(os.path.join(cartella, "luce.json")) as f:
            return [(QRectF(*p["schermo"]), QPointF(*p["luce"]), QColor(p["colore"])) for p in json.load(f)["schermi"]]
    except (OSError, ValueError, KeyError, TypeError):
        return []


def verso_luce(centro, luci):
    """(lume, x, y, colore) per un vetro con quel centro. (x, y) punta alla luce ed e' lungo 1 da 500 pixel in su."""
    for schermo, dove, colore in luci:
        if schermo.contains(centro):
            v = dove - centro
            d = math.hypot(v.x(), v.y())
            k = min(1.0, d / 500) / d if d >= 1 else 0.0
            return max(0.5, min(1.0, 1.15 - d / 2800)), v.x() * k, v.y() * k, colore
    return 0.0, 0.0, 0.0, None


@ClassInfo({"D-Bus Interface": "org.mochaos.Vetri"})
class _Posto(QObject):
    """Dove sta la finestra: lo dice lo script di KWin mochaglass-luce, perche' su Wayland una finestra non lo sa."""
    def __init__(self, vetri):
        super().__init__(vetri)
        self._vetri = vetri

    @Slot(str, int, int, int, int)
    def posto(self, titolo, x, y, w, h):
        self._vetri.posto(titolo, x, y, w, h)


class Vetri(QObject):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._per = {}          # finestra -> {"w": finestra, "v": [vetri], "ultimo": forma già chiesta a KWin, "posto": (x, y)}
        self._luci = []
        self._prima = []        # posti arrivati prima che il vetro si presentasse
        try:
            from PySide6.QtDBus import QDBusConnection
            bus = QDBusConnection.sessionBus()
            self._posto = _Posto(self)
            if not (bus.registerObject("/Vetri", self._posto, QDBusConnection.RegisterOption.ExportAllSlots)
                    and bus.registerService("org.mochaos.Vetri.p%d" % os.getpid())):
                return
            os.makedirs(LUCE, exist_ok=True)
            self._guardia = QFileSystemWatcher([LUCE], self)
            self._guardia.directoryChanged.connect(self._luce_cambiata)
            self._luci = leggi_luce()
        except (ImportError, OSError):
            pass                # senza, i vetri restano quelli di sempre

    def _luce_cambiata(self, *_):
        self._luci = leggi_luce()
        for k in list(self._per):
            self._illumina(k)

    def posto(self, titolo, x, y, w, h):
        adatte = [k for k, s in self._per.items() if shiboken6.isValid(s["w"]) and abs(s["w"].width() - w) < 2 and abs(s["w"].height() - h) < 2]
        if len(adatte) > 1:
            adatte = [k for k in adatte if titolo.startswith(self._per[k]["w"].title())] or adatte
        if not adatte:
            self._prima = self._prima[-7:] + [(titolo, x, y, w, h)]
            return
        self._per[adatte[0]]["posto"] = (x, y)
        self._illumina(adatte[0])

    def _illumina(self, k):
        s = self._per.get(k)
        if not s or not s.get("posto") or not shiboken6.isValid(s["w"]):
            return
        for v in s["v"]:
            if not shiboken6.isValid(v) or v.property("lume") is None:
                continue
            su = v.parentItem()
            while su is not None and su not in s["v"]:
                su = su.parentItem()
            if su is not None:              # un vetro dentro un altro: la luce la prende quello fuori
                continue
            c = v.mapToScene(QPointF(v.width() / 2, v.height() / 2)) + QPointF(*s["posto"])
            lume, x, y, colore = verso_luce(c, self._luci)
            if colore is not None:
                v.setProperty("luceColore", colore)
                v.setProperty("luceX", x); v.setProperty("luceY", y)
            v.setProperty("lume", lume)

    @Property(bool, constant=True)
    def attivo(self):
        return _f is not None

    @Slot(QQuickItem)
    def aggiungi(self, vetro):
        vetro.windowChanged.connect(lambda w, v=vetro: self._mostra(v, w))
        if vetro.window():
            self._mostra(vetro, vetro.window())

    @Slot(QWindow)
    def intera(self, w):
        if _f:
            tutta = QRegion()       # vuota = tutta la finestra; deve restare viva finché dura la chiamata
            _f(_punta(w), True, _punta(tutta))

    def _mostra(self, vetro, w):
        for s in self._per.values():
            if vetro in s["v"]:
                s["v"].remove(vetro)
        if w is None or _f is None:
            return
        k = _punta(w)
        s = self._per.get(k)
        if s is None:
            s = self._per[k] = {"w": w, "v": [], "ultimo": ()}
            w.afterAnimating.connect(lambda k=k: self._aggiorna(k))
            w.destroyed.connect(lambda *_, k=k: self._per.pop(k, None))
        s["v"].append(vetro)
        w.update()
        prima, self._prima = self._prima, []
        for p in prima:
            self.posto(*p)
        self._illumina(k)

    def _aggiorna(self, k):
        s = self._per.get(k)
        if not s or not shiboken6.isValid(s["w"]):
            return
        forme = []
        s["v"] = [v for v in s["v"] if shiboken6.isValid(v)]
        for v in s["v"]:
            o, i, scala = 1.0, v, 1.0
            while i is not None:
                o *= i.opacity(); scala *= i.scale(); i = i.parentItem()
            if not v.isVisible() or o < 0.05 or v.width() < 1:      # da subito: se arriva a metà dissolvenza si vede un lampo di trasparenza
                continue
            a = v.mapToScene(QPointF(0, 0))
            forme.append((round(a.x(), 1), round(a.y(), 1), round(v.width() * scala, 1), round(v.height() * scala, 1),
                          round((v.property("radius") or 0) * scala, 1)))
        forme = tuple(forme)
        if forme == s["ultimo"]:
            return
        s["ultimo"] = forme
        reg = QRegion()
        for f in forme:
            reg += arrotonda(*f)
        _f(_punta(s["w"]), not reg.isEmpty(), _punta(reg))
