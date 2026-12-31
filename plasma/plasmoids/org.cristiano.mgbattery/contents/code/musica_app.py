#!/usr/bin/env python3
"""Mocha OS — l'app musicale predefinita del widget Musica.


  musica_app.py elenco            -> [{id, name, icon}] app per musica/video installate
  musica_app.py scegli <id>       -> la rende l'app predefinita ("auto" = decide Mocha, "" = nessuna)
  musica_app.py attuale           -> {id, name, dove}: l'app in uso (scelta o automatica) e dove si aprono i brani
  musica_app.py avvia             -> se l'app suona gia' fa Play; se no la apre in sottofondo (ridotta) e prova Play
  musica_app.py risultati <testo> -> brani/album/playlist/artisti dal catalogo (musica_ricerca.py)
  musica_app.py suona <v> [list] [titolo] [artista]
                                  -> lo fa suonare nell'app in uso. Flow: ponte locale, senza mostrarla. Deezer: trova lo
                                     stesso brano nel suo catalogo e lo apre lì. Spotify: trova lo stesso brano, album o
                                     artista (musica_spotify.py) e lo fa partire senza mostrarla; se non lo trova apre la
                                     sua ricerca già scritta. Haruna e mpv: il video di YouTube.
                                     Le altre: YouTube Music nel browser
L'app scelta sta in ~/.config/mochaglass/widget-musica.json ({"app": "<desktop id>"}), scritto da Mocha Studio o dal widget.
"auto" o file mancante = la prima installata tra le app note; "" = nessuna, il widget comanda solo quello che già suona."""
import configparser, glob, json, os, shutil, subprocess, sys, time, urllib.parse, urllib.request
sys.path.append(os.path.expanduser("~/.local/share/mochaglass-lingue"))
from lingua import trad  # noqa: E402

CONF = os.path.expanduser("~/.config/mochaglass/widget-musica.json")
DIRS = ["/usr/share/applications", "/var/lib/flatpak/exports/share/applications",
        os.path.expanduser("~/.local/share/flatpak/exports/share/applications"), os.path.expanduser("~/.local/share/applications")]
# app note anche se nel .desktop non si dicono "audio" (Flow si dichiara solo "Network")
KNOWN = ("flow", "spotify", "youtube", "music", "tidal", "deezer", "strawberry", "elisa", "rhythmbox", "lollypop",
         "amberol", "vlc", "mpv", "haruna", "clementine", "audacious", "cider", "plexamp", "jellyfin", "feishin")
# in automatico: prima le app fatte per la musica in rete, poi i lettori dei propri file
PREFERITE = ("flow", "spotify", "deezer", "tidal", "youtube", "cider", "feishin", "plexamp", "strawberry", "elisa",
             "rhythmbox", "lollypop", "amberol", "clementine", "audacious", "haruna", "mpv", "vlc")


def _entries():
    seen = {}
    for d in DIRS:
        for f in sorted(glob.glob(os.path.join(d, "*.desktop"))):
            did = os.path.basename(f)[:-8]
            cp = configparser.ConfigParser(interpolation=None, strict=False)
            try:
                cp.read(f, encoding="utf-8")
                e = cp["Desktop Entry"]
            except Exception:
                continue
            if e.get("NoDisplay", "false") == "true" or e.get("Hidden", "false") == "true" or e.get("Type") != "Application":
                continue
            cats = set(e.get("Categories", "").split(";"))        # parole intere: «AudioVideo» da sola la dice anche chi trasmette lo schermo
            name = e.get("Name", did)
            low = (did + " " + name + " " + e.get("Exec", "")).lower()
            media = ("Audio" in cats or ("Player" in cats and cats & {"Video", "AudioVideo"})) and "Settings" not in cats and "Mixer" not in cats
            if did.startswith("mochaglass"):
                continue
            if media or any(k in low.split("/")[-1] or k in name.lower().split() for k in KNOWN):
                seen[did] = {"id": did, "name": name, "exec": e.get("Exec", ""), "wm": e.get("StartupWMClass", ""), "mime": e.get("MimeType", ""), "icon": e.get("Icon", "")}
    return sorted(seen.values(), key=lambda x: x["name"].lower())


