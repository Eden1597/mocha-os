"""Sfondi a rotazione: delega a mochaglass-accent/wallpapers.py (timer systemd)."""
import os

from .common import H, run
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

SCRIPT = H + "/.local/share/mochaglass-accent/wallpapers.py"


def apply(values, runner=run):
    if not os.path.exists(SCRIPT):
        return trad("saltato: wallpapers.py non trovato")
    r = runner("python3", SCRIPT, "config", "on" if values["wall.rotate"] else "off",
               str(values["wall.minutes"]), os.path.expanduser(values["wall.folder"]), timeout=30)
    return "ok" if r is not None and r.returncode == 0 else trad("errore negli sfondi")
