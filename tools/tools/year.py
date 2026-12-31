"""Il tuo Mocha: l'anno (o tutto da quando c'è Mocha OS) in numeri, una scheda alla volta.

  mt.py iltuomocha [ANNO]
Legge solo dati già sul PC (tempo davanti allo schermo, musica, Steam, concentrazione, promemoria, note).
"""
import collections
import datetime
import glob
import os

from PySide6.QtCore import QObject, Property

import core
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import cartella, cartella_sfondi, scrivi_data, trad  # noqa: E402

SCREEN_DIR = os.path.join(core.HOME, ".local/state/mochaglass-screentime")
MUSIC_DIR = os.path.join(core.STATE, "musica")


def hours(secs):
    h = secs / 3600
    return ("%.1f" % h).replace(".", ",") if h < 10 else "%d" % round(h)


def per_day(folder, year, default):
    out = {}
    for f in sorted(glob.glob(os.path.join(folder, "%d-*.json" % year))):
        out[os.path.basename(f)[:-5]] = core.load_json(f, default)
    return out


def screen_stats(days):
    apps, total, by_day = {}, 0, {}
    for day, d in days.items():
        s = 0
        for aid, a in d.get("apps", {}).items():
            cur = apps.setdefault(aid, {"name": a.get("name", aid), "icon": a.get("icon", ""), "secs": 0})
            cur["secs"] += a.get("secs", 0)
            s += a.get("secs", 0)
        by_day[day] = s
        total += s
    top = sorted(apps.values(), key=lambda a: -a["secs"])[:5]
    busiest = max(by_day.items(), key=lambda kv: kv[1]) if by_day else ("", 0)
    return {"total": total, "days": len(by_day), "top": top, "busiest": busiest}


def music_stats(days):
    plays = [p for lst in days.values() for p in (lst if isinstance(lst, list) else [])]
    artists = collections.Counter(p.get("artist", "") for p in plays if p.get("artist"))
    songs = collections.Counter((p.get("title", ""), p.get("artist", "")) for p in plays if p.get("title"))
    return {"plays": len(plays), "artists": artists.most_common(3), "songs": songs.most_common(3)}


def it_date(iso):
    try:
        d = datetime.date.fromisoformat(iso)
    except ValueError:
        return ""
    return scrivi_data(d)


def cards(year):
    """Le schede, in ordine. Ogni scheda: {kind, big, unit, title, sub, list:[{name, value, frac, icon}]}"""
    out = [{"kind": "intro", "big": str(year), "title": trad("Il tuo Mocha"), "sub": trad("Un anno di Mocha OS in numeri. Usa ← → o clicca.")}]
    sc = screen_stats(per_day(SCREEN_DIR, year, {}))
    if sc["total"]:
        out.append({"kind": "big", "big": hours(sc["total"]), "unit": "ore", "title": trad("davanti al PC"),
                    "sub": trad("in %d giorni registrati · il più intenso: %s (%s ore)") % (sc["days"], it_date(sc["busiest"][0]), hours(sc["busiest"][1]))})
        mx = max(a["secs"] for a in sc["top"]) or 1
        out.append({"kind": "list", "title": trad("Le tue app"), "sub": trad("Quelle con cui hai passato più tempo"),
                    "list": [{"name": a["name"], "value": hours(a["secs"]) + " h", "frac": a["secs"] / mx, "icon": a["icon"]} for a in sc["top"]]})
    brani = per_day(MUSIC_DIR, year, [])
    mu = music_stats({g: [x for x in v if x.get("artist") or x.get("art")] for g, v in brani.items()})      # le pagine video del browser non sono brani
    if mu["plays"]:
        out.append({"kind": "big", "big": str(mu["plays"]), "unit": "brani", "title": "ascoltati",
                    "sub": (trad("Artista preferito: %s") % mu["artists"][0][0]) if mu["artists"] else ""})
        if mu["songs"]:
            mx = mu["songs"][0][1]
            out.append({"kind": "list", "title": trad("In loop"), "sub": trad("I brani che hai ascoltato di più"),
                        "list": [{"name": t + (" — " + a if a else ""), "value": "%d×" % n, "frac": n / mx, "icon": "media-album-cover"} for (t, a), n in mu["songs"]]})
    try:
        import steamlib
        games = [g for g in steamlib.games() if g["minutes"]]
    except Exception:
        games = []
    if games:
        tot = sum(g["minutes"] for g in games)
        best = max(games, key=lambda g: g["minutes"])
        out.append({"kind": "big", "big": hours(tot * 60), "unit": "ore", "title": trad("di gioco su Steam"),
                    "sub": trad("In totale. Il preferito: %s (%s ore)") % (best["name"], hours(best["minutes"] * 60)), "image": best.get("hero") or best.get("cover", "")})
    focus = [e for e in core.load_json(os.path.join(core.HOME, ".local/state/mochaglass-focus.json"), {}).get("log", [])
             if str(e.get("day", "")).startswith(str(year))]
    if focus:
        mins = sum(e.get("min", 0) for e in focus)
        out.append({"kind": "big", "big": str(len(focus)), "unit": "sessioni", "title": trad("di concentrazione"),
                    "sub": trad("%s ore senza distrazioni · %d portate a termine") % (hours(mins * 60), sum(1 for e in focus if e.get("full")))})
    rem = [r for r in core.load_json(os.path.join(core.CONF, "promemoria.json"), []) if datetime.date.fromtimestamp(r.get("at", 0)).year == year]
    notes = [n for n in core.load_json(os.path.join(core.HOME, ".local/share/mochaglass-notes/note.json"), [])
             if datetime.date.fromtimestamp(n.get("ts", 0)).year == year]
    if rem or notes:
        out.append({"kind": "big", "big": str(len(rem) + len(notes)), "unit": "cose", "title": trad("da non dimenticare"),
                    "sub": trad("%d promemoria e %d note") % (len(rem), len(notes))})
    pics = cartella("PICTURES", trad("Immagini"))
    walls = len(glob.glob(cartella_sfondi() + "/*"))
    shots = [f for f in glob.glob(pics + "/Schermate/*") + glob.glob(pics + "/Screenshots/*") if datetime.date.fromtimestamp(os.path.getmtime(f)).year == year]
    out.append({"kind": "big", "big": str(walls), "unit": "sfondi", "title": trad("nella tua collezione"),
                "sub": (trad("e %d schermate catturate") % len(shots)) if shots else trad("Il colore di Mocha OS cambia con ognuno")})
    out.append({"kind": "outro", "big": "✦", "title": trad("Grazie per un anno insieme"), "sub": trad("Mocha OS impara da come lo usi: il prossimo anno sarà ancora più tuo.")})
    return out


class Api(QObject):
    def __init__(self, year):
        super().__init__()
        self._cards = cards(year)

    @Property("QVariantList", constant=True)
    def cards(self):
        return self._cards


def main(cmd, args):
    year = int(args[0]) if args and args[0].isdigit() else datetime.date.today().year
    return core.run("Year", Api(year))
