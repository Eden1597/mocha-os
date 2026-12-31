"""Ricerca di sfondi su tutte le fonti insieme: Wallhaven, KDE Store, Wikimedia Commons (solo
"Quality images") e NASA. Le fonti che non dichiarano la risoluzione vengono misurate leggendo
l'inizio del file, e tutto cio' che e' sotto la risoluzione richiesta viene scartato.

Ogni fonte viene interrogata in parallelo; i filtri che una fonte non sa applicare si applicano qui
quando le dimensioni sono note. I risultati sono alternati fonte per fonte e senza doppioni.
Quando si applica uno sfondo, i crediti (titolo, autore, licenza, pagina) vanno in
~/Immagini/Sfondi/CREDITI.txt."""
import json, os, re, threading
from urllib.parse import unquote, urlencode, urlparse
from urllib.request import Request, urlopen

import kdestore
import online
import sys
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import CODICE, trad  # noqa: E402

UA = "MochaGlassStudio/1.0 (personal desktop wallpaper app)"
# Openverse e' stato tolto: troppi link morti e dimensioni dichiarate false
ALL = ["wallhaven", "unsplash", "pexels", "reddit", "flickr", "commons", "kde", "rijks", "bing", "cleveland",
       "met", "europeana", "smithsonian", "nasa"]
# fonti che si attivano solo con le credenziali gratuite dell'utente (mai la sua password)
KEY_INFO = [
    {"id": "unsplash", "label": "Unsplash", "url": "https://unsplash.com/oauth/applications",
     "help": trad("«New Application» (nome a piacere, es. Mocha OS), poi copia l'«Access Key»."),
     "fields": [{"f": "key", "label": "Access Key", "secret": True}]},
    {"id": "pexels", "label": "Pexels", "url": "https://www.pexels.com/api/",
     "help": trad("Accedi, poi «Your API Key»: copia la chiave."),
     "fields": [{"f": "key", "label": "API Key", "secret": True}]},
    {"id": "reddit", "label": "Reddit", "url": "https://www.reddit.com/prefs/apps",
     "help": trad("«Create another app…», tipo «script», redirect uri http://localhost:8080. Copia l'ID (sotto il nome dell'app) e il «secret». La tua password non serve."),
     "fields": [{"f": "id", "label": trad("ID dell'app"), "secret": False}, {"f": "secret", "label": "Secret", "secret": True},
                {"f": "user", "label": trad("Il tuo nome utente (facoltativo)"), "secret": False, "optional": True}]},
    {"id": "flickr", "label": "Flickr", "url": "https://www.flickr.com/services/apps/create/apply/",
     "help": trad("«Apply for a non-commercial key», poi copia la «Key» (il «Secret» non serve)."),
     "fields": [{"f": "key", "label": "Key", "secret": True}]},
    {"id": "europeana", "label": "Europeana", "url": "https://pro.europeana.eu/page/get-api",
     "help": trad("Compila il modulo «Get your API key»: la chiave arriva per email."),
     "fields": [{"f": "key", "label": "API key", "secret": True}]},
    {"id": "smithsonian", "label": "Smithsonian", "url": "https://api.data.gov/signup/",
     "help": trad("Registrati su api.data.gov: la chiave arriva per email."),
     "fields": [{"f": "key", "label": "API key", "secret": True}]},
]
KEYED = {s["id"] for s in KEY_INFO}
KEYS = os.path.expanduser("~/.config/mochaglass/wallpaper-keys.json")
PROBE_BYTES = 262144
FULL_CACHE = os.path.expanduser("~/.cache/mochaglass-accent/online-full")
LABEL = {"wallhaven": "Wallhaven", "kde": "KDE Store", "commons": "Wikimedia", "nasa": "NASA",
         "cleveland": "Cleveland Museum", "met": "Met Museum", "bing": "Bing", "unsplash": "Unsplash",
         "pexels": "Pexels", "reddit": "Reddit", "flickr": "Flickr", "rijks": "Rijksmuseum",
         "europeana": "Europeana", "smithsonian": "Smithsonian"}
PER_SOURCE = 12
MAX_BYTES = 80 * 1024 * 1024
LICENSES = {"by": "CC BY", "by-sa": "CC BY-SA", "by-nd": "CC BY-ND", "by-nc": "CC BY-NC", "by-nc-sa": "CC BY-NC-SA",
            "by-nc-nd": "CC BY-NC-ND", "cc0": "CC0", "pdm": trad("pubblico dominio")}
# rapporto larghezza/altezza minimo per le proporzioni richieste (le foto 3:2 si ritagliano bene a 16:9)
MIN_RATIO = {"16x9": 1.3, "16x10": 1.3, "21x9": 2.0, "32x9": 3.0}


def _host(url, *hosts):
    p = urlparse(url or "")
    return p.scheme == "https" and p.netloc in hosts


