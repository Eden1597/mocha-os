"""Lockscreen e schermata Spegni/Riavvia: scrive MochaStyleData.js letto dai QML.

Il file va nella sorgente (che rebuild.sh copia a ogni ricostruzione) e nella copia locale della
shell già costruita, così il prossimo blocco usa subito i valori nuovi."""
import json, os

from .common import H, sub, write_atomic
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

SRC = H + "/.local/share/mochaglass-lockscreen"
LOC = H + "/.local/share/plasma/shells/org.kde.plasma.desktop/contents/lockscreen"
NAME = "MochaStyleData.js"


def render(values):
    data = sub(values, "lock.")
    data.update({"logout_" + k: v for k, v in sub(values, "logout.").items()})
    return (".pragma library\n// generato da Mocha Studio: non modificare a mano\n"
            "var s = %s;\n" % json.dumps(data, ensure_ascii=True, sort_keys=True, indent=1))


def apply(values, dirs=(SRC, LOC)):
    text = render(values)
    done = 0
    for d in dirs:
        if os.path.isdir(d):
            write_atomic(os.path.join(d, NAME), text)
            done += 1
    return "ok" if done else trad("saltato: schermata di blocco di Mocha OS non installata")