def elenco():
    return [{"id": a["id"], "name": a["name"], "icon": a["icon"]} for a in _entries()]


def _scrivi(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".tmp", "w") as fh:
        json.dump(d, fh, ensure_ascii=False, indent=1)
    os.replace(p + ".tmp", p)


def scegli(did):
    """Vale subito per il widget, e Studio la ritrova: altrimenti al prossimo «Applica» rimetterebbe la sua."""
    if did not in ("auto", "") and did not in [a["id"] for a in _entries()]:
        return {"ok": False}
    studio = os.path.join(os.path.dirname(CONF), "studio/current.json")
    try:
        with open(studio) as fh:
            d = json.load(fh)
        for k in ("values", "saved", "applied"):
            if isinstance(d.get(k), dict):
                d[k].pop("wid.music.app", None)
                if did != "auto":                        # «auto» è il valore di serie: Studio non lo scrive
                    d[k]["wid.music.app"] = did
        _scrivi(studio, d)
    except (OSError, ValueError, AttributeError):
        pass                                             # Studio mai aperto: basta il file del widget
    _scrivi(CONF, {"app": did})
    return {"ok": True}


def scelta():
    try:
        return json.load(open(CONF)).get("app", "auto")
    except Exception:
        return "auto"


def _e(app, *nomi):
    """L'app è una di queste? (dal nome o dall'identificativo)"""
    t = ((app or {}).get("id", "") + " " + (app or {}).get("name", "")).lower()
    return any(n in t for n in nomi)


def _app(did=None):
    did = scelta() if did is None else did
    if not did:
        return None
    tutte = _entries()
    trovata = next((a for a in tutte if a["id"] == did), None)
    if trovata:
        return trovata
    # "auto", o l'app scelta è stata tolta: meglio quella automatica che un widget fermo
    return next((a for p in PREFERITE for a in tutte if _e(a, p)), None)


def attuale():
    app = _app()
    if not app:
        return {"id": "", "name": "", "dove": trad("YouTube Music nel browser")}
    nome = app["name"].removesuffix(" Beta")
    diretta = _e(app, "flow", "spotify", "deezer") or (_e(app, "haruna", "mpv") and shutil.which("yt-dlp"))
    return {"id": app["id"], "name": nome, "dove": nome if diretta else trad("YouTube Music nel browser")}


def _bus():
    import dbus
    return dbus.SessionBus()


def _player(app):
    """Il lettore MPRIS dell'app, se c'e' (cercato per nome del .desktop o per nome dell'app)."""
    bus = _bus()
    keys = {app["id"].lower(), app["name"].lower(), (app["wm"] or "").lower(),
            os.path.basename(app["exec"].split()[0].strip('"')).lower() if app["exec"] else ""} - {""}
    for name in bus.list_names():
        if not str(name).startswith("org.mpris.MediaPlayer2."):
            continue
        try:
            o = bus.get_object(name, "/org/mpris/MediaPlayer2")
            props = __import__("dbus").Interface(o, "org.freedesktop.DBus.Properties")
            ident = str(props.Get("org.mpris.MediaPlayer2", "Identity")).lower()
            try:
                de = str(props.Get("org.mpris.MediaPlayer2", "DesktopEntry")).lower()
            except Exception:
                de = ""
        except Exception:
            continue
        tail = str(name).split(".")[3].lower() if str(name).count(".") >= 3 else ""
        if keys & {ident, de, tail} or any(k in ident for k in keys if len(k) > 3):
            return o
    return None


def _call(o, method, *a):
    import dbus
    getattr(dbus.Interface(o, "org.mpris.MediaPlayer2.Player"), method)(*a)


# L'app parte nascosta: trasparente E ridotta a icona (solo ridotta si vedeva l'animazione della lampada).
# Lo script resta caricato: quando poi apri tu la finestra, torna visibile.
KWIN_TIENI = """
const cls = %s;                          // l'app può chiamarsi in più modi (vedi _classi)
const fino = Date.now() + %d * 1000;      // per questi secondi l'app non può comparire da sola
const giaAperta = %s;
function tieni(w) {
    if (!w || cls.indexOf((w.resourceClass + "").toLowerCase()) < 0 || !w.normalWindow) return;
    if (!w.minimized && giaAperta && w.opacity > 0.5) return;     // era già a schermo: la lascio dov'è
    w.opacity = 0;
    w.minimized = true;
    w.minimizedChanged.connect(function () {
        if (w.minimized) return;
        if (Date.now() < fino) w.minimized = true;      // l'app ha provato a mostrarsi da sola
        else w.opacity = 1;                             // l'hai aperta tu
    });
}
workspace.windowList().forEach(tieni);
workspace.windowAdded.connect(tieni);
"""

