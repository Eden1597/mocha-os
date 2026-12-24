"""Mocha Giochi: la libreria Steam a tutto schermo, in vetro."""
import os
import subprocess
import time


def ago(ts):
    if not ts:
        return "mai giocato"
    d = int((time.time() - ts) // 86400)
    return "oggi" if d <= 0 else "ieri" if d == 1 else ("%d giorni fa" % d if d < 30 else
                                                          "%d mesi fa" % (d // 30) if d < 365 else "oltre un anno fa")


def hours(m):
    if not m:
        return ""
    return ("%d min" % m) if m < 60 else ("%s ore" % ("%.1f" % (m / 60)).replace(".", ",").replace(",0", ""))


def main(cmd, args):
    from PySide6.QtCore import QObject, Slot, QUrl
    import core
    import steamlib

    gl = steamlib.games()
    for g in gl:
        g["ago"] = ago(g["last"])
        g["hours"] = hours(g["minutes"])
        for k in ("cover", "hero", "logo"):
            g[k] = QUrl.fromLocalFile(g[k]).toString() if g[k] else ""

    class Api(QObject):
        @Slot(result="QVariantList")
        def games(self):
            return gl

        @Slot(int, bool)
        def play(self, appid, installed):
            subprocess.Popen(["steam", "steam://%s/%d" % ("rungameid" if installed else "install", appid)])

        @Slot(int)
        def store(self, appid):
            subprocess.Popen(["steam", "steam://nav/games/details/%d" % appid])

        @Slot()
        def apriStore(self):
            subprocess.Popen(["python3", os.path.join(core.HOME, ".local/share/mochaglass-store/store.py")], start_new_session=True)

    return core.run("Games", Api())
