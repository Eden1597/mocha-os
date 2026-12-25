"""Dove eravamo (Meta+Z): la giornata su una linea del tempo. App usate (dal tempo davanti allo schermo),
file aperti, musica ascoltata e note scritte. Clic su un'ora: cosa stavi facendo, con "Riapri questo momento".
In basso le sessioni con nome: salva il momento attuale o riaprine una."""
import datetime
import os
import subprocess
import time

import core
from tools import sessions

SCREEN_DIR = os.path.join(core.HOME, ".local/state/mochaglass-screentime")
POSTI = os.path.join(core.HOME, ".local/state/mochaglass-auto/posti")        # li scrive mochaglass-auto
NOTES = os.path.join(core.HOME, ".local/share/mochaglass-notes/note.json")
PALETTE = ["#89b4fa", "#a6e3a1", "#f9e2af", "#cba6f7", "#94e2d5", "#fab387", "#f5c2e7", "#74c7ec", "#b4befe", "#eba0ac"]
GIORNI = ["Lunedì", "Martedì", "Mercoledì", "Giovedì", "Venerdì", "Sabato", "Domenica"]
MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre",
        "novembre", "dicembre"]


# ------------------------------------------------------------------ logica (testata)
def color_for(app):
    return PALETTE[sum(map(ord, app)) % len(PALETTE)]


