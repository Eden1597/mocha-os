"""Apre una finestra di Mocha OS con dati finti. Uso: monta.py FINESTRA.qml [DATI.py]
DATI.py definisce `class Api(QObject)` (il finto `api` del QML) e, se serve, LAYER = True e PROPS = {…}.
MOCHA_ACCENTO=#rrggbb sceglie l'accento, MOCHA_SFONDO=colore stende uno sfondo dietro."""
import importlib.util
import os
import sys

sys.path.insert(0, os.path.expanduser("~/.local/share/mochaglass-tools"))
import core  # noqa: E402

qml = os.path.abspath(sys.argv[1])[:-4]
api, layer, props = None, False, None
if len(sys.argv) > 2:
    s = importlib.util.spec_from_file_location("dati_finti", sys.argv[2])
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    api = m.Api() if hasattr(m, "Api") else None
    layer, props = getattr(m, "LAYER", False), getattr(m, "PROPS", None)
if os.environ.get("MOCHA_ACCENTO"):
    core.accent = lambda heat=False: os.environ["MOCHA_ACCENTO"]
core.run(qml, api, layer=layer, props=props)
