"""Ricerca di sfondi su Wallhaven (API pubblica, senza account): solo contenuti adatti a tutti.

Le miniature vanno in cache; l'immagine intera si scarica solo quando la si applica,
in ~/Immagini/Sfondi, cosi' resta anche per la rotazione."""
import hashlib, json, os, re, tempfile
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen
import sys
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import cartella_sfondi, trad  # noqa: E402

API = "https://wallhaven.cc/api/v1/search"
UA = "MochaGlassStudio/1.0"
CACHE = os.path.expanduser("~/.cache/mochaglass-accent/online")
DEST = cartella_sfondi()
HOSTS = {"wallhaven.cc", "w.wallhaven.cc", "th.wallhaven.cc"}
SORTS = ("relevance", "toplist", "views", "favorites", "date_added", "random")
# tavolozza accettata dal filtro colore di Wallhaven
COLORS = ("660000", "990000", "cc0000", "cc3333", "ea4c88", "993399", "663399", "333399", "0066cc",
          "0099cc", "66cccc", "77cc33", "669900", "336600", "666600", "999900", "cccc33", "ffff00",
          "ffcc33", "ff9900", "ff6600", "cc6633", "996633", "663300", "000000", "999999", "cccccc",
          "ffffff", "424153")


def _ok_host(url):
    p = urlparse(url or "")
    return p.scheme == "https" and p.netloc in HOSTS


def build_url(query, min_res="", ratio="", cats="111", sort="relevance", color="", page=1):
    q = {"q": " ".join((query or "").split()), "purity": "100",
         "categories": cats if re.fullmatch(r"[01]{3}", cats or "") and cats != "000" else "111",
         "sorting": sort if sort in SORTS else "relevance", "page": max(1, int(page))}
    if re.fullmatch(r"\d{3,5}x\d{3,5}", min_res or ""):
        q["atleast"] = min_res
    if re.fullmatch(r"\d{1,2}x\d{1,2}(,\d{1,2}x\d{1,2})*", ratio or ""):
        q["ratios"] = ratio
    if (color or "").lower().lstrip("#") in COLORS:
        q["colors"] = color.lower().lstrip("#")
    return API + "?" + urlencode(q)


def parse(text):
    try:
        d = json.loads(text)
        meta = d.get("meta", {})
        rows = d.get("data", [])
    except (ValueError, TypeError, AttributeError):
        return [], {"page": 1, "last": 1, "total": 0}
    items = []
    for w in rows:
        try:
            if w.get("purity") != "sfw" or not _ok_host(w["path"]) or not _ok_host(w["thumbs"]["large"]):
                continue
            items.append({"id": w["id"], "path": "wallhaven:" + w["id"], "name": w.get("resolution", ""),
                          "res": "%d×%d" % (w["dimension_x"], w["dimension_y"]),
                          "w": w["dimension_x"], "h": w["dimension_y"], "size": w.get("file_size", 0),
                          "fullUrl": w["path"], "thumbUrl": w["thumbs"]["large"],
                          "pageUrl": w.get("url", ""), "group": "online", "file": "", "thumb": ""})
        except (KeyError, TypeError, ValueError):
            continue
    return items, {"page": int(meta.get("current_page", 1)), "last": int(meta.get("last_page", 1)),
                   "total": int(meta.get("total", 0))}


def _get(url, opener, timeout):
    with opener(Request(url, headers={"User-Agent": UA}), timeout=timeout) as r:
        return r.read()


def search(opener=urlopen, **kw):
    return parse(_get(build_url(**kw), opener, 20).decode("utf-8", "replace"))


def fetch_thumb(url, cache=CACHE, opener=urlopen, ok=None):
    if not (ok or _ok_host)(url):
        return ""
    os.makedirs(cache, exist_ok=True)
    out = os.path.join(cache, hashlib.sha1(url.encode()).hexdigest() + ".jpg")
    if os.path.exists(out):
        return out
    try:
        data = _get(url, opener, 20)
    except OSError:
        return ""
    fd, tmp = tempfile.mkstemp(dir=cache, suffix=".part")   # nome unico: piu' thread insieme
    with os.fdopen(fd, "wb") as f:
        f.write(data)
    os.replace(tmp, out)
    return out


def download(item, dest=DEST, opener=urlopen):
    url = item.get("fullUrl", "")
    if not _ok_host(url):
        raise ValueError(trad("indirizzo non di Wallhaven: %s") % url)
    name = os.path.basename(urlparse(url).path)
    if not re.fullmatch(r"wallhaven-[A-Za-z0-9]+\.(jpg|jpeg|png|webp)", name):
        name = "wallhaven-%s.jpg" % re.sub(r"[^A-Za-z0-9]", "", item.get("id", "x"))
    os.makedirs(dest, exist_ok=True)
    out = os.path.join(dest, name)
    if os.path.exists(out) and os.path.getsize(out) > 0:
        return out
    tmp = out + ".part"
    try:
        data = _get(url, opener, 120)
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, out)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return out
