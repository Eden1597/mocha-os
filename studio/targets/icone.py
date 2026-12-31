"""Icone delle app nella forma scelta: scrive ~/.config/mochaglass/icone.json e ridisegna le tessere
(mochaglass-accent/shapes.py, un paio di secondi)."""
import json
import os
import subprocess
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

CONF = os.path.expanduser("~/.config/mochaglass/icone.json")
SHAPES = os.path.expanduser("~/.local/share/mochaglass-accent/shapes.py")


def build(values):
    return {k[len("icone."):]: v for k, v in values.items() if k.startswith("icone.")}


def apply(values, path=CONF, run=subprocess.run):
    new = build(values)
    try:
        with open(path) as f:
            if json.load(f) == new:
                return "ok"
    except (OSError, ValueError):
        pass
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w") as f:
        json.dump(new, f, indent=1)
    os.replace(path + ".tmp", path)
    if os.environ.get("MOCHA_SCENA"):
        return "ok"                                       # tema in arrivo: le ridisegna accent.sh, una volta sola
    r = run(["python3", SHAPES], capture_output=True, text=True, timeout=180)
    return "ok" if r.returncode == 0 else trad("errore: ") + (r.stderr or "").strip()[-200:]