def thumb_ok(item):
    u = item.get("thumbUrl", "")
    return {"Wallhaven": lambda: _host(u, "th.wallhaven.cc"),
            "KDE Store": lambda: kdestore.ok_host(u),
            "Wikimedia": lambda: _host(u, "upload.wikimedia.org", "thumb.wikimedia.org"),
            "NASA": lambda: _host(u, "images-assets.nasa.gov"),
            "Cleveland Museum": lambda: _host(u, "openaccess-cdn.clevelandart.org"),
            "Met Museum": lambda: _host(u, "images.metmuseum.org"),
            "Bing": lambda: _host(u, "www.bing.com"),
            "Unsplash": lambda: _host(u, "images.unsplash.com"),
            "Pexels": lambda: _host(u, "images.pexels.com"),
            "Flickr": lambda: _host(u, "live.staticflickr.com"),
            "Europeana": lambda: _host(u, "api.europeana.eu"),
            "Smithsonian": lambda: _host(u, "ids.si.edu"),
            "Reddit": lambda: _host(u, "preview.redd.it", "external-preview.redd.it", "i.redd.it"),
            "Rijksmuseum": lambda: _host(u, "iiif.micr.io")}.get(item.get("source"), lambda: False)()


def load_keys(path=None):
    """{fonte: {campo: valore}}; accetta anche il vecchio formato {fonte: "chiave"}."""
    try:
        with open(path or KEYS) as fh:
            d = json.load(fh)
    except (OSError, ValueError):
        return {}
    out = {}
    for k, v in (d.items() if isinstance(d, dict) else []):
        if k not in KEYED:
            continue
        v = {"key": v} if isinstance(v, str) else v
        v = {f: str(x).strip() for f, x in (v or {}).items() if str(x).strip()}
        if v:
            out[k] = v
    return out


def has_keys(src, keys):
    info = next((s for s in KEY_INFO if s["id"] == src), None)
    return bool(info) and all(keys.get(src, {}).get(f["f"]) for f in info["fields"] if not f.get("optional"))


