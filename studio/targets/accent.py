"""Accento: modo (automatico dagli sfondi / corretto / fisso) e cosa colorare.
Scrive accent.env letto da mochaglass-accent/accent.sh e lo rilancia."""
import os

from .common import H, run, write_atomic
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

ENV = H + "/.config/mochaglass/studio/accent.env"
SCRIPT = H + "/.local/share/mochaglass-accent/accent.sh"


def render(v):
    # tutti i valori arrivano già validati dallo schema (colore #rrggbb, numeri, scelte note)
    return ("MG_MODE=%s\nMG_COLOR='%s'\nMG_HUE=%s\nMG_SAT=%s\nMG_LIGHT=%s\nMG_ICONS=%d\nMG_CURSOR=%d\nMG_APPS=%d\n" % (
        v["accent.mode"], v["accent.color"][-7:] if len(v["accent.color"]) == 9 else v["accent.color"],
        v["accent.hue"], v["accent.saturation"], v["accent.lightness"],
        v["accent.icons"], v["accent.cursor"], v["accent.apps"]))


def apply(values, runner=run):
    text = render(values)
    try:
        with open(ENV) as fh:
            if fh.read() == text:
                return trad("ok (invariato)")
    except OSError:
        pass
    write_atomic(ENV, text)
    if os.environ.get("MOCHA_SCENA"):
        return "ok"                                       # tema in arrivo: accent.sh lo lancia temi.py, una volta sola
    if not os.path.exists(SCRIPT):
        return trad("saltato: script dell'accento non trovato")
    r = runner("bash", SCRIPT, "--force", timeout=120)
    return "ok" if r is not None and r.returncode == 0 else trad("errore nell'applicare l'accento")
