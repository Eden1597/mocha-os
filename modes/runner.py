#!/usr/bin/env python3
"""Mocha OS — le modalita' in Hover/KRunner (runner D-Bus "mochaglass-modes").

Scrivendo "gioco", "relax", "focus", "presentazione" o "modalita'" compare la modalita':
Invio la accende, o la spegne se e' gia' accesa. Il servizio parte da solo alla prima
ricerca (attivazione D-Bus) ed esce dopo qualche minuto senza ricerche."""
import os
import subprocess
import sys
import unicodedata
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import modes  # noqa: E402

BUS = "org.cristiano.mochaglass.modes"
PATH = "/runner"
KEYWORDS = {
    "concentrazione": ["concentrazione", "focus", "lavoro", "studio", "silenzio"],
    "gioco": ["gioco", "giochi", "giocare", "game", "gaming"],
    "presentazione": ["presentazione", "proiettore", "riunione", "videochiamata"],
    "relax": ["relax", "riposo", "sera", "rilassati"],
}
ALL = ["modalita", "modalità", "modes"]
IDLE_EXIT_MS = 5 * 60 * 1000


for _id, _parole in (("concentrazione", trad("concentrazione focus lavoro studio silenzio")), ("gioco", trad("gioco giochi giocare")),
                     ("presentazione", trad("presentazione proiettore riunione videochiamata")), ("relax", trad("relax riposo sera rilassati"))):
    KEYWORDS[_id] += [p for p in trad(_parole).split() if p not in KEYWORDS[_id]]
ALL += trad("modalita modi").split()


def norm(s):
    s = unicodedata.normalize("NFKD", s.strip().lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def matches(query, current):
    q = norm(query)
    if len(q) < 2:
        return []
    every = any(norm(w).startswith(q) or q.startswith(norm(w)) for w in ALL) and len(q) >= 4
    out = []
    for mid, words in KEYWORDS.items():
        exact = q in [norm(w) for w in words]
        if not (every or exact or any(norm(w).startswith(q) for w in words)):
            continue
        m = modes.MODES[mid]
        on = current == mid
        out.append({
            "id": mid,
            "text": (trad("Spegni la modalità %s") if on else trad("Accendi la modalità %s")) % m["title"],
            "subtext": trad("Rimette tutto com'era") if on else m["what"],
            "icon": m["icon"],
            "relevance": 1.0 if exact else 0.8 if not every else 0.7,
            "exact": exact,
        })
    return out


def current_mode():
    return modes.load(modes.STATE, {}).get("mode", "")


def serve():
    import dbus
    import dbus.service
    from dbus.mainloop.glib import DBusGMainLoop
    from gi.repository import GLib

    DBusGMainLoop(set_as_default=True)
    loop = GLib.MainLoop()
    idle = {"id": None}

    def touch():
        if idle["id"]:
            GLib.source_remove(idle["id"])
        idle["id"] = GLib.timeout_add(IDLE_EXIT_MS, loop.quit)

    class Runner(dbus.service.Object):
        @dbus.service.method("org.kde.krunner1", in_signature="s", out_signature="a(sssida{sv})")
        def Match(self, query):
            touch()
            res = []
            for m in matches(query, current_mode()):
                res.append((m["id"], m["text"], m["icon"], 100 if m["exact"] else 30, m["relevance"],
                            dbus.Dictionary({"subtext": m["subtext"]}, signature="sv")))
            return res

        @dbus.service.method("org.kde.krunner1", in_signature="", out_signature="a(sss)")
        def Actions(self):
            return []

        @dbus.service.method("org.kde.krunner1", in_signature="ss", out_signature="")
        def Run(self, match_id, action_id):
            touch()
            if match_id in modes.MODES:
                subprocess.Popen(["setsid", "-f", sys.executable, os.path.join(HERE, "modes.py"), "toggle", match_id],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        @dbus.service.method("org.kde.krunner1", in_signature="", out_signature="")
        def Teardown(self):
            touch()

    name = dbus.service.BusName(BUS, dbus.SessionBus())  # noqa: F841 (tiene il nome)
    Runner(dbus.SessionBus(), PATH)
    touch()
    loop.run()


if __name__ == "__main__":
    serve()
