"""Sfondi a rotazione: delega a mochaglass-accent/wallpapers.py (timer systemd)."""
import os

from .common import H, run

SCRIPT = H + "/.local/share/mochaglass-accent/wallpapers.py"


def apply(values, runner=run):
    if not os.path.exists(SCRIPT):
        return "saltato: wallpapers.py non trovato"
    r = runner("python3", SCRIPT, "config", "on" if values["wall.rotate"] else "off",
               str(values["wall.minutes"]), os.path.expanduser(values["wall.folder"]), timeout=30)
    return "ok" if r is not None and r.returncode == 0 else "errore negli sfondi"
