"""Apre l'app calendario che c'è. Su un sistema appena installato non ce n'è nessuna: allora lo dice, invece di non fare niente."""
import os
import shutil
import subprocess
import sys

import core
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

APP = ("merkuro-calendar", "korganizer", "gnome-calendar")


def _parti(cmd):
    subprocess.Popen(cmd, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def predefinita(chiedi=subprocess.run):
    """L'app scelta per i file calendario (Thunderbird, un'app Flatpak…), se ce n'è una."""
    try:
        d = chiedi(["xdg-mime", "query", "default", "text/calendar"], capture_output=True, text=True, timeout=10).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""
    return d[:-len(".desktop")] if d.endswith(".desktop") and not d.startswith(("org.kde.kate", "org.kde.kwrite")) else ""


def main(cmd, args):
    for a in APP:
        if shutil.which(a):
            _parti([a])
            return 0
    d = predefinita()
    if d and shutil.which("kstart"):
        _parti(["kstart", "--application", d])
        return 0
    scelta = core.notify(trad("Non c'è un'app calendario"), trad("I promemoria funzionano lo stesso. Per gli appuntamenti puoi sceglierne una."),
                         "view-calendar-day", {"store": trad("Cerca nel Mocha Store")}, wait=True)
    if scelta == "store":
        subprocess.Popen([sys.executable, os.path.join(core.HOME, ".local/share/mochaglass-store/store.py")], start_new_session=True,
                         env=dict(os.environ, MOCHASTORE_QUERY="calendario"), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return 0
