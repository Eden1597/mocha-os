"""Mocha TV — cerca film e serie e dice DOVE guardarli in Italia (servizi legali), con i dati di TMDB.

Niente siti pirata: solo il catalogo di TMDB (titolo, trama, locandina) e i servizi su cui il titolo è
disponibile (abbonamento, gratis, noleggio, acquisto). La chiave TMDB è dell'utente:
~/.config/mochaglass/tmdb.key (permessi 600). Va bene sia la «chiave API» (v3) sia il «token di lettura» (v4).
"""
import concurrent.futures
import html
import http.client
import json
import os
import re
import urllib.parse
import urllib.request

import core

KEY_FILE = os.path.join(core.CONF, "tmdb.key")
CACHE = os.path.join(core.HOME, ".cache/mochaglass-tv/tmdb")
API = "https://api.themoviedb.org/3/"
IMG = "https://image.tmdb.org/t/p/"
SIGNUP = "https://www.themoviedb.org/settings/api"

# servizi conosciuti: come si chiamano su TMDB -> dove aprirli. "cerca": indirizzo di ricerca con {q};
# senza "cerca" si apre la pagina del servizio e il titolo va negli appunti.
SERVIZI = [
    (r"^netflix", {"name": "Netflix", "home": "https://www.netflix.com", "cerca": "https://www.netflix.com/search?q={q}"}),
    (r"^amazon prime video|^prime video|^amazon video", {"name": "Prime Video", "home": "https://www.primevideo.com",
                                                          "cerca": "https://www.primevideo.com/search?phrase={q}"}),
    (r"^disney", {"name": "Disney+", "home": "https://www.disneyplus.com"}),
    (r"^rai ?play", {"name": "RaiPlay", "home": "https://www.raiplay.it", "cerca": "https://www.raiplay.it/ricerca.html?q={q}"}),
    (r"^mediaset|^infinity", {"name": "Mediaset Infinity", "home": "https://www.mediasetinfinity.mediaset.it"}),
    (r"^youtube", {"name": "YouTube", "home": "https://www.youtube.com/tv", "cerca": "https://www.youtube.com/results?search_query={q}"}),
]
TIPI = [("flatrate", "Abbonamento"), ("free", "Gratis"), ("ads", "Gratis con pubblicità"), ("rent", "Noleggio"), ("buy", "Acquisto")]


# ------------------------------------------------------------------ chiave
def read_key():
    try:
        return open(KEY_FILE).read().strip()
    except OSError:
        return ""


def save_key(key):
    key = key.strip()
    os.makedirs(os.path.dirname(KEY_FILE), exist_ok=True)
    fd = os.open(KEY_FILE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as fh:
        fh.write(key + "\n")
    os.chmod(KEY_FILE, 0o600)


def valid_shape(key):
    """Chiave API v3 (32 caratteri esadecimali) oppure token di lettura v4 (JWT, inizia con eyJ)."""
    key = key.strip()
    return bool(re.fullmatch(r"[0-9a-fA-F]{32}", key) or re.fullmatch(r"eyJ[\w-]+\.[\w-]+\.[\w-]+", key))


def _get(path, params=None, key=None):
    key = key or read_key()
    if not key:
        raise PermissionError("manca la chiave")
    params = dict(params or {})
    headers = {"Accept": "application/json", "User-Agent": "MochaTV/1.0"}
    if key.startswith("eyJ"):
        headers["Authorization"] = "Bearer " + key
    else:
        params["api_key"] = key
    url = API + path + ("?" + urllib.parse.urlencode(params) if params else "")
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=12) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 401:
            raise PermissionError("chiave non valida")
        raise


def check_key(key):
    """True se TMDB accetta la chiave."""
    try:
        _get("configuration", key=key.strip())
        return True
    except PermissionError:
        return False


# ------------------------------------------------------------------ ricerca
def _year(d):
    return (d or "")[:4]


