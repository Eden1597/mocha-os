"""Il passaggio da un tema all'altro: una pillola «sto preparando» e, a lavoro finito, la lama di luce che scopre
il desktop nuovo. La lancia temi.py e la guida da stdin, una riga alla volta:

  di TESTO        cambia la scritta della pillola
  copri           fotografa gli schermi e li copre con la foto: dietro si puo' cambiare tutto. Risponde «coperto»
                  o «scoperto» se la foto non riesce (allora il cambio si vede, ma si fa lo stesso)
  svela #COLORE   la lama di luce porta via la foto. Risponde «finito» ed esce

Non puo' restare sullo schermo: se temi.py finisce o si ferma, se la copertura dura piu' di COPRE secondi
o la pillola piu' di ATTESA, si apre da sola.
"""
import os
import sys
import tempfile
import threading
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

COPRE, ATTESA = 25, 120


def ritagli(schermi, larga):
    """Rettangolo di ogni schermo nella foto di tutti (pixel). schermi: [(x, y, w, h)] in punti."""
    x0, y0 = min(s[0] for s in schermi), min(s[1] for s in schermi)
    k = larga / (max(s[0] + s[2] for s in schermi) - x0)
    return [tuple(round(v * k) for v in (x - x0, y - y0, w, h)) for x, y, w, h in schermi]


def main(cmd, args):
    from PySide6.QtCore import QObject, QProcess, QTimer, Signal, Slot
    from PySide6.QtGui import QGuiApplication, QImage
    import core
    d = tempfile.TemporaryDirectory(prefix="mocha-cambio-", dir=os.environ.get("XDG_RUNTIME_DIR"))

    class Api(QObject):
        testo = Signal(str)
        copri = Signal("QStringList")
        svela = Signal(str)
        chiudi = Signal()
        _riga = Signal(str)

        def __init__(self):
            super().__init__()
            self.coperto, self.andato = False, False
            self._riga.connect(self.riga)
            QTimer.singleShot(ATTESA * 1000, self.basta)
            threading.Thread(target=self.ascolta, daemon=True).start()

        def ascolta(self):
            for r in sys.stdin:
                self._riga.emit(r.strip())
            self._riga.emit("fine")

        def dillo(self, x):
            try:
                print(x, flush=True)
            except OSError:
                pass

        def riga(self, r):
            c, _, resto = r.partition(" ")
            if c == "di":
                self.testo.emit(resto)
            elif c == "copri" and not self.coperto:
                self.foto()
            elif c == "svela":
                self.apri(resto)
            elif c == "fine":
                self.basta()

        def foto(self):
            self.f = os.path.join(d.name, "tutti.png")
            self.p = QProcess(self)
            self.p.finished.connect(self.scattata)
            self.p.errorOccurred.connect(lambda _: self.dillo("scoperto"))
            self.p.start("spectacle", ["-f", "-b", "-n", "-o", self.f])

        def scattata(self, *_):
            foto = QImage(self.f)
            if self.andato or foto.isNull():
                self.dillo("scoperto")
                return
            nomi = []
            geo = [s.geometry().getRect() for s in QGuiApplication.screens()]
            for i, r in enumerate(ritagli(geo, foto.width())):
                n = os.path.join(d.name, "%d.bmp" % i)
                foto.copy(*r).save(n)
                nomi.append("file://" + n)
            os.remove(self.f)
            self.coperto = True
            QTimer.singleShot(COPRE * 1000, self.basta)
            self.copri.emit(nomi)

        @Slot(int, result=QObject)
        def schermo(self, i):                             # stesso ordine di Qt.application.screens
            return QGuiApplication.screens()[i]

        @Slot()
        def pronta(self):                                 # le finestre con la foto sono disegnate su tutti gli schermi
            d.cleanup()
            self.dillo("coperto")

        @Slot()
        def finita(self):
            self.dillo("finito")
            QGuiApplication.quit()

        def apri(self, colore=""):
            if not self.andato:
                self.andato = True
                self.svela.emit(colore) if self.coperto else self.chiudi.emit()

        def basta(self):
            self.apri()
            QTimer.singleShot(4000, QGuiApplication.quit)     # anche se l'animazione non partisse

    api = Api()
    try:
        return core.run("Cambio", api, layer=True, props={"primaScritta": " ".join(args) or trad("Preparo il tema…"),
                                                              "rallenta": float(os.environ.get("RALLENTA", 1))})
    finally:
        d.cleanup()
