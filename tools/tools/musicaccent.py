"""Accento dalla musica: acceso, il colore di Mocha OS segue la copertina del brano in riproduzione
(lo applica il servizio mochaglass-auto). Spento, torna subito il colore degli sfondi."""
import os
import subprocess
import sys

import core
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

FLAG = os.path.join(core.CONF, "accento-musica")


def breathe(args):
    """Accento che respira (lo fa il servizio mochaglass-auto): qui solo acceso/spento."""
    off = os.path.join(core.CONF, "accento-respira-spento")
    want = {"on": True, "off": False}.get(args[1] if len(args) > 1 else "", os.path.exists(off))
    os.makedirs(core.CONF, exist_ok=True)
    if want:
        if os.path.exists(off):
            os.remove(off)
    else:
        open(off, "w").close()
    core.osd(trad("Accento che respira: ") + (trad("acceso") if want else trad("spento")), "temperature-warm")
    return 0


def main(cmd, args):
    if args and args[0] == "respira":
        return breathe(args)
    want = {"on": True, "off": False}.get(args[1] if len(args) > 1 else "", not os.path.exists(FLAG))
    os.makedirs(core.CONF, exist_ok=True)
    if want:
        open(FLAG, "w").close()
        core.osd(trad("Accento dalla musica: acceso"), "media-album-cover")
    else:
        if os.path.exists(FLAG):
            os.remove(FLAG)
        live = os.path.join(core.ACCENT_DIR, "live")
        if os.path.exists(live):
            os.remove(live)
            cur = open(os.path.join(core.ACCENT_DIR, "current")).read().strip()
            subprocess.run([sys.executable, os.path.join(core.ACCENT_DIR, "apply-scheme.py"), cur], capture_output=True)
            subprocess.run([sys.executable, os.path.join(core.ACCENT_DIR, "notify-colors.py")], capture_output=True)
        core.osd(trad("Accento dalla musica: spento"), "media-album-cover")
    return 0
