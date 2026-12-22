"""Apre una finestra di Mocha OS con dati finti. Uso: monta.py FINESTRA.qml [DATI.py]
DATI.py definisce `class Api(QObject)` (il finto `api` del QML) e, se serve:
  LAYER = True            finestra layer-shell
  PROPS = {…}             altre proprietà di contesto
  AZIONI = [(700, "clic", 640, 200), (1200, "tasto", "Escape")]   ms dall'apertura; coordinate nella finestra
MOCHA_ACCENTO=#rrggbb sceglie l'accento."""
import importlib.util
import os
import sys

sys.path.insert(0, os.path.expanduser("~/.local/share/mochaglass-tools"))
import core  # noqa: E402

qml = os.path.abspath(sys.argv[1])[:-4]
api, layer, props, azioni = None, False, None, []
m = None
if len(sys.argv) > 2:
    sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[2])))
    s = importlib.util.spec_from_file_location("dati_finti", sys.argv[2])
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    layer, props, azioni = getattr(m, "LAYER", False), getattr(m, "PROPS", None), getattr(m, "AZIONI", [])
if layer:
    os.environ["QT_WAYLAND_SHELL_INTEGRATION"] = "layer-shell"
os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")
from PySide6.QtCore import QPoint, QTimer, Qt  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

app = QApplication(sys.argv[:1])        # prima di Api: senza applicazione i suoi QTimer non partono
if m is not None and hasattr(m, "Api"):
    api = m.Api()
if os.environ.get("MOCHA_ACCENTO"):
    core.accent = lambda heat=False: os.environ["MOCHA_ACCENTO"]


def fai(a):
    w = [x for x in app.topLevelWindows() if x.isVisible()]
    if not w:
        print("Error: nessuna finestra per l'azione", a, file=sys.stderr)
    elif a[1] == "clic":
        QTest.mouseClick(w[0], Qt.LeftButton, Qt.NoModifier, QPoint(a[2], a[3]))
    else:
        QTest.keyClick(w[0], getattr(Qt.Key, "Key_" + a[2]))


def arma():
    if not any(x.isVisible() for x in app.topLevelWindows()):
        return QTimer.singleShot(20, arma)
    for a in azioni:
        QTimer.singleShot(a[0], lambda a=a: fai(a))


QTimer.singleShot(0, arma)
core.run(qml, api, layer=layer, props=props)
