"""Schermata Oggi: al primo accesso del mattino. Meteo, impegni, note da fare, aggiornamenti, musica."""
import datetime
import json
import os
import subprocess
import threading

GIORNI = ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"]
MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre",
        "ottobre", "novembre", "dicembre"]


def greeting(hour):
    return "Buonanotte" if hour < 5 else "Buongiorno" if hour < 13 else "Buon pomeriggio" if hour < 18 else "Buonasera"


def date_text(d):
    return "%s %d %s" % (GIORNI[d.weekday()].capitalize(), d.day, MESI[d.month - 1])


def first_name():
    import pwd
    full = pwd.getpwuid(os.getuid()).pw_gecos.split(",")[0].strip()
    return full.split()[0] if full else ""


def main(cmd, args):
    from PySide6.QtCore import QObject, Slot, Signal
    import core
    from tools import notes

    class Api(QObject):
        weatherReady = Signal("QVariantMap")
        updatesReady = Signal(int)

        @Slot(result="QVariantMap")
        def head(self):
            now = datetime.datetime.now()
            n = first_name()
            return {"hello": greeting(now.hour) + (", " + n if n else ""), "date": date_text(now)}

        @Slot()
        def load(self):
            def weather():
                r = subprocess.run(["python3", os.path.join(core.HOME, ".local/share/mochaglass-widgets/code/weather.py")],
                                   capture_output=True, text=True, timeout=40)
                try:
                    self.weatherReady.emit(json.loads(r.stdout))
                except ValueError:
                    pass

            def updates():
                n = -2                                  # non sono riuscito a guardare: non dire «tutto aggiornato»
                try:
                    r = subprocess.run(["python3", "-m", "mochastore.count"], capture_output=True, text=True, timeout=120,
                                       cwd=os.path.join(core.HOME, ".local/share/mochaglass-store"))
                    j = json.loads(r.stdout)
                    trovati = int(j.get("rpm", 0)) + int(j.get("flatpak", 0))
                    if trovati or not j.get("error"):
                        n = trovati
                except (ValueError, TypeError, OSError, subprocess.SubprocessError):
                    pass
                self.updatesReady.emit(n)
            threading.Thread(target=weather, daemon=True).start()
            threading.Thread(target=updates, daemon=True).start()

        @Slot(result="QVariantList")
        def todo(self):
            return [n for n in notes.load() if not n["done"]][:5]

        @Slot(result="QVariantList")
        def reminders(self):
            """Promemoria di oggi e domani («ricordami ...»), anche quando il calendario di sistema e' spento."""
            import datetime
            today = datetime.date.today()
            out = []
            for r in sorted(core.load_json(os.path.join(core.CONF, "promemoria.json"), []), key=lambda r: r["at"]):
                when = datetime.datetime.fromtimestamp(r["at"])
                d = (when.date() - today).days
                if not r.get("done") and d in (0, 1):
                    out.append({"when": when.strftime("%H:%M") if d == 0 else "Domani", "title": r["text"], "color": ""})
            return out

        @Slot(result="QVariantMap")
        def music(self):
            """Ultimo lettore MPRIS in pausa (per riprendere)."""
            r = subprocess.run(["gdbus", "call", "--session", "--dest", "org.freedesktop.DBus", "--object-path",
                                "/org/freedesktop/DBus", "--method", "org.freedesktop.DBus.ListNames"],
                               capture_output=True, text=True)
            for n in [x.strip(" '[](),") for x in r.stdout.split(",")]:
                if n.startswith("org.mpris.MediaPlayer2.") and "plasma-browser-integration" not in n:
                    meta = subprocess.run(["gdbus", "call", "--session", "--dest", n, "--object-path", "/org/mpris/MediaPlayer2",
                                           "--method", "org.freedesktop.DBus.Properties.Get", "org.mpris.MediaPlayer2.Player",
                                           "Metadata"], capture_output=True, text=True).stdout
                    import re
                    t = re.search(r"'xesam:title': <'([^']*)'>", meta)
                    a = re.search(r"'xesam:artist': <\['([^']*)'", meta)
                    if t:
                        art = re.search(r"'mpris:artUrl': <'([^']*)'", meta)
                        art = art.group(1) if art and art.group(1).startswith(("file://", "https://", "http://")) else ""
                        return {"bus": n, "title": t.group(1), "artist": a.group(1) if a else "", "art": art}
            return {}

        @Slot(str)
        def play(self, bus):
            subprocess.Popen(["gdbus", "call", "--session", "--dest", bus, "--object-path", "/org/mpris/MediaPlayer2",
                              "--method", "org.mpris.MediaPlayer2.Player.Play"], stdout=subprocess.DEVNULL)

        @Slot(str)
        def launch(self, what):
            cmds = {"store": ["sh", os.path.join(core.HOME, ".local/share/plasma/plasmoids/org.cristiano.mochaupdates/contents/code/open.sh")],
                    "note": ["python3", os.path.join(core.HERE, "mt.py"), "note"],
                    "calendario": ["merkuro-calendar" if __import__("shutil").which("merkuro-calendar") else "korganizer"]}
            if what in cmds:
                subprocess.Popen(cmds[what], start_new_session=True)

    return core.run("Today", Api())