def durata(s):
    m = int(s) // 60
    return "" if not m else "%d min" % m if m < 60 else "%d h %02d min" % (m // 60, m % 60)


def bounds(day):
    start = datetime.datetime.combine(day, datetime.time())
    return start.timestamp(), (start + datetime.timedelta(days=1)).timestamp()


def hours_span(times, now_hour=None):
    """Ore da mostrare: dalla prima all'ultima attivita' (almeno 8 ore), default 8-20."""
    if not times:
        return (8, 20) if now_hour is None else (max(0, min(8, now_hour - 4)), max(20, min(24, now_hour + 2)))
    lo = min(times).hour
    hi = max(times).hour + 1
    while hi - lo < 8:
        lo, hi = (lo - 1, hi) if lo > 0 else (lo, hi + 1)
    return max(0, lo), min(24, hi)


def clean_segments(timeline, min_secs=45):
    """Toglie i pezzi troppo brevi (un clic di passaggio) e unisce quelli della stessa app rimasti vicini."""
    out = []
    for app, a, b in timeline:
        if b - a < min_secs:
            continue
        if out and out[-1][0] == app and a - out[-1][2] <= 180:
            out[-1][2] = b
        else:
            out.append([app, a, b])
    return out


def moment(data, a, b):
    """Cosa c'era tra a e b: app (in ordine di tempo speso) e file."""
    spent = {}
    for s in data["segments"]:
        o = min(b, s["end"]) - max(a, s["start"])
        if o > 0:
            spent[s["app"]] = spent.get(s["app"], 0) + o
    apps = [next(s for s in data["segments"] if s["app"] == k) for k in sorted(spent, key=lambda k: -spent[k])]
    files = [f for f in data["files"] if a <= f["t"] < b]
    apps = [x for x in apps if not sessions.is_system(x["app"])]      # niente richieste di password & co.
    return {"apps": [{"app": x["app"], "name": x["name"], "icon": x["icon"]} for x in apps], "files": files}


def posti_di(giorno, a, b, apps):
    """Dove stavano le finestre di queste app tra a e b: l'ultima volta che si sono mosse li' dentro, o appena prima."""
    dentro = [x for x in giorno if a <= x["t"] < b]
    prima = [x for x in giorno if x["t"] < a]
    out = []
    for app in apps:                         # ogni app per conto suo: a fine periodo qualcuna può essere già chiusa
        for x in dentro[::-1] + prima[-1:]:
            w = [f for f in x["w"] if f["app"] == app]
            if w:
                out += w
                break
    return out


# ------------------------------------------------------------------ dati
def file_icon(path):
    try:
        from gi.repository import Gio
        ct, _ = Gio.content_type_guess(path, None)
        names = Gio.content_type_get_icon(ct).get_names()
        return names[0] if names else "text-x-generic"
    except Exception:
        return "text-x-generic"


def day_data(offset=0):
    day = datetime.date.today() - datetime.timedelta(days=offset)
    a, b = bounds(day)
    raw = core.load_json(os.path.join(SCREEN_DIR, day.isoformat() + ".json"), {})
    apps = raw.get("apps", {})
    segs = []
    for app, s, e in clean_segments([x for x in raw.get("timeline", []) if x[0] not in sessions.SISTEMA]):
        info = apps.get(app, {})
        segs.append({"app": app, "name": info.get("name", app), "icon": info.get("icon", "application-x-executable"),
                     "start": s, "end": e, "color": color_for(app)})
    files = [{"path": p, "name": os.path.basename(p), "t": t, "icon": file_icon(p)}
             for p, t, _ in sessions.recent_files(a, b, limit=40)]
    music = [m for m in core.load_json(os.path.join(core.STATE, "musica", day.isoformat() + ".json"), [])
             if m.get("artist") or m.get("art")]      # senza: è una pagina del browser
    notes = [{"t": n["ts"], "text": n["text"], "done": n.get("done", False)}
             for n in core.load_json(NOTES, []) if a <= n.get("ts", 0) < b]
    times = [datetime.datetime.fromtimestamp(x) for x in
             [s["start"] for s in segs] + [s["end"] for s in segs] + [f["t"] for f in files] +
             [m["t"] for m in music] + [n["t"] for n in notes]]
    lo, hi = hours_span(times, datetime.datetime.now().hour if offset == 0 else None)
    label = "Oggi" if offset == 0 else "Ieri" if offset == 1 else "%s %d %s" % (GIORNI[day.weekday()], day.day, MESI[day.month - 1])
    total = sum(s["end"] - s["start"] for s in segs)
    return {"label": label, "date": day.isoformat(), "dayStart": a, "from": lo, "to": hi, "segments": segs,
            "files": files, "music": music, "notes": notes, "offset": offset,
            "total": durata(total),
            "hasHistory": os.path.exists(os.path.join(SCREEN_DIR, (day - datetime.timedelta(days=1)).isoformat() + ".json"))}


def riapri(offset, a, b, apps, files):
    """Riapre app e file di un momento. Le finestre tornano dove stavano, sia quelle aperte sia quelle che si aprono adesso."""
    giorno = (datetime.date.today() - datetime.timedelta(days=offset)).isoformat()
    sessions.rimetti(posti_di(core.load_json(os.path.join(POSTI, giorno + ".json"), []), a, b, apps))
    for f in files:
        if os.path.exists(f):
            subprocess.Popen(["xdg-open", f], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    # le app già aperte non si raddoppiano; quelle di sistema non si «riaprono»
    running = {w["app"] for w in sessions.windows()}
    started = [x for x in sessions.to_launch([{"app": x} for x in apps], running) if sessions.launch_app(x)]
    n = len(started) + len([f for f in files if os.path.exists(f)])
    core.osd("Riapro quel momento" if n else "Era già tutto aperto", "view-history")


def demo_data(offset=0):
    """Giornata finta per le prove (mt.py dove demo)."""
    import datetime as dt
    a, _ = bounds(dt.date.today())
    h = lambda x: a + x * 3600
    segs = [("org.mozilla.firefox", "Firefox", "firefox", 8.6, 10.1), ("org.kde.kate", "Kate", "kate", 10.1, 11.4),
            ("org.telegram.desktop", "Telegram", "org.telegram.desktop", 11.4, 11.8), ("org.mozilla.firefox", "Firefox", "firefox", 11.8, 13.0),
            ("steam", "Steam", "steam", 14.5, 16.8), ("org.kde.dolphin", "Dolphin", "system-file-manager", 17.0, 17.6)]
    d = {"label": "Oggi", "date": "", "dayStart": a, "from": 8, "to": 19, "offset": 0, "total": "7 h 12 min", "hasHistory": True,
         "segments": [{"app": k, "name": n, "icon": i, "start": h(x), "end": h(y), "color": color_for(k)} for k, n, i, x, y in segs],
         "files": [{"path": "/tmp/x", "name": "Relazione.odt", "t": h(10.3), "icon": "application-vnd.oasis.opendocument.text"},
                   {"path": "/tmp/y", "name": "foto.jpg", "t": h(17.2), "icon": "image-jpeg"}],
         "music": [{"t": h(x), "title": "Brano", "artist": "Artista", "art": ""} for x in (9.0, 9.3, 9.6, 15.0)],
         "notes": [{"t": h(11.0), "text": "Chiamare il dentista", "done": False}]}
    return d


def main(cmd, args):
    from PySide6.QtCore import QObject, Slot
    global day_data
    if args and args[0] == "demo":
        day_data = demo_data
        if "scelta" in args:              # prova: seleziona le 10:00
            from PySide6.QtCore import QTimer, QMetaObject, Q_ARG
            from PySide6.QtWidgets import QApplication
            os.environ["QT_WAYLAND_SHELL_INTEGRATION"] = "layer-shell"
            QApplication.instance() or QApplication([])
            QTimer.singleShot(600, lambda: print("pick", QMetaObject.invokeMethod(
                core.run.engine.rootObjects()[0], "pick", Q_ARG("QVariant", demo_data()["dayStart"] + 10.5 * 3600)), flush=True))

    class Api(QObject):
        def __init__(self):
            super().__init__()
            self.cache = {}

        @Slot(int, result="QVariantMap")
        def day(self, offset):
            self.cache[offset] = day_data(offset)
            return self.cache[offset]

        @Slot(int, float, float, result="QVariantMap")
        def moment(self, offset, a, b):
            return moment(self.cache.get(offset) or day_data(offset), a, b)

        @Slot(int, float, float, "QVariantList", "QVariantList")
        def reopen(self, offset, a, b, apps, files):
            riapri(offset, a, b, apps, files)

        @Slot(str)
        def open(self, path):
            subprocess.Popen(["xdg-open", path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)

        @Slot(result="QVariantList")
        def sessions(self):
            return [{"key": s["key"], "name": s["name"], "n": len(s.get("windows", [])),
                     "when": time.strftime("%d/%m %H:%M", time.localtime(s.get("saved", 0)))} for s in sessions.sessions()]

        @Slot(str)
        def saveSession(self, name):
            sessions.save(name)

        @Slot(str)
        def openSession(self, key):
            sessions.open_session(key)

        @Slot(str)
        def deleteSession(self, key):
            sessions.delete(key)

    return core.run("Timeline", Api(), layer=True)
