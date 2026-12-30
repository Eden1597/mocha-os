"""Prove di «Cattura»: comandi, ricordi, nomi dei file, telefono, colori, e il giro della finestra vera fuori schermo."""
import json
import os
import subprocess
import sys
import tempfile
_PROVE = tempfile.TemporaryDirectory(prefix="mocha-prove-")
import unittest

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
from tools import cattura as C  # noqa: E402
from tools import colorpick  # noqa: E402

# La finestra vera con gli strumenti di KDE sostituiti da comandi finti: sceglie, sparisce, torna col risultato.
GIRO = r"""
import json, os, sys
sys.path.insert(0, sys.argv[1]); cosa = sys.argv[2]
from PySide6.QtCore import QTimer
from PySide6.QtGui import QGuiApplication
import core
from tools import cattura as C, ponte
ponte.chiedi_stato = lambda: {}
def guasto(*e): sys.__excepthook__(*e); os._exit(1)
sys.excepthook = guasto
def prova():
    w = core.run.ospite.win; pagina = core.run.ospite.pagine["cattura"]["item"]      # dentro la finestra «Strumenti»
    prima = w.isVisible()
    pagina.fai(cosa)
    durante = w.isVisible()
    def fine():
        r = pagina.property("r"); r = r.toVariant() if hasattr(r, "toVariant") else r
        print(json.dumps({"prima": prima, "durante": durante, "dopo": w.isVisible(), "r": r}), flush=True); os._exit(0)
    QTimer.singleShot(2500, fine)
class Dopo:
    pass
vero = core.run
def run(*a, **k):
    QTimer.singleShot(800, prova)
    return vero(*a, **k)
from PySide6.QtWidgets import QApplication
app = QApplication([])
core.run = run
C.main("cattura", [])
print(json.dumps({"chiusa": True}), flush=True)
"""


class Logica(unittest.TestCase):
    def test_ricordi(self):
        self.assertEqual(C.ricordi({}), {"scelta": "foto", "parte": "zona"})
        for storto in ([], "x", None and 0, {"scelta": "rm", "parte": 3}):
            self.assertEqual(C.ricordi(storto if storto is not None else {}), {"scelta": "foto", "parte": "zona"})
        self.assertEqual(C.ricordi({"scelta": "colore", "parte": "schermo"}), {"scelta": "colore", "parte": "schermo"})

    def test_comandi(self):
        self.assertEqual(C.comando_foto("zona", "/a b.png"), ["spectacle", "-r", "-b", "-n", "-o", "/a b.png"])
        self.assertEqual([C.comando_video(p)[-1] for p in C.PARTI], ["r", "w", "s"])

    def test_nomi(self):
        d = tempfile.mkdtemp(dir=_PROVE.name)
        a = C.nuovo_nome(d, 0)
        open(a, "w").close()
        b = C.nuovo_nome(d, 0)
        self.assertNotEqual(a, b)
        self.assertTrue(b.endswith(" (2).png"))

    def test_telefono(self):
        s = {"attivo": True, "qui": True, "porta": True, "dispositivi": [{"id": "a", "nome": "iPhone"}, {"id": "b", "nome": "X", "fermo": True}]}
        self.assertEqual(C.telefono(s), {"id": "a", "nome": "iPhone"})
        s["dispositivi"][1]["fermo"] = False
        self.assertEqual(C.telefono(s)["id"], "")
        for k in ("attivo", "qui", "porta"):
            self.assertEqual(C.telefono(dict(s, **{k: False})), {})
        self.assertEqual(C.telefono({}), {})

    def test_colori(self):
        self.assertEqual(colorpick.parse_pick("((4294945147,),)"), (255, 169, 123))
        self.assertEqual(colorpick.parse_pick("(uint32 4294945147,)")[0], 255)
        self.assertEqual(colorpick.formats((255, 0, 0))["hsl"], "hsl(0, 100%, 50%)")
        self.assertEqual(colorpick.remember(["#1", "#2"], "#2"), ["#2", "#1"])


class Finestra(unittest.TestCase):
    def giro(self, cosa, annulla=False):
        d = tempfile.mkdtemp(dir=_PROVE.name)
        os.makedirs(d + "/bin")
        os.makedirs(d + "/run", 0o700)
        finti = {"spectacle": 'echo "$@" >> "$HOME/fatto"\n' + ("" if annulla else 'while [ $# -gt 0 ]; do [ "$1" = -o ] && magick -size 40x30 xc:red "$2"; shift; done\n'),
                 "gdbus": "exit 1\n" if annulla else 'echo "(uint32 4294945147,)"\n', "wl-copy": 'if [ $# -gt 0 ]; then printf %s "$1"; else cat; fi > "$HOME/copiato"\n', "tesseract": 'echo "ciao è"\n',
                 "xdg-user-dir": 'echo "$HOME/Immagini"\n', "python3-finto": ""}
        for n, t in finti.items():
            with open(d + "/bin/" + n, "w") as f:
                f.write("#!/bin/bash\n" + t)
            os.chmod(d + "/bin/" + n, 0o755)
        env = dict({k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY")}, HOME=d, XDG_RUNTIME_DIR=d + "/run", XDG_CONFIG_HOME=d + "/.config",
                   XDG_CACHE_HOME=d + "/.cache", XDG_DATA_HOME=d + "/.local/share", XDG_STATE_HOME=d + "/.local/state", QT_QPA_PLATFORM="offscreen", MT_NOMON="1",
                   PATH=d + "/bin:" + os.environ["PATH"], DBUS_SESSION_BUS_ADDRESS="unix:path=/non/esiste")
        r = subprocess.run([sys.executable, "-c", GIRO, QUI, cosa], env=env, capture_output=True, text=True, timeout=25)
        m = [json.loads(x) for x in r.stdout.splitlines() if x.startswith("{")]
        self.assertTrue(m, r.stderr[-1500:])
        self.assertNotIn("QML:", r.stderr)
        return d, m[0]

    def test_foto(self):
        d, m = self.giro("foto")
        self.assertEqual((m["prima"], m["durante"], m["dopo"], m["r"]["cosa"]), (True, False, True, "foto"))
        self.assertTrue(os.path.exists(m["r"]["file"]))
        self.assertIn(d + "/Immagini/Schermate/", m["r"]["file"])
        self.assertEqual(json.load(open(d + "/.local/state/mochaglass-tools/cattura.json")), {"scelta": "foto", "parte": "zona"})

    def test_annulla(self):
        d, m = self.giro("foto", annulla=True)
        self.assertEqual(m, {"chiusa": True})
        self.assertFalse(os.listdir(d + "/Immagini/Schermate"))
        self.assertEqual(self.giro("colore", annulla=True)[1], {"chiusa": True})

    def test_testo_e_colore(self):
        d, m = self.giro("testo")
        self.assertEqual(m["r"], {"cosa": "testo", "testo": "ciao è"})
        self.assertEqual(open(d + "/copiato").read(), "ciao è")
        self.assertFalse([x for x in os.listdir(d + "/run") if "mocha-testo" in x])        # la foto del testo non resta
        self.assertEqual(self.giro("colore")[1]["r"]["hex"], "#ffa97b")

    def test_video(self):
        d, m = self.giro("video")
        self.assertEqual(m, {"chiusa": True})
        self.assertEqual(open(d + "/fatto").read().split(), ["-R", "r"])


if __name__ == "__main__":
    unittest.main()
