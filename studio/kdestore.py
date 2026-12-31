"""Sfondi dal KDE Store (store.kde.org, API OCS pubblica senza account): la stessa fonte di
"Scarica nuovi sfondi" di Plasma. Di ogni elemento si prende il file immagine piu' grande;
il link di download e' firmato e scade, quindi all'Applica si rilegge l'elemento."""
import hashlib, os, re
import xml.etree.ElementTree as ET
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

from online import DEST, UA
import sys
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

API = "https://api.kde-look.org/ocs/v1/content/data"
# categorie "wallpapers" del KDE Store: astratti, animali, mare, natura, Plasma, Linux, fantasy, sci-fi
CATS = "296x297x307x298x299x360x583x582"
SORTS = {"relevance": "high", "toplist": "high", "views": "down", "favorites": "high",
         "date_added": "new", "random": "high"}
# archivio dei file del KDE Store/Pling, dove rimanda il link di download
CDN = re.compile(r"ocs-dl\.[a-z0-9]+\.cdn\.digitaloceanspaces\.com")
IMG = re.compile(r"\.(png|jpe?g|webp)$", re.I)


def ok_host(url):
    p = urlparse(url or "")
    h = p.netloc
    return p.scheme == "https" and (h == "pling.com" or h.endswith(".pling.com") or h == "store.kde.org"
                                    or h == "api.kde-look.org")


def build_url(query, sort="relevance", page=1):
    q = {"categories": CATS, "search": " ".join((query or "").split()),
         "sortmode": SORTS.get(sort, "high"), "pagesize": 24, "page": max(1, int(page)) - 1}
    return API + "?" + urlencode(q)


def _item(c):
    g = lambda k: (c.findtext(k) or "").strip()  # noqa: E731
    best = None
    for n in range(1, 30):
        link = g("downloadlink%d" % n)
        if not link:
            continue
        name = g("downloadname%d" % n)
        if not (IMG.search(name) or "mimetype=image/" in g("downloadtags%d" % n)) or not ok_host(link):
            continue
        size = int(g("downloadsize%d" % n) or 0)
        if best is None or size > best[1]:
            best = (link, size, name, g("downloadmd5sum%d" % n))
    thumb = g("previewpic1") or g("smallpreviewpic1")
    if not best or not ok_host(thumb):
        return None
    cid = re.sub(r"\D", "", g("id"))
    return {"id": cid, "path": "kdestore:" + cid, "name": g("name"), "res": "", "w": 0, "h": 0,
            "size": best[1] * 1024, "fullUrl": best[0], "fileName": best[2], "md5": best[3],
            "thumbUrl": thumb, "pageUrl": g("detailpage"), "source": "KDE Store",
            "group": "online", "file": "", "thumb": ""}


def parse(text):
    empty = ([], {"page": 1, "last": 1, "total": 0})
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        return empty
    meta = root.find("meta")
    if meta is None or meta.findtext("status") != "ok":
        return empty
    items = [i for i in (_item(c) for c in root.iter("content")) if i]
    total = int(meta.findtext("totalitems") or 0)
    per = max(1, int(meta.findtext("itemsperpage") or 24))
    return items, {"page": 1, "last": max(1, -(-total // per)), "total": total}


def _get(url, opener, timeout):
    with opener(Request(url, headers={"User-Agent": UA}), timeout=timeout) as r:
        return r.read(), r.geturl()


def search(query="", sort="relevance", page=1, opener=urlopen, **_):
    data, _u = _get(build_url(query, sort, page), opener, 20)
    items, meta = parse(data.decode("utf-8", "replace"))
    meta["page"] = max(1, int(page))
    return items, meta


def refresh(item, opener=urlopen):
    """Il link firmato scade: rilegge l'elemento per averne uno valido."""
    data, _u = _get(API + "/" + item["id"], opener, 20)
    items, _m = parse(data.decode("utf-8", "replace"))
    return items[0] if items else item


def download(item, dest=DEST, opener=urlopen, refresh=refresh):
    item = refresh(item)
    if not ok_host(item.get("fullUrl")):
        raise ValueError(trad("indirizzo non del KDE Store"))
    stem, ext = os.path.splitext(item.get("fileName") or "sfondo.png")
    stem = re.sub(r"[^A-Za-z0-9]+", "-", stem).strip("-")[:60] or "sfondo"
    ext = ext.lower() if IMG.search(ext) else ".png"
    out = os.path.join(dest, "kdestore-%s-%s%s" % (item["id"], stem, ext))
    if os.path.exists(out) and os.path.getsize(out) > 0:
        return out
    data, final = _get(item["fullUrl"], opener, 120)
    if not (ok_host(final) or CDN.fullmatch(urlparse(final).netloc) and final.startswith("https://")):
        raise ValueError(trad("il download è finito fuori dal KDE Store: %s") % final)
    if item.get("md5") and hashlib.md5(data).hexdigest() != item["md5"]:
        raise ValueError(trad("file scaricato danneggiato (checksum diverso)"))
    os.makedirs(dest, exist_ok=True)
    tmp = out + ".part"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, out)
    return out