# Il contrario: l'app era nascosta ma adesso va vista
KWIN_MOSTRA = """
workspace.windowList().forEach(function (w) {
    if (%s.indexOf((w.resourceClass + "").toLowerCase()) < 0 || !w.normalWindow) return;
    w.opacity = 1;
    w.minimized = false;
});
"""

FLOW_PORTE = (47893, 47894, 47895)


def _classi(app):
    """I nomi che la finestra dell'app può avere per KWin: Spotify dichiara «spotify» ma in Wayland è «com.spotify.Client»."""
    exe = os.path.basename(app["exec"].split()[0].strip('"')) if app.get("exec") else ""
    return json.dumps(sorted({x.lower() for x in (app.get("wm"), app.get("id"), exe) if x and x != "flatpak"}))


def _kwin(js, nome, secondi):
    path = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), nome + ".js")
    open(path, "w").write(js)
    q = ["gdbus", "call", "--session", "--dest", "org.kde.KWin", "--object-path", "/Scripting", "--method"]
    subprocess.run(q + ["org.kde.kwin.Scripting.unloadScript", nome], capture_output=True)
    subprocess.run(q + ["org.kde.kwin.Scripting.loadScript", path, nome], capture_output=True)
    subprocess.run(q + ["org.kde.kwin.Scripting.start"], capture_output=True)
    if secondi:
        subprocess.Popen(["sh", "-c", "sleep %d; %s org.kde.kwin.Scripting.unloadScript %s >/dev/null 2>&1"
                          % (secondi, " ".join(q), nome)], start_new_session=True)


def _suona_ora(cls):
    """L'app sta davvero suonando? (un flusso audio attivo dell'app)"""
    try:
        out = subprocess.run(["pactl", "list", "sink-inputs"], capture_output=True, text=True, timeout=3,
                             env=dict(os.environ, LC_ALL="C")).stdout       # in italiano l'intestazione cambia
    except Exception:
        return False
    for blk in out.split("Sink Input #")[1:]:
        if ('application.name = "%s"' % cls) in blk.lower() and "corked: no" in blk.lower():
            return True
    return False


def _flow(percorso):
    """Chiede a Flow (già aperto) di fare qualcosa tramite il suo ponte locale."""
    import urllib.request
    for porta in FLOW_PORTE:
        try:
            with urllib.request.urlopen("http://127.0.0.1:%d/flow/%s" % (porta, percorso), timeout=2) as r:
                if json.load(r).get("app", "flow") == "flow":
                    return True
        except Exception:
            continue
    return False


def _pulito(t):
    """Titolo senza le code che sviano la ricerca: «(Official Video)», «[Remastered 2011]», «feat. …»."""
    import re
    t = re.sub(r"[(\[][^)\]]*(official|video|audio|lyric|remaster|visual|hd|4k)[^)\]]*[)\]]", "", t, flags=re.I)
    return re.sub(r"\s+(feat|ft)\.? .*$", "", t, flags=re.I).strip()


def _deezer(titolo, artista, raccolta):
    """Lo stesso brano (o album) nel catalogo pubblico di Deezer: "track/123", o "" se non c'è."""
    q = (_pulito(titolo) + " " + artista).strip()
    tipo = "album" if raccolta else "track"
    try:
        u = "https://api.deezer.com/search/%s?limit=1&q=%s" % (tipo, urllib.parse.quote(q))
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=6) as r:
            d = json.load(r).get("data") or []
        return "%s/%s" % (tipo, d[0]["id"]) if d else ""
    except Exception:
        return ""


