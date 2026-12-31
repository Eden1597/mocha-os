"""Mocha TV — piattaforme aggiunte da te con un link (Crunchyroll, HBO Max, il tuo Jellyfin di casa...).

analizza(link) legge la pagina (titolo, nome del sito, colore, immagine) e prepara la scheda;
le schede stanno in ~/.config/mochaglass/tv-piattaforme.json e compaiono nella riga «Guarda».
"""
import hashlib
import html
import ipaddress
import os
import re
import urllib.parse
import urllib.request

import core
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import CODICE, trad  # noqa: E402

FILE = os.path.join(core.CONF, "tv-piattaforme.json")
CACHE = os.path.join(core.HOME, ".cache/mochaglass-tv/piattaforme")
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
TINTE = ["#f38ba8", "#fab387", "#f9e2af", "#a6e3a1", "#94e2d5", "#89dceb", "#74c7ec", "#89b4fa", "#b4befe", "#cba6f7", "#f5c2e7"]


def _locale(host):
    """Indirizzo di casa (server locale): 192.168.x, 10.x, nomi senza punto, .local, .lan, localhost."""
    h = host.split(":")[0].strip("[]").lower()
    if h in ("localhost",) or "." not in h or h.endswith((".local", ".lan", ".home", ".internal")):
        return True
    try:
        ip = ipaddress.ip_address(h)
        return ip.is_private or ip.is_loopback or ip.is_link_local
    except ValueError:
        return False


def normalizza(link):
    """Testo scritto dall'utente -> URL completo (https per i siti, http per i server di casa)."""
    t = link.strip()
    if not t:
        return ""
    if not re.match(r"^[a-z][a-z0-9+.-]*://", t, re.I):
        host = re.split(r"[/?#]", t, 1)[0]
        t = ("http://" if _locale(host) else "https://") + t
    p = urllib.parse.urlsplit(t)
    if p.scheme not in ("http", "https") or not p.netloc:
        return ""
    return urllib.parse.urlunsplit((p.scheme, p.netloc.lower(), p.path or "/", p.query, ""))


def _meta(page, *names):
    for n in names:
        m = re.search(r'<meta[^>]+(?:property|name)=["\']%s["\'][^>]*content=["\']([^"\']+)' % re.escape(n), page, re.I) \
            or re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]*(?:property|name)=["\']%s["\']' % re.escape(n), page, re.I)
        if m:
            return html.unescape(m.group(1)).strip()
    return ""


def _nome_da_titolo(title, host):
    """«Guarda anime online | Crunchyroll» -> «Crunchyroll»: il pezzo che somiglia al nome del dominio."""
    parti = [x.strip() for x in re.split(r"\s+[|–—·:-]\s+", title) if x.strip()]
    base = host.split(":")[0].split(".")
    radice = base[-2] if len(base) >= 2 else base[0]
    for x in parti:
        if radice and radice.replace("-", "") in x.lower().replace(" ", "").replace("-", ""):
            return x
    return min(parti, key=len) if parti else ""


def analizza_html(page, url):
    """Pagina -> {name, tint, image(url assoluto o "")}"""
    host = urllib.parse.urlsplit(url).netloc
    title = ""
    m = re.search(r"<title[^>]*>(.*?)</title>", page, re.I | re.S)
    if m:
        title = html.unescape(re.sub(r"\s+", " ", m.group(1))).strip()
    name = _meta(page, "og:site_name", "application-name", "apple-mobile-web-app-title") or _nome_da_titolo(title, host)
    if not name:
        h = host.split(":")[0]
        name = h if _locale(h) else h.split(".")[-2].capitalize() if h.count(".") else h
    tint = _meta(page, "theme-color")
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", tint or "") or tint.lower() in ("#000000", "#ffffff"):
        tint = TINTE[int(hashlib.md5(host.encode()).hexdigest(), 16) % len(TINTE)]
    img = _meta(page, "og:image", "twitter:image")
    return {"name": name[:40], "tint": tint.lower(), "image": urllib.parse.urljoin(url, img) if img else ""}


def _scarica(url, limite):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "%s,%s;q=0.9" % (CODICE, CODICE[:2])})
    with urllib.request.urlopen(req, timeout=10) as r:
        return r.read(limite), r.geturl(), r.headers.get_content_charset() or "utf-8"


def analizza(link):
    """-> scheda pronta da salvare. Se la pagina non risponde si usa il nome del dominio."""
    url = normalizza(link)
    if not url:
        raise ValueError(trad("Questo non sembra un link"))
    info, finale = {}, url
    try:
        data, finale, cs = _scarica(url, 1_500_000)
        info = analizza_html(data.decode(cs, errors="ignore"), finale)
    except Exception:
        info = analizza_html("", url)
    hero = ""
    if info.get("image"):
        try:
            data, _u, _c = _scarica(info["image"], 6_000_000)
            if data[:3] == b"\xff\xd8\xff" or data[:8] == b"\x89PNG\r\n\x1a\n" or data[8:12] == b"WEBP":
                os.makedirs(CACHE, exist_ok=True)
                hero = os.path.join(CACHE, hashlib.sha1(url.encode()).hexdigest()[:16] + ".img")
                open(hero, "wb").write(data)
        except Exception:
            hero = ""
    host = urllib.parse.urlsplit(url).netloc
    return {"id": url, "name": info["name"], "tint": info["tint"], "hero": hero, "ua": "chrome", "zoom": 1.25,
            "sub": trad("Sul tuo server di casa") if _locale(host) else trad("Aggiunta da te"), "custom": True,
            "drm": not _locale(host)}      # i servizi a pagamento proteggono i video (Widevine); il server di casa no


def elenco():
    return [p for p in core.load_json(FILE, []) if isinstance(p, dict) and p.get("id")]


def salva(item, nome=""):
    item = dict(item)
    if nome.strip():
        item["name"] = nome.strip()[:40]
    lst = [p for p in elenco() if p["id"] != item["id"]] + [item]
    core.save_json(FILE, lst)
    return lst


def rimuovi(ident):
    tutte = elenco()
    lst = [p for p in tutte if p["id"] != ident]
    core.save_json(FILE, lst)
    for p in tutte:                                     # la sua immagine non serve più
        h = p.get("hero") or ""
        if p["id"] == ident and os.path.dirname(h) == CACHE and all(x.get("hero") != h for x in lst):
            try:
                os.remove(h)
            except OSError:
                pass
    return lst