def parse_results(data, limit=18):
    """Risposta di /search/multi -> solo film e serie, nell'ordine di TMDB."""
    out = []
    for r in data.get("results", []):
        kind = r.get("media_type")
        if kind not in ("movie", "tv"):
            continue
        title = r.get("title") or r.get("name") or ""
        if not title:
            continue
        out.append({
            "id": int(r["id"]), "kind": kind, "name": title,
            "originale": r.get("original_title") or r.get("original_name") or "",
            "year": _year(r.get("release_date") or r.get("first_air_date")),
            "tipo": "Film" if kind == "movie" else "Serie TV",
            "trama": (r.get("overview") or "").strip(),
            "voto": round(float(r.get("vote_average") or 0), 1),
            "poster_path": r.get("poster_path") or "", "backdrop_path": r.get("backdrop_path") or "",
        })
        if len(out) >= limit:
            break
    return out


def _image(path, size):
    """Scarica (una volta) un'immagine di TMDB in cache -> percorso locale ("" se non c'è)."""
    if not path or not re.fullmatch(r"/[\w.-]+\.(jpg|png)", path):
        return ""
    os.makedirs(CACHE, exist_ok=True)
    local = os.path.join(CACHE, size + "-" + path.lstrip("/"))
    if not os.path.exists(local):
        try:
            with urllib.request.urlopen(IMG + size + path, timeout=12) as r:
                data = r.read(5_000_000)
            tmp = local + ".part"
            open(tmp, "wb").write(data)
            os.replace(tmp, local)
        except Exception:
            return ""
    return local


def cerca(testo):
    """-> [{id, kind, name, year, tipo, trama, voto, cover, hero}]"""
    testo = testo.strip()
    if not testo:
        return []
    items = parse_results(_get("search/multi", {"query": testo, "language": "it-IT", "region": "IT",
                                                "include_adult": "false"}))
    with concurrent.futures.ThreadPoolExecutor(8) as ex:
        covers = list(ex.map(lambda it: _image(it["poster_path"], "w342"), items))
        heros = list(ex.map(lambda it: _image(it["backdrop_path"], "w1280"), items))
    for it, c, h in zip(items, covers, heros):
        it["cover"], it["hero"] = c, h
        del it["poster_path"], it["backdrop_path"]
    return items


def servizio(nome_tmdb):
    n = nome_tmdb.lower()
    for pat, s in SERVIZI:
        if re.search(pat, n):
            return s
    return None


def _tua(nome, mie):
    """Una piattaforma aggiunta da te con lo stesso nome (es. «Crunchyroll», «HBO Max»)."""
    n = re.sub(r"[^a-z0-9]", "", nome.lower())
    for p in mie or []:
        m = re.sub(r"[^a-z0-9]", "", (p.get("name") or "").lower())
        if m and n and (m in n or n in m):
            return p
    return None


# ------------------------------------------------------------------ la pagina del film su ogni servizio
# L'API dice solo «è su Disney+»; la pagina «dove guardarlo» dello stesso film ha anche il collegamento diretto.
GENERI = {"flatrate": "guarda", "free": "guarda", "ads": "guarda", "rent": "noleggia", "buy": "acquista"}


def _host(url):
    return (urllib.parse.urlsplit(url).hostname or "").lower()


def _parametri(url):
    return urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)


def _stesso_sito(a, b):
    a, b = _host(a), _host(b)
    return bool(a) and a.split(".")[-2:] == b.split(".")[-2:]


def sistema_link(url, paga=False):
    """Il collegamento pulito -> (indirizzo, pezzo che riconosce il titolo) oppure None."""
    for _ in range(2):                                      # i rimandi pubblicitari portano l'indirizzo vero in «u»
        u = _parametri(url).get("u", [""])[0]
        if u.startswith("https://"):
            url = u
    p = urllib.parse.urlsplit(url)
    host, via = (p.hostname or "").lower(), p.path.rstrip("/")
    if p.scheme != "https" or not via or p.port or p.username or not re.fullmatch(r"([a-z0-9-]+\.)+[a-z]{2,}", host):
        return None
    q = _parametri(url)
    m = re.search(r"/title/(\d+)", via)
    if host.endswith("netflix.com") and m:                  # «watch» parte da solo e riprende da dove eri
        return "https://www.netflix.com/watch/" + m[1], m[1]
    if host.endswith("primevideo.com") and q.get("gti"):
        return "https://app.primevideo.com/detail?gti=" + urllib.parse.quote(q["gti"][0]), q["gti"][0]
    m = re.search(r"/(show|movie)/([0-9a-f-]{36})", via)
    if host.endswith("hbomax.com") and m:                   # la serie, non il primo episodio: così riprende
        return "https://play.hbomax.com/%s/%s" % (m[1], m[2]), m[2]
    if host.endswith("nowtv.it"):
        via = re.sub(r"/seasons/.*", "", via)
    auto = "?autoplay=true" if host.endswith("timvision.it") and not paga else ""
    return "https://" + host + via + auto, via.rsplit("/", 1)[-1]


