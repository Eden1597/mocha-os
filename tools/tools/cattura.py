"""Cattura: foto, video, testo, pagina intera, colore o una domanda su quello che c'è sullo schermo.

  mt.py cattura                     le sei scelte (Invio ripete l'ultima)
  mt.py cattura foto|testo|colore   subito, senza passare dalle scelte

Le foto restano in Immagini, Schermate. Dopo lo scatto la finestra torna e chiede cosa farne.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time

import core
from tools import colorpick
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

SCELTE = ("foto", "video", "testo", "pagina", "colore", "chiedi")
PARTI = ("zona", "finestra", "schermo")
FILE = os.path.join(core.STATE, "cattura.json")
MT = [sys.executable, os.path.join(core.HERE, "mt.py")]
SPARISCI = 0.45                 # quanto aspetta che la finestra sia sparita davvero, per non finire nella foto


def ricordi(d=None):
    """Ultima scelta e ultima parte di schermo, anche se il file è rovinato."""
    d = core.load_json(FILE, {}) if d is None else d
    d = d if isinstance(d, dict) else {}
    return {"scelta": d.get("scelta") if d.get("scelta") in SCELTE else "foto", "parte": d.get("parte") if d.get("parte") in PARTI else "zona"}


def comando_foto(parte, dest):
    return ["spectacle", {"zona": "-r", "finestra": "-a", "schermo": "-m"}[parte], "-b", "-n", "-o", dest]


def comando_video(parte):
    return ["spectacle", "-R", {"zona": "r", "finestra": "w", "schermo": "s"}[parte]]


def nuovo_nome(cartella, ora=None):
    """Un nome libero: due foto nello stesso secondo non si sovrascrivono."""
    base = os.path.join(cartella, trad("Schermata") + time.strftime(" %Y-%m-%d %H.%M.%S", time.localtime(ora)))
    p, n = base + ".png", 2
    while os.path.exists(p):
        p, n = "%s (%d).png" % (base, n), n + 1
    return p


def telefono(s):
    """A chi si può mandare la foto: {id, nome}, o {} se nessun telefono è pronto. Con più telefoni va al primo che apre Mocha."""
    d = [x for x in s.get("dispositivi") or [] if not x.get("fermo")]
    if not (d and s.get("attivo") and s.get("qui") and s.get("porta")):
        return {}
    return {"id": d[0]["id"], "nome": d[0]["nome"]} if len(d) == 1 else {"id": "", "nome": ""}


SCELGO = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "mocha-scelgo-zona")     # l'isola lo guarda e si scosta


def scatta(parte, dest):
    """-> True se la foto c'è; False se hai premuto Esc."""
    if parte == "zona":                     # l'isola coprirebbe gli strumenti per disegnare
        with open(SCELGO, "w") as fh:
            fh.write(str(os.getpid()))
    try:
        subprocess.run(comando_foto(parte, dest), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=300)
    finally:
        if parte == "zona" and os.path.exists(SCELGO):
            os.remove(SCELGO)
    return os.path.exists(dest) and os.path.getsize(dest) > 0


def main(cmd, args):
    from PySide6.QtCore import QObject, Signal, Slot
    from PySide6.QtGui import QGuiApplication, QImage
    subito = args[0] if args and args[0] in SCELTE else ""

    class Api(QObject):
        esito = Signal("QVariantMap")           # {cosa, …}; cosa vuota: annullato
        detto = Signal(str, bool)
        pronto = Signal("QVariantMap")          # il telefono a cui si può mandare

        def __init__(self):
            super().__init__()
            self.file, self.tel = "", {}

        def _avvia(self, *c):
            subprocess.Popen(list(c), start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        @Slot(result="QVariantMap")
        def inizio(self):
            return dict(ricordi(), subito=subito)

        @Slot(bool)
        def resta(self, si):
            """Mentre scegli la zona la finestra è nascosta: il programma non deve chiudersi per questo."""
            QGuiApplication.setQuitOnLastWindowClosed(not si)

        @Slot(str, str)
        def fai(self, scelta, parte):
            if scelta not in SCELTE or parte not in PARTI:
                return
            core.save_json(FILE, {"scelta": scelta, "parte": parte})

            def giro():
                time.sleep(SPARISCI)
                try:
                    self.esito.emit(getattr(self, "_" + scelta)(parte) or {"cosa": ""})
                except (OSError, subprocess.SubprocessError) as e:
                    print("cattura:", type(e).__name__, file=sys.stderr)
                    self.esito.emit({"cosa": "male", "frase": trad("Lo strumento che cattura lo schermo non risponde.")})
            threading.Thread(target=giro, daemon=True).start()

        def _foto(self, parte):
            from tools import lunga
            d = lunga.cartella()
            os.makedirs(d, exist_ok=True)
            f = nuovo_nome(d)
            if not scatta(parte, f):
                return None
            self.file = f
            i = QImage(f)

            def cerca():
                from tools import ponte
                self.tel = telefono(ponte.chiedi_stato())
                self.pronto.emit(self.tel)
            threading.Thread(target=cerca, daemon=True).start()
            return {"cosa": "foto", "file": f, "w": i.width(), "h": i.height()}

        def _video(self, parte):
            self._avvia(*comando_video(parte))
            return {"cosa": "via"}

        def _pagina(self, _parte):
            self._avvia(*MT, "cattura-lunga")
            return {"cosa": "via"}

        def _chiedi(self, _parte):
            self._avvia(*MT, "lens")
            return {"cosa": "via"}

        def _testo(self, _parte):
            if not shutil.which("tesseract"):
                return {"cosa": "male", "frase": trad("Per leggere il testo serve Tesseract. Lo trovi in Mocha Store.")}
            from tools import island
            with tempfile.TemporaryDirectory(prefix="mocha-testo-", dir=os.environ.get("XDG_RUNTIME_DIR")) as d:
                f = os.path.join(d, "zona.png")
                if not scatta("zona", f):
                    return None
                t = island.leggi_testo(f)
            if t:
                subprocess.run(["wl-copy"], input=t, text=True, timeout=10)
            return {"cosa": "testo", "testo": t}

        def _colore(self, _parte):
            c = colorpick.scegli()
            if not c:
                return None
            subprocess.run(["wl-copy", c["hex"]], timeout=10)
            return dict(c, cosa="colore", ultimi=colorpick.ricorda(c["hex"]))

        @Slot(str)
        def copia(self, testo):
            QGuiApplication.clipboard().setText(testo)
            self.detto.emit(trad("Copiato"), True)

        @Slot(str)
        def poi(self, cosa):
            """Il passo dopo la foto."""
            if not os.path.exists(self.file):
                self.detto.emit(trad("La foto non c'è più"), False)
            elif cosa == "copia":
                QGuiApplication.clipboard().setImage(QImage(self.file))
                self.detto.emit(trad("Foto copiata"), True)
            elif cosa == "disegna":
                self._avvia("spectacle", "-E", self.file)
            elif cosa == "cartella":
                self._avvia("dolphin", "--select", self.file)
            elif cosa == "telefono":
                def manda():
                    from tools import ponte
                    male = ponte.ordina({"op": "offri", "file": [self.file], "a": self.tel.get("id", "")})
                    self.detto.emit(trad("Il telefono non risponde") if male else trad("Pronta: apri Mocha sul telefono"), not male)
                threading.Thread(target=manda, daemon=True).start()

    return core.run("Cattura", Api(), da_sola=bool(subito))       # col tasto Stamp non si tocca quello che stai facendo in «Strumenti»
