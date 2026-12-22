"""Attivita': Lavoro, Studio, Serata. Apre il suo gruppo di app e accende la sua modalita'.
Le attivita' si cambiano in ~/.config/mochaglass/attivita.json (app = nomi dei file .desktop)."""
import os
import subprocess
import sys

import core

FILE = os.path.join(core.CONF, "attivita.json")
DEFAULT = {
    "lavoro": {"nome": "Lavoro", "icona": "folder-documents", "app": ["org.mozilla.firefox", "org.kde.dolphin",
               "libreoffice-writer"], "modo": "concentrazione", "descrizione": "Browser, file e documenti · niente notifiche"},
    "studio": {"nome": "Studio", "icona": "accessories-dictionary", "app": ["org.kde.okular", "org.mozilla.firefox"],
               "modo": "concentrazione", "descrizione": "Lettore PDF e browser · niente notifiche"},
    "serata": {"nome": "Serata", "icona": "media-playback-start", "app": ["org.kde.elisa", "org.telegram.desktop"],
               "modo": "relax", "descrizione": "Musica e chat · luce calda e calma"},
}
MODES = os.path.join(core.HOME, ".local/share/mochaglass-modes/modes.py")


def load():
    data = core.load_json(FILE, None)
    if data is None:
        os.makedirs(core.CONF, exist_ok=True)
        core.save_json(FILE, DEFAULT)
        data = DEFAULT
    return data


def start(key):
    a = load().get(key)
    if not a:
        return False
    if a.get("modo"):
        subprocess.run([sys.executable, MODES, a["modo"]], timeout=30)
    for app in a.get("app", []):
        subprocess.Popen(["kioclient", "exec", app + ".desktop"] if "/" not in app
                         else [app], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    core.osd("Attività: " + a.get("nome", key), a.get("icona", "preferences-activities"))
    return True


def main(cmd, args):
    if args:
        return 0 if start(args[0].lower()) else 1
    from PySide6.QtCore import QObject, Slot

    class Api(QObject):
        @Slot(result="QVariantList")
        def items(self):
            return [dict(v, key=k) for k, v in load().items()]

        @Slot(str)
        def start(self, key):
            start(key)

    return core.run("Activities", Api(), layer=True)
