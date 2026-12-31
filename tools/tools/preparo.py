"""Il PC si prepara al gioco: per qualche secondo, sopra il gioco, «Modalità Gioco» e che cosa è cambiato.
Lo avvia mochaglass-auto quando parte un gioco. Non prende né mouse né tastiera.
    mt.py preparo          dice solo quello che la modalità Gioco fa davvero, con le scelte fatte in Studio"""
import os
import subprocess
import sys

import core
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

RIGHE = (("profile", "performance", trad("Prestazioni al massimo")), ("dnd", True, trad("Notifiche in silenzio")),
         ("inhibit", True, trad("Schermo sempre acceso")))


def profili():
    """I profili energetici di questo PC: non tutti hanno «performance»."""
    try:
        return subprocess.run(["busctl", "get-property", "net.hadess.PowerProfiles", "/net/hadess/PowerProfiles",
                               "net.hadess.PowerProfiles", "Profiles"], capture_output=True, text=True, timeout=2).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def righe(modo, profili="performance"):
    return [testo for chiave, vale, testo in RIGHE if modo.get(chiave) == vale and (chiave != "profile" or vale in profili)]


def main(cmd, args):
    from PySide6.QtCore import QObject, Property
    sys.path.insert(0, os.path.join(core.HOME, ".local/share/mochaglass-modes"))
    import modes
    cosa = righe(modes.MODES["gioco"], profili())

    class Api(QObject):
        @Property("QVariantList", constant=True)
        def righe(self):
            return cosa

    return core.run("Preparo", Api(), layer=True)
