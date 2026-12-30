#!/usr/bin/env python3
"""Mocha OS: la forma delle icone del tema (~/.config/mochaglass/icone.json) per le icone degli utenti nel blocco schermo.
Uso: forma.py [CARTELLA]   senza cartella: quella del blocco schermo in uso. La chiamano rebuild.sh e mochaglass-accent/shapes.py.
"""
import json
import os
import re
import sys

LOCK = os.path.expanduser("~/.local/share/plasma/shells/org.kde.plasma.desktop/contents/lockscreen")


def leggi(conf=os.path.expanduser("~/.config/mochaglass/icone.json")):
    try:
        with open(conf) as f:
            c = json.load(f)
        forma, raggio = str(c.get("forma")), float(c.get("raggio", 24))
    except (OSError, ValueError, TypeError, AttributeError):
        return "squircle", 24.0
    return (forma if re.fullmatch(r"[a-z]{1,20}", forma) else "squircle"), (raggio if 0 <= raggio <= 50 else 24.0)


def scrivi(cartella=LOCK):
    if not os.path.isdir(cartella):
        return
    p = os.path.join(cartella, "MochaForma.js")
    testo = '.pragma library\n// scritto da forma.py\nvar forma = "%s", raggio = %g;\n' % leggi()
    try:
        with open(p) as f:
            if f.read() == testo:
                return
    except OSError:
        pass
    with open(p + ".tmp", "w") as f:
        f.write(testo)
    os.replace(p + ".tmp", p)


if __name__ == "__main__":
    scrivi(*sys.argv[1:2])
