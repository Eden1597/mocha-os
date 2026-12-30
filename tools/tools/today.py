"""Giornata: cosa stavi facendo e come riprenderlo, poi impegni, cose da fare, musica e aggiornamenti.

Si apre anche da sola al primo accesso del mattino. Dove eravamo, Note, Tempo d'uso, Il tuo Mocha e Acqua e pause si aprono da qui.
"""
import datetime
import json
import os
import subprocess
import sys
import threading
import time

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


STRUMENTI = ("dove", "note", "tempo", "benessere", "iltuomocha")
STACCO = 1800            # mezz'ora senza toccare il PC: quello di prima è un altro momento
ADESSO = 600             # finito da meno di così: lo stai ancora facendo
MINIMO = 180


def di_mocha(app):
    """Le finestre di Mocha OS non sono «quello che stavi facendo»."""
    return app.startswith(("mochaglass", "python"))


def blocchi(segmenti):
    """Momenti di lavoro della giornata, separati dalle pause: [(inizio, fine, secondi usati)]."""
    out = []
    for s in segmenti:
        if di_mocha(s["app"]):
            continue
        if out and s["start"] - out[-1][1] < STACCO:
            out[-1][1] = max(out[-1][1], s["end"])
            out[-1][2] += s["end"] - s["start"]
        else:
            out.append([s["start"], s["end"], s["end"] - s["start"]])
    return [tuple(b) for b in out]


def elenco(nomi):
    return nomi[0] if len(nomi) == 1 else ", ".join(nomi[:-1]) + " e " + nomi[-1] if nomi else ""


def ripresa(giorno, offset, adesso):
    """L'ultimo momento finito di quel giorno, o {} se non ce n'è uno che valga la pena riprendere."""
    from tools import timeline
    finiti = [b for b in blocchi(giorno["segments"]) if b[2] >= MINIMO and adesso - b[1] >= ADESSO]
    for inizio, fine, _ in finiti[::-1]:
        a, b = max(inizio, fine - 3600), fine + 1
        m = timeline.moment(giorno, a, b)
        app = [x for x in m["apps"] if not di_mocha(x["app"])][:4]
        file = sorted(m["files"], key=lambda f: -f["t"])[:3]
        if not app and not file:
            continue
        nomi = [x["name"] for x in app][:3]
        ora = time.strftime("%H:%M", time.localtime(fine))
        quando = "fino alle " + ora if offset == 0 else "ieri fino alle " + ora if offset == 1 else "%s, fino alle %s" % (giorno["label"].lower(), ora)
        return {"sopra": "Stavi lavorando a" if file else "Stavi usando", "titolo": os.path.splitext(file[0]["name"])[0] if file else elenco(nomi[:2]),
                "sotto": (elenco(nomi) + ", " + quando) if file and nomi else quando[0].upper() + quando[1:],
                "offset": offset, "a": a, "b": b, "apps": [x["app"] for x in app], "files": [f["path"] for f in file]}
    return {}


def cerca_ripresa(leggi, adesso, giorni=7):
    for o in range(giorni):
        r = ripresa(leggi(o), o, adesso)
        if r:
            return r
    return {}


def acqua_e_pause(conf):
    nomi = [n for k, n in (("acqua", "acqua"), ("pausa", "pause")) if conf.get(k, {}).get("attivo")]
    return "Accesi: " + elenco(nomi) if len(nomi) > 1 else "Acceso: " + nomi[0] if nomi else "Spenti"


def main(cmd, args):
    from PySide6.QtCore import QObject, Slot, Signal
    import core
    import ospite
    from tools import benessere, notes, timeline

    class Api(QObject):
        weatherReady = Signal("QVariantMap")
        updatesReady = Signal(int)
        musicReady = Signal("QVariantMap")

        @Slot(result="QVariantMap")
        def head(self):
            now = datetime.datetime.now()
            n = first_name()
            return {"hello": greeting(now.hour) + (", " + n if n else ""), "date": date_text(now)}

        @Slot(result="QVariantMap")
        def ripresa(self):
            return cerca_ripresa(timeline.day_data, time.time())

        @Slot("QVariantMap")
        def riprendi(self, r):
            timeline.riapri(int(r["offset"]), r["a"], r["b"], list(r["apps"]), list(r["files"]))

        @Slot(result="QVariantMap")
        def giorno(self):
            return timeline.day_data(0)

        @Slot(result=str)
        def acqua(self):
            return acqua_e_pause(benessere.pulita(core.load_json(benessere.CONF, {})))

        @Slot(str)
        def nota(self, testo):
            notes.save(notes.add(notes.load(), testo))

        @Slot(str)
        def fatta(self, nid):
            notes.save(notes.toggle(notes.load(), nid))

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
            threading.Thread(target=lambda: self.musicReady.emit(self.music()), daemon=True).start()      # un lettore bloccato non ferma la finestra
            threading.Thread(target=updates, daemon=True).start()

        @Slot(result="QVariantList")
        def todo(self):
            return [n for n in notes.load() if not n["done"]]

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
                    out.append({"giorno": d, "at": r["at"] * 1000, "title": r["text"]})
            return out

        def music(self):
            """Ultimo lettore MPRIS in pausa (per riprendere)."""
            try:
                return self._music()
            except subprocess.SubprocessError:
                return {}

        def _music(self):
            r = subprocess.run(["gdbus", "call", "--session", "--dest", "org.freedesktop.DBus", "--object-path",
                                "/org/freedesktop/DBus", "--method", "org.freedesktop.DBus.ListNames"],
                               capture_output=True, text=True, timeout=4)
            for n in [x.strip(" '[](),") for x in r.stdout.split(",")]:
                if n.startswith("org.mpris.MediaPlayer2.") and "plasma-browser-integration" not in n:
                    meta = subprocess.run(["gdbus", "call", "--session", "--dest", n, "--object-path", "/org/mpris/MediaPlayer2",
                                           "--method", "org.freedesktop.DBus.Properties.Get", "org.mpris.MediaPlayer2.Player",
                                           "Metadata"], capture_output=True, text=True, timeout=4).stdout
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
            if what in ospite.PAGINE.values():          # nella stessa finestra, dalla colonna si torna qui
                core.run.ospite.vai(what)
                return
            if what in STRUMENTI:
                subprocess.Popen([sys.executable, os.path.join(core.HERE, "mt.py"), what], env=dict(os.environ, MOCHA_DA="oggi"),
                                 start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return
            cmds = {"store": ["sh", os.path.join(core.HOME, ".local/share/plasma/plasmoids/org.cristiano.mochaupdates/contents/code/open.sh")],
                    "calendario": [sys.executable, os.path.join(core.HERE, "mt.py"), "calendario"]}
            if what in cmds:
                subprocess.Popen(cmds[what], start_new_session=True)

    return core.run("Today", Api())