def _apri(app, uri):
    subprocess.Popen(["gtk-launch", app["id"], uri], start_new_session=True,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _play_tra_poco(app, secondi=12):
    """Alcune app aprono il brano ma restano in pausa: appena si presentano come lettore, Play."""
    for _ in range(secondi * 2):
        time.sleep(0.5)
        try:
            o = _player(app)
            if o:
                import dbus
                st = dbus.Interface(o, "org.freedesktop.DBus.Properties").Get("org.mpris.MediaPlayer2.Player", "PlaybackStatus")
                if str(st) != "Playing":
                    _call(o, "Play")
                return True
        except Exception:
            pass
    return False


def _stato(app):
    """(stato, brano) del lettore dell'app; ("", "") se non c'è ancora."""
    try:
        import dbus
        p = dbus.Interface(_player(app), "org.freedesktop.DBus.Properties")
        return (str(p.Get("org.mpris.MediaPlayer2.Player", "PlaybackStatus")),
                str(p.Get("org.mpris.MediaPlayer2.Player", "Metadata").get("mpris:trackid", "")))
    except Exception:
        return "", ""


def _parte(app, uri, prima, secondi):
    """Aspetta che `uri` suoni davvero: il brano chiesto, oppure (album, artista, versione sostituita) uno diverso da `prima`.
    Appena avviata, l'app si presenta come lettore prima di essere pronta e la richiesta va persa: la si ripete."""
    ident = uri.rsplit(":", 1)[-1]
    inizio = chiesto = time.time()
    while time.time() - inizio < secondi:
        time.sleep(0.25)
        stato, ora = _stato(app)
        if stato == "Playing" and ora and (ora.endswith(ident) or ora != prima
                                           or (":track:" not in uri and time.time() - inizio > 2)):
            return True
        if stato and stato != "Playing" and time.time() - chiesto > 2:
            chiesto = time.time()
            try:
                _call(_player(app), "OpenUri", uri)
            except Exception:
                pass
    return False


def _spotify(app, titolo, artista, lista):
    """Fa partire in Spotify, senza mostrarlo, il brano (o l'album, l'artista, la playlist: `lista`) scelto nella ricerca."""
    import musica_ricerca, musica_spotify
    titolo = _pulito(titolo)
    if lista.startswith("RDAO"):                                   # radio di un artista: il titolo è il suo nome
        artista, uris = "", musica_spotify.artista(titolo)
    elif lista:
        primi = musica_ricerca.brani(lista)
        coppie = [(x["artista"], _pulito(x["titolo"])) for x in primi]
        uris = musica_spotify.album(titolo, artista, coppie) if lista.startswith("OLAK") else []
        if not uris:                                               # le playlist di YouTube su Spotify non ci sono:
            uris = next((u for a, t in coppie[:2] for u in [musica_spotify.brano(t, a)] if u), [])      # parte dal primo brano
    else:
        uris = musica_spotify.brano(titolo, artista)
    for n, uri in enumerate(uris[:3]):
        aperta = _player(app)
        _kwin(KWIN_TIENI % (_classi(app), 8 if aperta else 30, "true" if aperta else "false"), "mocha-musica-tieni", 0)
        prima = _stato(app)[1]
        if aperta:
            _call(aperta, "OpenUri", uri)
        else:
            _apri(app, uri)
        if _parte(app, uri, prima, 5 if aperta else 20):
            return {"ok": True, "come": "spotify", "uri": uri}
    # non trovato, o Spotify non lo suona (per esempio manca l'accesso): si vede, con la ricerca già scritta
    _kwin(KWIN_MOSTRA % _classi(app), "mocha-musica-tieni", 0)
    uri = "spotify:search:" + urllib.parse.quote((titolo + " " + artista).strip())
    o = _player(app)
    if o:
        import dbus
        _call(o, "OpenUri", uri)
        dbus.Interface(o, "org.mpris.MediaPlayer2").Raise()
    else:
        _apri(app, uri)
    return {"ok": True, "come": "ricerca"}


def suona(v="", lista="", titolo="", artista=""):
    """Fa suonare un risultato della ricerca nell'app in uso."""
    import musica_ricerca
    app = _app() or {}
    raccolta = bool(lista and not v)
    if _e(app, "spotify") and titolo:
        return _spotify(app, titolo, artista, lista if raccolta else "")
    if _e(app, "deezer") and titolo:
        cosa = _deezer(titolo, artista, raccolta)
        if cosa:
            if "x-scheme-handler/deezer" in app.get("mime", ""):
                _apri(app, "deezer://www.deezer.com/%s?autoplay=true" % cosa)
                _play_tra_poco(app)
                return {"ok": True, "come": "deezer"}
            subprocess.Popen(["xdg-open", "https://www.deezer.com/" + cosa], start_new_session=True)
            return {"ok": True, "come": "link"}
    if _e(app, "haruna", "mpv") and shutil.which("yt-dlp"):
        if not v and lista:
            v = musica_ricerca.primo_brano(lista)
        if v:
            _apri(app, "https://www.youtube.com/watch?v=" + v)
            return {"ok": True, "come": "video"}
    if not _e(app, "flow"):
        # le altre app non accettano un brano da fuori: YouTube Music nel browser, che il widget poi comanda
        url = "https://music.youtube.com/watch?v=%s%s" % (v, "&list=" + lista if lista else "") if v \
            else "https://music.youtube.com/playlist?list=" + lista
        subprocess.Popen(["xdg-open", url], start_new_session=True)
        return {"ok": True, "come": "link"}
    if not v and lista:
        v = musica_ricerca.primo_brano(lista)
    if not v:
        return {"ok": False, "motivo": trad("niente da suonare")}
    cls = (app.get("wm") or "flow").lower()
    aperta = _flow("ping")
    _kwin(KWIN_TIENI % (_classi(app), 8 if aperta else 30, "true" if aperta else "false"), "mocha-musica-tieni", 0)
    if not aperta:
        subprocess.Popen(["gtk-launch", app["id"]], start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(40):
            time.sleep(0.5)
            if _flow("ping"):
                time.sleep(1.5)        # il ponte risponde prima che l'interfaccia sia pronta
                break
        else:
            return {"ok": False, "motivo": trad("Flow non risponde")}
    q = "v=" + v + ("&list=" + lista if lista else "")
    if aperta:
        return {"ok": _flow("music?" + q), "come": "flow"}
    # appena avviata il ponte risponde prima che il lettore sia pronto e la richiesta andava persa:
    # la ripeto finché il brano non parte davvero (fino a ~25 s)
    for i in range(12):
        _flow("music?" + q)
        for _ in range(8):
            time.sleep(0.25)
            if _suona_ora(cls):
                return {"ok": True, "come": "flow", "tentativi": i + 1}
    return {"ok": False, "motivo": trad("Flow non ha fatto partire il brano")}


def risultati(testo):
    import musica_ricerca
    return musica_ricerca.risultati(testo)


def avvia():
    app = _app()
    if not app:
        subprocess.Popen(["notify-send", "-a", "Mocha OS", "-i", "audio-x-generic", trad("Musica"),
                          trad("Nessuna app musicale: installane una dal Benvenuto o da Discover, il widget la usa da solo")])
        return {"ok": False, "motivo": trad("nessuna app scelta")}
    o = _player(app)
    if o:
        _call(o, "Play")
        return {"ok": True, "come": "play"}
    _kwin(KWIN_TIENI % (_classi(app), 30, "false"), "mocha-musica-tieni", 0)
    subprocess.Popen(["gtk-launch", app["id"]], start_new_session=True,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(40):            # fino a 20 s: appena l'app si presenta come lettore, Play
        time.sleep(0.5)
        o = _player(app)
        if o:
            try:
                _call(o, "Play")
            except Exception:
                pass
            return {"ok": True, "come": "avviata"}
    return {"ok": True, "come": "aperta"}   # app avviata: alcune (es. Flow) diventano lettore solo quando suonano


if __name__ == "__main__":
    a = sys.argv[1:] or ["elenco"]
    if a[0] == "elenco":
        print(json.dumps(elenco(), ensure_ascii=False))
    elif a[0] == "scegli":
        print(json.dumps(scegli(a[1] if len(a) > 1 else "auto")))
    elif a[0] == "attuale":
        print(json.dumps(attuale(), ensure_ascii=False))
    elif a[0] == "avvia":
        print(json.dumps(avvia()))
    elif a[0] == "risultati":
        print(json.dumps(risultati(" ".join(a[1:])), ensure_ascii=False))
    elif a[0] == "suona":
        print(json.dumps(suona(*(a[1:5] + [""] * 4)[:4])))
