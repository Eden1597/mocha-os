"""Mocha OS — trova un brano, un album o un artista su Spotify, senza account.

Spotify suona subito quello che gli si indica, ma vuole il suo identificativo e la sua ricerca lo dà solo con un account.
Lo si ricava dal titolo e dall'artista, in ordine:
  1. ListenBrainz (catalogo pubblico fatto per questo; non ha i brani più recenti)
  2. i brani più ascoltati nella pagina pubblica dell'artista su Spotify
  3. MusicBrainz (singolo o album con quel nome)
Escono solo titolo e artista. trova(...) -> ["spotify:track:…", …] dal migliore, [] se non c'è.
"""
import html, json, re, time, unicodedata, urllib.error, urllib.parse, urllib.request

LB = "https://labs.api.listenbrainz.org/spotify-id-from-metadata/json"
MB = "https://musicbrainz.org/ws/2/release"
DZ = "https://api.deezer.com/"
SP = "https://open.spotify.com/"


def _get(url, dati=None, attesa=6):
    h = {"User-Agent": "Mozilla/5.0"}
    if "musicbrainz" in url:
        h["User-Agent"] = "MochaOS-widget/1.2"
    if dati is not None:
        dati, h["Content-Type"] = json.dumps(dati).encode(), "application/json"
    with urllib.request.urlopen(urllib.request.Request(url, dati, h), timeout=attesa) as r:
        return r.read().decode("utf-8", "replace")


def _norm(t):
    t = "".join(c for c in unicodedata.normalize("NFKD", (t or "").lower()) if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^\w]+", " ", t).split())


def _simile(a, b):
    """Stesso titolo, a meno di accenti e di code come «- Remastered 2011»."""
    a, b = _norm(a), _norm(b)
    return bool(a and b) and (a == b or a.startswith(b + " ") or b.startswith(a + " "))


def _artisti(artista):
    """Il nome intero e, se sono in più d'uno, il primo: «Lady Gaga e Bruno Mars» -> anche «Lady Gaga»."""
    primo = re.split(r"\s+(?:e|&|feat\.?|ft\.?|x)\s+|,\s*", artista, maxsplit=1)[0].strip()
    return [artista] + ([primo] if primo and primo != artista else [])


def _listenbrainz(coppie):
    """[(artista, titolo)] -> per ognuna la lista degli identificativi dei brani."""
    if not coppie:
        return []
    d = json.loads(_get(LB, [{"artist_name": a, "release_name": "", "track_name": t} for a, t in coppie]))
    return [x.get("spotify_track_ids") or [] for x in d]


def _scheda(brano):
    """Dalla pagina pubblica del brano: album e artisti, {"album": id, "nome_album": …, "artisti": [(id, nome)]}."""
    p = _get(SP + "track/" + brano)
    def meta(nome):
        return [html.unescape(x) for x in re.findall(r'<meta (?:name|property)="%s" content="([^"]*)"' % re.escape(nome), p)]
    ids = [x.rsplit("/", 1)[-1] for x in meta("music:musician")]
    nomi = meta("music:musician_description")
    nomi = nomi if len(nomi) == len(ids) else [x.strip() for x in (nomi or [""])[0].split(",")]
    descr = (meta("og:description") or [""])[0].split(" · ")
    return {"album": (meta("music:album") or [""])[0].rsplit("/", 1)[-1], "nome_album": descr[1] if len(descr) > 1 else "",
            "artisti": list(zip(ids, nomi))}


def _artista(nome):
    """Identificativo dell'artista: si parte dai suoi brani più noti (Deezer) e si guarda di chi sono su Spotify."""
    trovati = json.loads(_get(DZ + "search/artist?limit=1&q=" + urllib.parse.quote(nome))).get("data") or []
    if not trovati or not _simile(trovati[0]["name"], nome):
        return ""
    top = json.loads(_get(DZ + "artist/%s/top?limit=40" % trovati[0]["id"])).get("data") or []
    for ids in [i for i in _listenbrainz([(trovati[0]["name"], x["title"]) for x in top]) if i][:3]:
        for i, n in _scheda(ids[0])["artisti"]:
            if _norm(n) == _norm(trovati[0]["name"]):
                return i
    return ""


def _piu_ascoltati(artista):
    """[(uri, titolo)] dalla pagina da incorporare dell'artista."""
    p = _get(SP + "embed/artist/" + artista)
    m = re.search(r'__NEXT_DATA__"[^>]*>(.*?)</script>', p, re.S)
    pila = [json.loads(m.group(1))] if m else []
    while pila:
        n = pila.pop()
        if isinstance(n, dict):
            if isinstance(n.get("trackList"), list):
                return [(x.get("uri", ""), x.get("title", "")) for x in n["trackList"]]
            pila.extend(n.values())
        elif isinstance(n, list):
            pila.extend(n)
    return []


def _musicbrainz(titolo, artista):
    """Il singolo o l'album con quel nome. Il servizio è spesso occupato: pochi tentativi, poi si lascia perdere."""
    fine = time.time() + 7
    def leggi(url):
        while time.time() < fine:
            try:
                return json.loads(_get(url, attesa=4))
            except urllib.error.HTTPError as e:
                if e.code != 503:
                    raise
                time.sleep(1.1)
        return {}
    q = 'release:"%s" AND artist:"%s"' % (titolo.replace('"', " "), artista.replace('"', " "))
    for r in (leggi(MB + "?fmt=json&limit=4&query=" + urllib.parse.quote(q)).get("releases") or []):
        if not _simile(r.get("title"), titolo):
            continue
        for x in leggi(MB + "/%s?inc=url-rels&fmt=json" % r["id"]).get("relations") or []:
            m = re.search(r"open\.spotify\.com/album/(\w+)", x.get("url", {}).get("resource", ""))
            if m:
                return ["spotify:album:" + m.group(1)]
    return []


def _prova(f, *a):
    """Una fonte che non risponde non deve fermare le altre."""
    try:
        return f(*a)
    except Exception:
        return None


def brano(titolo, artista):
    nomi = _artisti(artista)
    for ids in _prova(_listenbrainz, [(a, titolo) for a in nomi]) or []:
        if ids:
            return ["spotify:track:" + i for i in ids]
    a = _prova(_artista, nomi[-1])
    uguali = [u for u, t in (_prova(_piu_ascoltati, a) if a else None) or [] if u.startswith("spotify:track:") and _simile(t, titolo)]
    return uguali[:2] or _prova(_musicbrainz, titolo, nomi[-1]) or []


def album(titolo, artista, brani):
    """`brani`: [(titolo, artista)] dei primi brani dell'album; dalla scheda di uno di questi si risale all'album."""
    quasi = []                                        # «Bollicine» quando si cercava «Bollicine 40° RPLAY Special Edition»
    for ids in _prova(_listenbrainz, brani[:4]) or []:
        for i in ids[:4]:
            s = _prova(_scheda, i)
            if s and s["album"] and _norm(s["nome_album"]) == _norm(titolo):
                return ["spotify:album:" + s["album"]]
            if s and s["album"] and _simile(s["nome_album"], titolo):
                quasi.append("spotify:album:" + s["album"])
    return quasi[:1] or _prova(_musicbrainz, titolo, _artisti(artista)[-1]) or []


def artista(nome):
    i = _prova(_artista, nome)
    return ["spotify:artist:" + i] if i else []
