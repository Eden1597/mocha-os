#!/usr/bin/env python3
"""Mocha OS — dati per il menu «Momenti» (menu in alto a sinistra).

Stampa un JSON con:
  momento/saluto  fascia del giorno (Mattina, Pomeriggio, Sera, Notte)
  modo            Modalità attiva di Mocha OS, se c'è
  gioco           ultimo gioco Steam avviato {nome, appid, img, quando}
  musica          ultimo brano ascoltato {titolo, artista, art, quando}
  app             le app che usi di più in questa fascia oraria (ultimi 45 giorni) [{id, nome, icona}]
"""
import configparser, glob, json, os, sqlite3, sys, time
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

HOME = os.path.expanduser("~")
sys.path.insert(0, os.path.join(HOME, ".local/share/mochaglass-tools"))
FASCE = [(5, 12, trad("Mattina"), trad("Buongiorno")), (12, 18, trad("Pomeriggio"), trad("Buon pomeriggio")),
         (18, 23, trad("Sera"), trad("Buonasera")), (23, 29, trad("Notte"), trad("Buonanotte"))]
DIRS = [os.path.join(HOME, ".local/share/applications"), "/usr/share/applications",      # prima i lanciatori nostri: vincono anche nel menu
        "/var/lib/flatpak/exports/share/applications", os.path.join(HOME, ".local/share/flatpak/exports/share/applications")]
NASCOSTE = ("org.kde.krunner", "org.kde.plasmashell", "org.kde.kmenuedit", "kcm_", "org.kde.systemsettings")


def fascia(h=None):
    h = time.localtime().tm_hour if h is None else h
    hh = h + 24 if h < 5 else h
    for a, b, nome, saluto in FASCE:
        if a <= hh < b:
            return a, b, nome, saluto
    return FASCE[0]


def quando(t):
    d = time.time() - t
    if d < 3600:
        return trad("poco fa")
    if d < 86400:
        return trad("oggi") if time.localtime(t).tm_yday == time.localtime().tm_yday else trad("ieri")
    if d < 2 * 86400:
        return trad("ieri")
    return trad("%d giorni fa") % int(d // 86400)


def desktop(did):
    for d in DIRS:
        p = os.path.join(d, did)
        if os.path.exists(p):
            cp = configparser.ConfigParser(interpolation=None, strict=False)
            try:
                cp.read(p, encoding="utf-8")
                e = cp["Desktop Entry"]
            except Exception:
                return None
            if e.get("NoDisplay", "false") == "true" or e.get("Hidden", "false") == "true":
                return None
            return {"id": did, "nome": e.get("Name[it]", e.get("Name", did)), "icona": e.get("Icon", "application-x-executable")}
    return None


# utente appena arrivato: il menu non può essere vuoto
PER_INIZIARE = ["org.mozilla.firefox.desktop", "org.kde.dolphin.desktop", "mochaglass-store.desktop", "systemsettings.desktop",
                "mochaglass-studio.desktop", "mochaglass-benvenuto.desktop"]


def per_iniziare():
    return [d for d in map(desktop, PER_INIZIARE) if d]


def app_della_fascia(n=6):
    a, b, _, _ = fascia()
    db_path = os.path.join(HOME, ".local/share/kactivitymanagerd/resources/database")
    try:
        db = sqlite3.connect("file:%s?mode=ro" % db_path, uri=True, timeout=1)
        rows = db.execute("SELECT targettedResource, start FROM ResourceEvent WHERE targettedResource LIKE 'applications:%' "
                          "AND start > ?", (int(time.time()) - 45 * 86400,)).fetchall()
    except Exception:
        rows = []
    peso = {}
    for res, start in rows:
        h = time.localtime(start).tm_hour
        hh = h + 24 if h < 5 else h
        dentro = a <= hh < b
        did = res.split(":", 1)[1]
        if any(did.startswith(x) for x in NASCOSTE):
            continue
        # conta soprattutto l'uso in questa fascia, un po' anche il resto; i giorni recenti pesano di più
        eta = (time.time() - start) / 86400
        peso[did] = peso.get(did, 0) + (1.0 if dentro else 0.25) * (1.0 / (1 + eta / 14))
    out = []
    for did, _ in sorted(peso.items(), key=lambda x: -x[1]):
        d = desktop(did)
        if d:
            out.append(d)
        if len(out) >= n:
            break
    return out


def gioco():
    try:
        import steamlib
        pl = steamlib.played()
        names = steamlib.appinfo_names()
    except Exception:
        return None
    best = None
    for appid, (lp, mins) in pl.items():
        name, typ = names.get(appid, ("", ""))
        if not lp or not name or steamlib.TOOLS.search(name) or (typ and typ not in ("game", "demo", "mod")):
            continue
        if not best or lp > best[1]:
            best = (appid, lp, name)
    if not best:
        return None
    appid, lp, name = best
    return {"nome": name, "appid": appid, "quando": quando(lp),
            "img": steamlib.cover(appid, "header") or steamlib.cover(appid)}


def musica():
    d = os.path.join(HOME, ".local/state/mochaglass-tools/musica")
    for f in sorted(glob.glob(os.path.join(d, "*.json")), reverse=True):
        try:
            items = json.load(open(f))
        except Exception:
            continue
        items = [x for x in items if x.get("artist") or x.get("art")]      # senza autore né copertina è una pagina del browser, non un brano
        if items:
            m = items[-1]
            return {"titolo": m.get("title", ""), "artista": m.get("artist", ""), "art": m.get("art", ""), "quando": quando(m.get("t", 0))}
    return None


def modo():
    """Titolo della Modalità attiva (Relax, Gioco…), se il suo servizio sta girando."""
    try:
        sys.path.insert(0, os.path.join(HOME, ".local/share/mochaglass-modes"))
        import modes
        st = json.load(open(os.path.join(HOME, ".local/state/mochaglass-mode.json")))
        m = st.get("mode")
        if m and modes.running():
            return modes.MODES.get(m, {}).get("title", "")
    except Exception:
        pass
    return ""


def main():
    _, _, nome, saluto = fascia()
    app = app_della_fascia()
    inizio = len(app) < 3               # troppo poche per dire qualcosa: le prime da provare
    if inizio:
        miei = {x["id"] for x in app}      # prima le tue, poi quelle da provare
        app = (app + [x for x in per_iniziare() if x["id"] not in miei])[:6]
    print(json.dumps({"momento": nome, "saluto": saluto, "modo": modo(), "gioco": gioco(),
                      "musica": musica(), "app": app, "inizio": inizio}, ensure_ascii=False))


if __name__ == "__main__":
    main()