def parse_vie(pagina):
    """HTML di «dove guardarlo» -> {(guarda|noleggia|acquista, nome del servizio): (indirizzo, chiave)}"""
    out = {}
    for a in re.findall(r"<a\s[^>]*>", pagina):
        h, t = re.search(r'href="(https://[^"]+)"', a), re.search(r'title="([^"]*)"', a)
        if not h or not t:
            continue
        m = re.match(r"(Guarda|Noleggia|Acquista) .* su (.+)$", html.unescape(t[1]))
        vero = _parametri(html.unescape(h[1])).get("r", [""])[0]
        try:
            v = m and vero and sistema_link(vero, paga=m[1] != "Guarda")
        except ValueError:                                  # un indirizzo scritto male non toglie gli altri
            continue
        if v:
            out.setdefault((m[1].lower(), m[2].strip().lower()), v)
    return out


def vie(kind, ident):
    req = urllib.request.Request("https://www.themoviedb.org/%s/%d/watch?locale=IT" % (kind, int(ident)),
                                 headers={"User-Agent": "MochaTV/1.0", "Accept-Language": "it-IT"})
    try:
        with urllib.request.urlopen(req, timeout=6) as r:
            return parse_vie(r.read(3_000_000).decode("utf-8", "replace"))
    except (OSError, ValueError, http.client.HTTPException):  # senza, si apre il servizio e si cerca
        return {}


def parse_providers(data, titolo, paese="IT", mie=None, dirette=None):
    """Risposta di /watch/providers -> [{name, tipo, url, appunti}] (prima abbonamento e gratis)."""
    res = (data.get("results") or {}).get(paese) or {}
    out, visti = [], set()
    q = urllib.parse.quote(titolo)
    for chiave, etichetta in TIPI:
        for p in sorted(res.get(chiave) or [], key=lambda x: x.get("display_priority", 99)):
            nome = p.get("provider_name") or ""
            s = servizio(nome)
            if not s:
                t = _tua(nome, mie)
                if t:
                    s = {"name": t["name"], "home": t["id"]}
            nome_vis = s["name"] if s else nome
            if not nome_vis or (nome_vis, chiave) in visti or any(o["name"] == nome_vis for o in out):
                continue
            visti.add((nome_vis, chiave))
            if s:
                url = s["cerca"].format(q=q) if s.get("cerca") else s["home"]
                appunti = "" if s.get("cerca") else titolo
            else:          # servizio che Mocha TV non conosce: la pagina «dove guardarlo» di TMDB
                url, appunti = res.get("link") or "", ""
            voce = {"name": nome_vis, "tipo": etichetta, "url": url, "appunti": appunti, "noto": bool(s)}
            d = (dirette or {}).get((GENERI[chiave], nome.strip().lower()))
            if d and (not s or _stesso_sito(d[0], s["home"])):
                # ripiego: la ricerca del servizio. Parte da solo quello che è già compreso, mai noleggi e acquisti
                voce.update(url=d[0], chiave=d[1], ripiego=url, noto=True, parte=GENERI[chiave] == "guarda")
            out.append(voce)
    return out


def dove(kind, ident, titolo, mie=None):
    if kind not in ("movie", "tv"):
        return []
    with concurrent.futures.ThreadPoolExecutor(1) as ex:
        v = ex.submit(vie, kind, ident)
        data = _get("%s/%d/watch/providers" % (kind, int(ident)))
        return parse_providers(data, titolo, mie=mie, dirette=v.result())
