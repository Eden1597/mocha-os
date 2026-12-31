"""Manca un programma: un avviso con il pulsante «Installa», che apre il terminale e chiede la password.

  mt.py installa PERCHÉ PACCHETTO…      es. mt.py installa "Copiare il testo da un'immagine" tesseract tesseract-langpack-ita
"""
import re
import shlex
import subprocess

import core
import os
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402


def comando(pacchetti):
    """Il comando per il terminale. Solo nomi di pacchetto veri: niente opzioni e niente altro."""
    if not pacchetti or not all(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]*", p) for p in pacchetti):
        raise ValueError(trad("nome di pacchetto non valido"))
    return (trad("sudo dnf install %s && echo && echo 'Pronto: riprova.'; echo; read -p 'Invio per chiudere…'")
            % " ".join(shlex.quote(p) for p in pacchetti))


def chiedi(perche, *pacchetti):
    c = comando(pacchetti)
    if core.notify(trad("Manca un programma"), trad("%s: serve «%s», da Fedora. Per installarlo serve la tua password.") % (perche, pacchetti[0]),
                   "system-software-install", {"installa": trad("Installa")}, wait=True) == "installa":
        subprocess.Popen(["mocha-terminale", "bash", "-c", c], start_new_session=True)
        return True
    return False


def main(cmd, args):
    if len(args) < 2:
        print(__doc__)
        return 2
    chiedi(*args)
    return 0