def save_keys(keys, path=None):
    path = path or KEYS
    os.makedirs(os.path.dirname(path), exist_ok=True)
    clean = {}
    for k, v in keys.items():
        v = {"key": v} if isinstance(v, str) else (v or {})
        v = {f: str(x).strip() for f, x in v.items() if str(x).strip()}
        if k in KEYED and v:
            clean[k] = v
    fd = os.open(path + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as fh:
        json.dump(clean, fh)
    os.replace(path + ".tmp", path)
    os.chmod(path, 0o600)


def active(f, keys_path=None):
    """Fonti da interrogare: colore e categorie anime/persone li sa filtrare solo Wallhaven;
    Unsplash e Pexels solo se c'e' la chiave."""
    if f.get("color") or f.get("cats", "111") not in ("111", "100", ""):
        return ["wallhaven"]
    keys = load_keys(keys_path)
    return [s for s in ALL if s not in KEYED or has_keys(s, keys)]


def _min(f):
    m = re.fullmatch(r"(\d+)x(\d+)", f.get("minRes") or "")
    return (int(m.group(1)), int(m.group(2))) if m else (0, 0)


def keep(item, f):
    w, h = item.get("w") or 0, item.get("h") or 0
    if not w or not h:
        return not f.get("minRes") and not f.get("ratio")
    mw, mh = _min(f)
    if w < mw or h < mh:
        return False
    r = MIN_RATIO.get(f.get("ratio") or "")
    return not r or w / h >= r


def _norm(url):
    return unquote((url or "").split("?")[0]).lower()


def interleave(lists, seen):
    out = []
    for n in range(max((len(x) for x in lists), default=0)):
        for x in lists:
            if n < len(x):
                k = _norm(x[n].get("fullUrl"))
                if k and k in seen:
                    continue
                seen.add(k)
                out.append(x[n])
    return out


def _item(source, iid, name, full, thumb, w=0, h=0, size=0, page="", credit=""):
    return {"id": str(iid), "path": "%s:%s" % (source, iid), "name": name, "w": w, "h": h,
            "res": "%d×%d" % (w, h) if w and h else "", "size": size or 0, "fullUrl": full, "thumbUrl": thumb,
            "pageUrl": page, "source": LABEL[source], "credit": credit, "group": "online", "file": "", "thumb": ""}


def _get(url, opener=urlopen, timeout=20, headers=None):
    with opener(Request(url, headers={"User-Agent": UA, **(headers or {})}), timeout=timeout) as r:
        return r.read(MAX_BYTES + 1), r.geturl()


# ---- Wikimedia Commons
def commons_url(query, f, offset):
    # solo "Quality images": foto revisionate dalla comunita' (comprende le "in vetrina")
    s = " ".join((query or "").split()) + " filetype:bitmap incategory:Quality_images"
    mw, mh = _min(f)
    if mw:
        s += " filew:>%d fileh:>%d" % (mw - 1, mh - 1)
    q = {"action": "query", "format": "json", "generator": "search", "gsrnamespace": 6, "gsrsearch": s,
         "gsrlimit": PER_SOURCE, "gsroffset": int(offset), "prop": "imageinfo",
         "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 500, "iiextmetadatafilter": "Artist|LicenseShortName"}
    return "https://commons.wikimedia.org/w/api.php?" + urlencode(q)


def commons_parse(text):
    try:
        d = json.loads(text)
    except ValueError:
        return [], None
    pages = sorted(d.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 0))
    items = []
    for p in pages:
        ii = (p.get("imageinfo") or [{}])[0]
        if ii.get("mime") not in ("image/jpeg", "image/png", "image/webp"):
            continue
        name = re.sub(r"^File:", "", p.get("title", ""))
        name = os.path.splitext(name)[0]
        meta = ii.get("extmetadata", {})
        artist = re.sub(r"<[^>]+>", "", meta.get("Artist", {}).get("value", "")).strip()
        lic = meta.get("LicenseShortName", {}).get("value", "")
        items.append(_item("commons", name, name, ii["url"].split("?")[0], ii.get("thumburl", ""),
                           ii.get("width") or 0, ii.get("height") or 0, ii.get("size") or 0,
                           ii.get("descriptionurl", ""),
                           " — ".join(x for x in (name, artist, lic, ii.get("descriptionurl")) if x)))
    nxt = d.get("continue", {}).get("gsroffset")
    return items, nxt


# ---- NASA Image and Video Library (pubblico dominio)
def nasa_url(query, page):
    q = {"q": " ".join((query or "").split()) or "earth", "media_type": "image", "page": max(1, int(page)),
         "page_size": PER_SOURCE}
    return "https://images-api.nasa.gov/search?" + urlencode(q)


def nasa_parse(text):
    try:
        c = json.loads(text)["collection"]
    except (ValueError, KeyError):
        return [], False
    items = []
    for it in c.get("items", []):
        try:
            d = it["data"][0]
            thumb = it["links"][0]["href"]
        except (KeyError, IndexError):
            continue
        if not _host(it.get("href", ""), "images-assets.nasa.gov"):
            continue
        nid = d["nasa_id"]
        items.append(_item("nasa", nid, d.get("title") or nid, it["href"], thumb,
                           page="https://images.nasa.gov/details/" + nid,
                           credit=" — ".join((d.get("title") or nid, "NASA", trad("pubblico dominio"),
                                               "https://images.nasa.gov/details/" + nid))))
    return items, any(l.get("rel") == "next" for l in c.get("links", []))


# ---- Cleveland Museum of Art (dipinti in pubblico dominio, CC0)
def cleveland_url(query, page):
    q = {"q": " ".join((query or "").split()), "has_image": 1, "cc0": 1, "type": "Painting",
         "limit": PER_SOURCE, "skip": (max(1, int(page)) - 1) * PER_SOURCE}
    return "https://openaccess-api.clevelandart.org/api/artworks/?" + urlencode(q)


def cleveland_parse(text, page):
    try:
        d = json.loads(text)
    except ValueError:
        return [], False
    items = []
    for a in d.get("data", []):
        im = a.get("images") or {}
        pr, web = im.get("print") or {}, im.get("web") or {}
        if not pr.get("url") or not _host(pr["url"], "openaccess-cdn.clevelandart.org"):
            continue
        who = ((a.get("creators") or [{}])[0] or {}).get("description", "")
        title = (a.get("title") or "").strip()
        items.append(_item("cleveland", a["id"], title, pr["url"], web.get("url", pr["url"]),
                           int(pr.get("width") or 0), int(pr.get("height") or 0), int(pr.get("filesize") or 0),
                           a.get("url", ""), " — ".join(x for x in (title, who, "Cleveland Museum of Art", "CC0",
                                                                     a.get("url", "")) if x)))
    total = int((d.get("info") or {}).get("total") or 0)
    return items, page * PER_SOURCE < total


# ---- Metropolitan Museum of Art (pubblico dominio)
def met_item(o):
    if not o.get("isPublicDomain") or not _host(o.get("primaryImage", ""), "images.metmuseum.org"):
        return None
    title = (o.get("title") or "").strip()
    return _item("met", o["objectID"], title, o["primaryImage"], o.get("primaryImageSmall") or o["primaryImage"],
                 page=o.get("objectURL", ""),
                 credit=" — ".join(x for x in (title, o.get("artistDisplayName"), "The Met", trad("pubblico dominio"),
                                               o.get("objectURL")) if x))


def _met(query, page, opener):
    from concurrent.futures import ThreadPoolExecutor
    q = {"q": " ".join((query or "").split()), "hasImages": "true", "isPublicDomain": "true", "medium": "Paintings",
         "limit": PER_SOURCE, "offset": (max(1, int(page)) - 1) * PER_SOURCE}
    data, _u = _get("https://collectionapi.metmuseum.org/public/collection/v1.1/search?" + urlencode(q), opener)
    d = json.loads(data)
    ids = (d.get("objectIDs") or [])[:PER_SOURCE]

    def obj(i):
        try:
            raw, _u = _get("https://collectionapi.metmuseum.org/public/collection/v1/objects/%d" % int(i), opener)
            return met_item(json.loads(raw))
        except Exception:
            return None
    with ThreadPoolExecutor(6) as pool:
        items = [x for x in pool.map(obj, ids) if x]
    return measure(items, opener), page * PER_SOURCE < int(d.get("total") or 0)


# ---- Bing: foto del giorno degli ultimi giorni (3840x2160), cercate nei titoli
_BING_CACHE = {"t": 0, "images": []}


def bing_match(images, query):
    words = [w for w in re.split(r"\W+", (query or "").lower()) if len(w) > 2]
    out, seen = [], set()
    for im in images:
        text = (im.get("title", "") + " " + im.get("copyright", "")).lower()
        base = im.get("urlbase", "")
        if not words or not all(w in text for w in words) or not base.startswith("/th?id=") or base in seen:
            continue
        seen.add(base)
        title = im.get("title") or im.get("copyright", "")
        out.append(_item("bing", re.sub(r"\W", "", base[7:])[:60], title, "https://www.bing.com%s_UHD.jpg" % base,
                         "https://www.bing.com%s_400x240.jpg" % base, 3840, 2160, page=im.get("copyrightlink", ""),
                         credit="%s — %s — Bing" % (title, im.get("copyright", ""))))
    return out


def _bing(query, opener):
    import time
    if time.time() - _BING_CACHE["t"] > 6 * 3600:
        ims = []
        for mkt in dict.fromkeys((CODICE, "en-US")):
            for idx in (0, 7):
                try:
                    raw, _u = _get("https://www.bing.com/HPImageArchive.aspx?format=js&idx=%d&n=8&mkt=%s" % (idx, mkt), opener)
                    ims += json.loads(raw).get("images", [])
                except Exception:
                    pass
        _BING_CACHE.update(t=time.time(), images=ims)
    return bing_match(_BING_CACHE["images"], query)


# ---- Unsplash e Pexels (serve una chiave gratuita, una tantum)
def _get_auth(url, header, opener):
    with opener(Request(url, headers={"User-Agent": UA, **header}), timeout=20) as r:
        return r.read(MAX_BYTES + 1)


def unsplash_parse(text, page):
    try:
        d = json.loads(text)
    except ValueError:
        return [], False
    items = []
    for r in d.get("results", []):
        u = r.get("urls") or {}
        if not _host(u.get("full", ""), "images.unsplash.com"):
            continue
        name = (r.get("alt_description") or r.get("description") or "").strip()
        who = (r.get("user") or {}).get("name", "")
        it = _item("unsplash", r["id"], name, u["full"], u.get("small", u["full"]), r.get("width") or 0,
                   r.get("height") or 0, page=(r.get("links") or {}).get("html", ""),
                   credit=trad("Foto di %s su Unsplash — %s") % (who, (r.get("links") or {}).get("html", "")))
        it["trackUrl"] = (r.get("links") or {}).get("download_location", "")
        items.append(it)
    return items, page < int(d.get("total_pages") or 1)


def pexels_parse(text):
    try:
        d = json.loads(text)
    except ValueError:
        return [], False
    items = []
    for r in d.get("photos", []):
        src = r.get("src") or {}
        if not _host(src.get("original", ""), "images.pexels.com"):
            continue
        items.append(_item("pexels", r["id"], (r.get("alt") or "").strip(), src["original"],
                           src.get("medium", src["original"]), r.get("width") or 0, r.get("height") or 0,
                           page=r.get("url", ""),
                           credit=trad("Foto di %s su Pexels — %s") % (r.get("photographer", ""), r.get("url", ""))))
    return items, bool(d.get("next_page"))


# ---- Flickr (solo foto con licenza libera, originale ad alta risoluzione)
FLICKR_LIC = {"1": "CC BY-NC-SA", "2": "CC BY-NC", "3": "CC BY-NC-ND", "4": "CC BY", "5": "CC BY-SA", "6": "CC BY-ND",
              "7": trad("nessuna restrizione nota"), "9": "CC0", "10": trad("pubblico dominio")}


def flickr_url(query, key, page):
    q = {"method": "flickr.photos.search", "api_key": key, "text": " ".join((query or "").split()),
         "license": ",".join(FLICKR_LIC), "content_type": 1, "media": "photos", "safe_search": 1,
         "sort": "relevance", "extras": "url_o,url_k,url_m,owner_name,license", "per_page": PER_SOURCE,
         "page": max(1, int(page)), "format": "json", "nojsoncallback": 1}
    return "https://www.flickr.com/services/rest/?" + urlencode(q)


def flickr_parse(text):
    try:
        d = json.loads(text)
    except ValueError:
        return [], False
    if d.get("stat") != "ok":
        raise ValueError(d.get("message", trad("errore Flickr")))
    ph = d.get("photos", {})
    items = []
    for p in ph.get("photo", []):
        for sz in ("o", "k"):
            u = p.get("url_" + sz)
            if u and _host(u, "live.staticflickr.com"):
                w, h = int(p.get("width_" + sz) or 0), int(p.get("height_" + sz) or 0)
                break
        else:
            continue
        page = "https://www.flickr.com/photos/%s/%s" % (p.get("owner", ""), p["id"])
        title = (p.get("title") or "").strip()
        items.append(_item("flickr", p["id"], title, u, p.get("url_m", u), w, h, page=page,
                           credit=" — ".join(x for x in (title, p.get("ownername"), FLICKR_LIC.get(str(p.get("license")), ""),
                                                         page) if x)))
    return items, int(ph.get("page", 1)) < int(ph.get("pages", 1))


# ---- Europeana (musei europei, solo opere riutilizzabili)
def europeana_url(query, key, page):
    q = [("wskey", key), ("query", " ".join((query or "").split()) or "*"), ("qf", "TYPE:IMAGE"),
         ("qf", "IMAGE_SIZE:extra_large"), ("qf", "IMAGE_ASPECTRATIO:landscape"), ("reusability", "open"),
         ("media", "true"), ("rows", PER_SOURCE), ("start", (max(1, int(page)) - 1) * PER_SOURCE + 1), ("profile", "rich")]
    return "https://api.europeana.eu/record/v2/search.json?" + urlencode(q)


def europeana_parse(text, page):
    try:
        d = json.loads(text)
    except ValueError:
        return [], False
    if not d.get("success", False):
        raise ValueError(d.get("error", trad("errore Europeana")))
    items = []
    for r in d.get("items", []):
        full = (r.get("edmIsShownBy") or [""])[0]
        thumb = (r.get("edmPreview") or [""])[0]
        if not full.startswith("https://") or not _host(thumb, "api.europeana.eu"):
            continue
        title = (r.get("title") or [""])[0]
        items.append(_item("europeana", re.sub(r"\W", "", r.get("id", ""))[:60], title, full, thumb, page=r.get("guid", ""),
                           credit=" — ".join(x for x in (title, (r.get("dcCreator") or [""])[0], (r.get("rights") or [""])[0],
                                                         r.get("guid", "")) if x)))
    return items, page * PER_SOURCE < int(d.get("totalResults") or 0)


# ---- Smithsonian Open Access (solo CC0)
def smithsonian_url(query, key, page):
    q = {"q": "%s AND online_media_type:\"Images\"" % " ".join((query or "").split()), "api_key": key,
         "rows": PER_SOURCE, "start": (max(1, int(page)) - 1) * PER_SOURCE}
    return "https://api.si.edu/openaccess/api/v1.0/search?" + urlencode(q)


def smithsonian_parse(text, page):
    try:
        d = json.loads(text)
    except ValueError:
        return [], False
    if "error" in d:
        raise ValueError(d["error"].get("message", trad("errore Smithsonian")))
    resp = d.get("response", {})
    items = []
    for r in resp.get("rows", []):
        dn = (r.get("content") or {}).get("descriptiveNonRepeating", {})
        if (dn.get("metadata_usage") or {}).get("access") != "CC0":
            continue
        media = [m for m in (dn.get("online_media") or {}).get("media", []) if m.get("type") == "Images" and m.get("idsId")]
        if not media:
            continue
        full = "https://ids.si.edu/ids/deliveryService?id=" + media[0]["idsId"]
        items.append(_item("smithsonian", media[0]["idsId"], r.get("title", ""), full, full + "&max=500",
                           page=dn.get("record_link", ""),
                           credit=" — ".join(x for x in (r.get("title"), "Smithsonian", "CC0", dn.get("record_link")) if x)))
    return items, page * PER_SOURCE < int(resp.get("rowCount") or 0)


# ---- Reddit (sottoreddit di sfondi e fotografia; credenziali dell'app, mai la password)
REDDIT_SUBS = "wallpaper+wallpapers+EarthPorn+SpacePorn+CityPorn+SkyPorn+WaterPorn+ImaginaryLandscapes+MinimalWallpaper"
_REDDIT_TOKEN = {}


def _reddit_ua(k):
    return "linux:mochaglass-studio:1.0" + (" (by /u/%s)" % k["user"] if k.get("user") else "")


def reddit_token(k, opener=urlopen):
    import base64, time
    if _REDDIT_TOKEN.get("t", 0) > time.time() + 60 and _REDDIT_TOKEN.get("id") == k["id"]:
        return _REDDIT_TOKEN["tok"]
    auth = base64.b64encode(("%s:%s" % (k["id"], k["secret"])).encode()).decode()
    req = Request("https://www.reddit.com/api/v1/access_token", data=b"grant_type=client_credentials",
                  headers={"User-Agent": _reddit_ua(k), "Authorization": "Basic " + auth})
    with opener(req, timeout=20) as r:
        d = json.loads(r.read())
    if "access_token" not in d:
        raise ValueError(trad("credenziali Reddit rifiutate"))
    _REDDIT_TOKEN.update(tok=d["access_token"], t=time.time() + int(d.get("expires_in", 3600)), id=k["id"])
    return d["access_token"]


def reddit_parse(text):
    try:
        d = json.loads(text)["data"]
    except (ValueError, KeyError):
        return [], None
    items = []
    for c in d.get("children", []):
        p = c.get("data", {})
        url = p.get("url", "")
        if p.get("over_18") or not (_host(url, "i.redd.it", "i.imgur.com") and re.search(r"\.(jpe?g|png|webp)$", url, re.I)):
            continue
        try:
            im = p["preview"]["images"][0]
            w, h = int(im["source"]["width"]), int(im["source"]["height"])
            res = [x for x in im.get("resolutions", []) if x.get("width", 0) >= 320]
            thumb = (res[0] if res else im["source"])["url"]
        except (KeyError, IndexError, ValueError):
            continue
        title = re.sub(r"\s*[\[(][^\])]*[\])]\s*", " ", p.get("title", "")).strip()
        link = "https://www.reddit.com" + p.get("permalink", "")
        items.append(_item("reddit", p["id"], title, url, thumb, w, h, page=link,
                           credit=trad("%s — u/%s su r/%s — %s") % (title, p.get("author", ""), p.get("subreddit", ""), link)))
    return items, d.get("after")


# ---- Rijksmuseum (dati aperti, senza chiave: opera -> immagine -> servizio IIIF)
_LD = {"Accept": "application/ld+json"}


def _rijks_item(obj_id, opener):
    o = json.loads(_get(obj_id, opener, headers=_LD)[0])
    name = next((x.get("content") for x in o.get("identified_by", []) if x.get("type") == "Name"), "")
    vis = json.loads(_get(o["shows"][0]["id"], opener, headers=_LD)[0])
    dig = json.loads(_get(vis["digitally_shown_by"][0]["id"], opener, headers=_LD)[0])
    full = dig["access_point"][0]["id"]
    m = re.match(r"(https://iiif\.micr\.io/[A-Za-z0-9]+)/", full)
    if not m:
        return None
    info = json.loads(_get(m.group(1) + "/info.json", opener)[0])
    return _item("rijks", re.sub(r"\D", "", obj_id)[-12:], name, full, m.group(1) + "/full/!500,500/0/default.jpg",
                 int(info.get("width") or 0), int(info.get("height") or 0), page=obj_id,
                 credit=" — ".join(x for x in (name, "Rijksmuseum", trad("pubblico dominio"), obj_id) if x))


def rijks_search(query, next_url, opener=urlopen):
    from concurrent.futures import ThreadPoolExecutor
    url = next_url or ("https://data.rijksmuseum.nl/search/collection?" +
                       urlencode({"description": " ".join((query or "").split()), "imageAvailable": "true",
                                  "type": "painting"}))
    d = json.loads(_get(url, opener, headers=_LD)[0])
    ids = [x["id"] for x in d.get("orderedItems", [])][:PER_SOURCE]

    def one(i):
        try:
            return _rijks_item(i, opener)
        except Exception:
            return None
    with ThreadPoolExecutor(6) as pool:
        items = [x for x in pool.map(one, ids) if x]
    return items, (d.get("next") or {}).get("id")


# ---- dimensioni vere, per le fonti che non le dichiarano (KDE Store, NASA)
def probe_size(url, opener=urlopen):
    """Legge solo l'inizio del file (Range) e ne ricava larghezza e altezza."""
    import subprocess
    url = (url or "").strip()
    if not url.startswith("https://") or any(ord(c) < 33 for c in url):
        return 0, 0
    try:
        req = Request(url, headers={"User-Agent": UA, "Range": "bytes=0-%d" % (PROBE_BYTES - 1)})
        with opener(req, timeout=20) as r:
            if not str(r.geturl()).startswith("https://"):
                return 0, 0
            data = r.read(PROBE_BYTES)
        out = subprocess.run(["magick", "identify", "-ping", "-format", "%w %h\n", "-"], input=data,
                             capture_output=True, timeout=20).stdout.split()
        return int(out[0]), int(out[1])
    except Exception:
        return 0, 0


def measure(items, opener=urlopen, resolve=None):
    """Riempie w/h misurando i file (in parallelo); resolve(item) -> URL dell'immagine vera."""
    from concurrent.futures import ThreadPoolExecutor

    def one(it):
        try:
            url = resolve(it) if resolve else it["fullUrl"]
        except Exception:
            return it
        w, h = probe_size(url, opener)
        if w and h:
            it.update(w=w, h=h, res="%d×%d" % (w, h))
            if resolve:
                it["imageUrl"] = url
        return it
    with ThreadPoolExecutor(6) as pool:
        return list(pool.map(one, items))


# ---- ricerca unica
def _one(src, query, f, st, opener):
    """Una pagina di una fonte -> (risultati filtrati, nuovo stato, totale o None)."""
    page = st.get("page", 1)
    if src == "wallhaven":
        items, m = online.search(query=query, min_res=f.get("minRes", ""), ratio=f.get("ratio", ""),
                                 cats=f.get("cats", "111"), sort=f.get("sort", "relevance"),
                                 color=f.get("color", ""), page=page, opener=opener)
        for i in items:
            i["source"] = "Wallhaven"
            i["name"] = ""                      # il nome di Wallhaven e' solo la risoluzione
            i["credit"] = "Wallhaven — " + i.get("pageUrl", "")
        return items[:PER_SOURCE * 2], {"page": page + 1, "more": m["page"] < m["last"]}, m["total"]
    if src == "kde":
        items, m = kdestore.search(query=query, sort=f.get("sort", "relevance"), page=page, opener=opener)
        for i in items:
            i["credit"] = "%s — KDE Store — %s" % (i["name"], i.get("pageUrl", ""))
        items = measure(items[:PER_SOURCE * 2], opener)
        return items, {"page": page + 1, "more": page < m["last"]}, m["total"]
    if src == "commons":
        data, _u = _get(commons_url(query, f, st.get("offset", 0)), opener)
        items, nxt = commons_parse(data.decode("utf-8", "replace"))
        return items, {"offset": nxt or 0, "more": nxt is not None}, None
    if src == "cleveland":
        data, _u = _get(cleveland_url(query, page), opener)
        items, more = cleveland_parse(data.decode("utf-8", "replace"), page)
        return items, {"page": page + 1, "more": more}, None
    if src == "rijks":
        items, nxt = rijks_search(query, st.get("next"), opener)
        return items, {"next": nxt, "more": bool(nxt)}, None
    if src == "met":
        items, more = _met(query, page, opener)
        return items, {"page": page + 1, "more": more}, None
    if src == "bing":
        return _bing(query, opener), {"page": page + 1, "more": False}, None
    keys = load_keys()
    if src == "flickr":
        data, _u = _get(flickr_url(query, keys["flickr"]["key"], page), opener)
        items, more = flickr_parse(data.decode("utf-8", "replace"))
        return items, {"page": page + 1, "more": more}, None
    if src == "europeana":
        data, _u = _get(europeana_url(query, keys["europeana"]["key"], page), opener)
        items, more = europeana_parse(data.decode("utf-8", "replace"), page)
        return measure(items, opener), {"page": page + 1, "more": more}, None
    if src == "smithsonian":
        data, _u = _get(smithsonian_url(query, keys["smithsonian"]["key"], page), opener)
        items, more = smithsonian_parse(data.decode("utf-8", "replace"), page)
        return measure(items, opener), {"page": page + 1, "more": more}, None
    if src == "reddit":
        k = keys["reddit"]
        q = {"q": query, "restrict_sr": 1, "sort": "relevance", "limit": 25, "type": "link", "raw_json": 1}
        if st.get("after"):
            q["after"] = st["after"]
        raw = _get_auth("https://oauth.reddit.com/r/%s/search?%s" % (REDDIT_SUBS, urlencode(q)),
                        {"Authorization": "bearer " + reddit_token(k, opener), "User-Agent": _reddit_ua(k)}, opener)
        items, after = reddit_parse(raw.decode("utf-8", "replace"))
        return items, {"after": after, "more": bool(after)}, None
    if src == "unsplash":
        q = {"query": query, "per_page": PER_SOURCE, "page": page, "orientation": "landscape", "content_filter": "high"}
        raw = _get_auth("https://api.unsplash.com/search/photos?" + urlencode(q),
                        {"Authorization": "Client-ID " + keys["unsplash"]["key"], "Accept-Version": "v1"}, opener)
        items, more = unsplash_parse(raw.decode("utf-8", "replace"), page)
        return items, {"page": page + 1, "more": more}, None
    if src == "pexels":
        q = {"query": query, "per_page": PER_SOURCE, "page": page, "orientation": "landscape", "size": "large"}
        raw = _get_auth("https://api.pexels.com/v1/search?" + urlencode(q), {"Authorization": keys["pexels"]["key"]}, opener)
        items, more = pexels_parse(raw.decode("utf-8", "replace"))
        return items, {"page": page + 1, "more": more}, None
    data, _u = _get(nasa_url(query, page), opener)
    items, more = nasa_parse(data.decode("utf-8", "replace"))
    items = measure(items, opener, resolve=lambda it: _nasa_best(it, opener))
    return items, {"page": page + 1, "more": more}, None


def search_all(query, f, state=None, opener=urlopen, seen=None):
    """state: {fonte: {page/offset, more}}; None = prima pagina. Restituisce (risultati, stato, errori)."""
    if not (query or "").strip() and not f.get("color"):
        return [], {}, []
    state = state if state is not None else {s: {"page": 1, "offset": 0, "more": True} for s in active(f)}
    todo = [s for s in state if state[s].get("more")]
    res, errs, lock = {}, [], threading.Lock()

    def run(src):
        try:
            items, st, _total = _one(src, query, f, state[src], opener)
            with lock:
                res[src] = [i for i in items if keep(i, f)]
                state[src] = dict(state[src], **st)
        except Exception as e:  # una fonte giu' non ferma le altre
            with lock:
                errs.append("%s: %s" % (LABEL[src], e))
                state[src] = dict(state[src], more=False)
    ts = [threading.Thread(target=run, args=(s,), daemon=True) for s in todo]
    for t in ts:
        t.start()
    for t in ts:
        t.join(40)
    lists = [res.get(s, []) for s in ALL if s in res]
    return interleave(lists, seen if seen is not None else set()), state, errs


# ---- download
_MAGIC = ((b"\xff\xd8\xff", ".jpg"), (b"\x89PNG", ".png"), (b"RIFF", ".webp"))


def fetch_image(url, dest, stem, opener=urlopen):
    if not str(url).startswith("https://"):
        raise ValueError(trad("indirizzo non sicuro: %s") % url)
    data, final = _get(url, opener, 120)
    if not str(final or url).startswith("https://"):
        raise ValueError(trad("il download è finito su un indirizzo non sicuro"))
    if len(data) > MAX_BYTES:
        raise ValueError(trad("immagine troppo grande"))
    ext = next((e for m, e in _MAGIC if data.startswith(m)), None)
    if not ext:
        raise ValueError(trad("il file scaricato non è un'immagine"))
    stem = re.sub(r"[^A-Za-z0-9._-]+", "-", stem).strip("-")[:80] or "sfondo"
    os.makedirs(dest, exist_ok=True)
    out = os.path.join(dest, stem + ext)
    tmp = out + ".part"
    with open(tmp, "wb") as fh:
        fh.write(data)
    os.replace(tmp, out)
    return out


def _nasa_best(item, opener):
    data, _u = _get(item["fullUrl"], opener)
    urls = [u for u in json.loads(data) if _host(u.replace("http://", "https://"), "images-assets.nasa.gov")]
    urls = [u.replace("http://", "https://") for u in urls]
    for tag in ("~orig.jpg", "~orig.png", "~large.jpg", "~large.png"):
        for u in urls:
            if u.lower().endswith(tag):
                return u
    raise ValueError(trad("nessuna immagine scaricabile per %s") % item["id"])


def add_credit(dest, filename, line):
    os.makedirs(dest, exist_ok=True)
    p = os.path.join(dest, "CREDITI.txt")
    try:
        with open(p) as fh:
            if any(l.startswith(filename + " ") for l in fh):
                return
    except OSError:
        pass
    with open(p, "a") as fh:
        fh.write("%s : %s\n" % (filename, line))


def download(item, dest=online.DEST, opener=urlopen):
    src = item.get("source")
    if src == "Wallhaven":
        out = online.download(item, dest, opener=opener)
    elif src == "KDE Store":
        out = kdestore.download(item, dest, opener=opener)
    elif src == "Wikimedia":
        out = fetch_image(item["fullUrl"], dest, "commons-" + item["id"], opener)
    elif src in ("Cleveland Museum", "Met Museum", "Bing", "Pexels", "Flickr", "Europeana", "Smithsonian", "Reddit",
                 "Rijksmuseum"):
        out = fetch_image(item["fullUrl"], dest, "%s-%s" % (src.split()[0].lower(), item["id"]), opener)
    elif src == "Unsplash":
        # le regole di Unsplash chiedono di segnalare ogni download
        try:
            k = load_keys().get("unsplash", {}).get("key", "")
            if k and _host(item.get("trackUrl", ""), "api.unsplash.com"):
                _get_auth(item["trackUrl"], {"Authorization": "Client-ID " + k}, opener)
        except Exception:
            pass
        out = fetch_image(item["fullUrl"], dest, "unsplash-" + item["id"], opener)
    elif src == "NASA":
        out = fetch_image(item.get("imageUrl") or _nasa_best(item, opener), dest, "nasa-" + item["id"], opener)
    else:
        raise ValueError(trad("fonte sconosciuta"))
    if item.get("credit"):
        add_credit(dest, os.path.basename(out), item["credit"])
    return out
