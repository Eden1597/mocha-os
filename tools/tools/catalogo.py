"""Mocha TV — cerca film e serie e dice DOVE guardarli in Italia (servizi legali), con i dati di TMDB.

Niente siti pirata: solo il catalogo di TMDB (titolo, trama, locandina) e i servizi su cui il titolo è
disponibile (abbonamento, gratis, noleggio, acquisto). La chiave TMDB è dell'utente:
~/.config/mochaglass/tmdb.key (permessi 600). Va bene sia la «chiave API» (v3) sia il «token di lettura» (v4).
"""
import base64
import concurrent.futures
import html
import http.client
import json
import os
import re
import sys
import urllib.parse
import urllib.request

import core
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import CODICE, PAESE, trad  # noqa: E402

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
TIPI = [("flatrate", trad("Abbonamento")), ("free", trad("Gratis")), ("ads", trad("Gratis con pubblicità")), ("rent", trad("Noleggio")), ("buy", trad("Acquisto"))]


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
        raise PermissionError(trad("manca la chiave"))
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
            raise PermissionError(trad("chiave non valida"))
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
            "tipo": trad("Film") if kind == "movie" else trad("Serie TV"),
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
    items = parse_results(_get("search/multi", {"query": testo, "language": CODICE, "region": PAESE,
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


def sistema_link(url, paga=False, serie=False):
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
    if host.endswith("netflix.com") and m:                  # un film con «watch» parte da solo e riprende; una serie si
        return "https://www.netflix.com/%s/%s" % ("title" if serie else "watch", m[1]), m[1]    # riprende dalla sua pagina
    if host.endswith("primevideo.com") and q.get("gti"):
        return "https://app.primevideo.com/detail?gti=" + urllib.parse.quote(q["gti"][0]), q["gti"][0]
    m = re.search(r"/(show|movie)/([0-9a-f-]{36})", via)
    if host.endswith("hbomax.com") and m:                   # la serie, non il primo episodio: così riprende
        return "https://play.hbomax.com/%s/%s" % (m[1], m[2]), m[2]
    if host.endswith("nowtv.it"):
        via = re.sub(r"/seasons/.*", "", via)
    auto = "?autoplay=true" if host.endswith("timvision.it") and not paga and not serie else ""
    return "https://" + host + via + auto, via.rsplit("/", 1)[-1]


def _contesto(cx):
    """JustWatch mette servizio e tipo (abbonamento, noleggio...) in chiaro dentro «cx» -> (nome, tipo) o ("", "")"""
    try:
        for d in json.loads(base64.urlsafe_b64decode(cx + "=" * (-len(cx) % 4)))["data"]:
            if d["data"].get("monetizationType"):
                return str(d["data"].get("provider") or ""), str(d["data"]["monetizationType"])
    except (ValueError, KeyError, TypeError, AttributeError):
        pass
    return "", ""


def parse_vie(pagina, serie=False):
    """HTML di «dove guardarlo» -> {(guarda|noleggia|acquista, nome del servizio): (indirizzo, chiave)}

    Il servizio e il tipo si leggono dal dato di JustWatch; la scritta («Guarda X su Y»: era in title, dal 12/2026 in
    aria-label) serve di riserva. Se i due non sono d'accordo vince quello a pagamento: non parte da solo."""
    out = {}
    for a in re.findall(r"<a\s[^>]*>", pagina):
        h = re.search(r'\shref="(https://[^"]+)"', a)
        try:
            q = _parametri(html.unescape(h[1])) if h else {}
        except ValueError:                                  # un indirizzo scritto male non toglie gli altri
            continue
        vero = q.get("r", [""])[0]
        if not vero:
            continue
        m = None
        for t in re.findall(r'\s(?:aria-label|title)="([^"]*)"', a):
            m = m or re.match(r"(Guarda|Noleggia|Acquista) .* su (.+)$", html.unescape(t))
        nome, tipo = _contesto(q.get("cx", [""])[0])
        modi = {x for x in (GENERI.get(tipo), m and m[1].lower()) if x}
        nome = nome or (m[2] if m else "")
        if not nome or not modi or (tipo and tipo not in GENERI):
            continue
        modo = "guarda" if modi == {"guarda"} else sorted(modi - {"guarda"})[0]
        try:
            v = sistema_link(vero, paga=modo != "guarda", serie=serie)
        except ValueError:
            continue
        for n in {nome, m[2] if m else nome} if v else ():  # l'API può usare l'uno o l'altro nome
            out.setdefault((modo, n.strip().lower()), v)
    return out


# seconda fonte, se la pagina di TMDB non dà più niente: i codici dei servizi su Wikidata (fatti per essere letti così)
CODICI = {"P1874": ("netflix", "https://www.netflix.com/title/%s", r"\d+"),
          "P13902": ("disney plus", "https://www.disneyplus.com/%s/browse/%%s" % CODICE.lower(), r"entity-[0-9a-f-]{36}"),
          "P8298": ("hbo max", "https://play.hbomax.com/%s", r"(show|movie)/[0-9a-f-]{36}")}


def parse_codici(data):
    trovati = {}
    for r in data["results"]["bindings"]:
        p, v = r["p"]["value"].rsplit("/", 1)[-1], r["v"]["value"]
        if p in CODICI and re.fullmatch(CODICI[p][2], v):
            trovati.setdefault(p, set()).add(v)
    # due codici per lo stesso titolo: non si sa qual è quello giusto, meglio la ricerca
    return {("guarda", CODICI[p][0]): sistema_link(CODICI[p][1] % v.pop(), serie=True) for p, v in trovati.items() if len(v) == 1}


def vie(kind, ident):
    ident, serie = int(ident), kind == "tv"
    testa = {"User-Agent": "MochaTV/1.0", "Accept-Language": CODICE}
    try:
        with urllib.request.urlopen(urllib.request.Request("https://www.themoviedb.org/%s/%d/watch?locale=%s" % (kind, ident, PAESE), headers=testa),
                                    timeout=6) as r:
            pagina = r.read(3_000_000).decode("utf-8", "replace")
        v = parse_vie(pagina, serie)
        if v or "ott_provider" not in pagina and "themoviedb" in pagina and "justwatch" in pagina.lower():
            return v                                        # la pagina è quella di sempre, il titolo non è su nessun servizio
        print("tv: la pagina di TMDB è cambiata, collegamenti non riconosciuti", file=sys.stderr, flush=True)
    except (OSError, ValueError, http.client.HTTPException) as e:
        print("tv: pagina di TMDB non letta:", type(e).__name__, file=sys.stderr, flush=True)
    try:
        q = "SELECT ?p ?v WHERE { ?i wdt:%s \"%d\" ; ?p ?v . VALUES ?p { %s } }" % (
            "P4983" if serie else "P4947", ident, " ".join("wdt:" + p for p in CODICI))
        req = urllib.request.Request("https://query.wikidata.org/sparql?format=json&query=" + urllib.parse.quote(q), headers=testa)
        with urllib.request.urlopen(req, timeout=3) as r:
            return parse_codici(json.loads(r.read(1_000_000)))
    except (OSError, ValueError, KeyError, TypeError, http.client.HTTPException):   # senza, si apre il servizio e si cerca
        return {}


def parse_providers(data, titolo, paese=PAESE, mie=None, dirette=None):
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
