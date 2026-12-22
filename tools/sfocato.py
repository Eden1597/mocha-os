"""Sfondo sfocato dietro i vetri di Mocha OS: lo stesso effetto di KWin che usa kitty.

PySide6 non ha KWindowEffects, quindi si chiama KF6WindowSystem direttamente. Se manca, le finestre restano
come prima, solo senza sfocatura (Glass.qml legge `attivo` e in quel caso è più coprente).

Nel QML:  vetri.aggiungi(vetro)     sfoca dietro un Glass, seguendo angoli, movimento e dissolvenza
          vetri.intera(finestra)    sfoca dietro tutta la finestra (Impostazioni, Store, Studio)
"""
import ctypes
import math

from PySide6.QtCore import Property, QObject, QPointF, QRect, QRectF, Slot
from PySide6.QtGui import QRegion, QWindow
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


class Vetri(QObject):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._per = {}          # finestra -> {"w": finestra, "v": [vetri], "ultimo": forma già chiesta a KWin}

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
