"""Temi e widget dal KDE Store (API OCS di Pling)."""
import sys
import urllib.parse
import xml.etree.ElementTree as ET
import os
sys.path.append(os.path.abspath(__file__ + "/../../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

API = "https://api.kde-look.org/ocs/v1/content/data"
CATEGORIES = {"plasmoids": 705, "global_themes": 722, "icons": 132, "colors": 112, "cursors": 107}
LABELS = {"plasmoids": trad("Widget"), "global_themes": trad("Temi globali"), "icons": trad("Icone"),
          "colors": trad("Colori"), "cursors": trad("Cursori")}


def browse_url(kind, query=""):
    url = "%s?categories=%d&sortmode=high&pagesize=40" % (API, CATEGORIES[kind])
    if query.strip():
        url += "&search=" + urllib.parse.quote(query.strip())
    return url


def parse_ocs(text):
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        return []
    out = []
    for c in root.iter("content"):
        g = lambda tag: (c.findtext(tag) or "").strip()  # noqa: E731
        downloads = []
        for i in range(1, 20):
            link = g("downloadlink%d" % i)
            if not link:
                continue
            downloads.append(dict(url=link, name=g("downloadname%d" % i) or link.rsplit("/", 1)[-1]))
        out.append(dict(id=g("id"), name=g("name"), summary=g("summary") or g("description")[:160],
                        description=g("description"), author=g("personid"),
                        preview=g("smallpreviewpic1") or g("previewpic1"),
                        downloads=downloads, score=g("score"), count=g("downloads")))
    return out


def install_cmd(kind, url, filename):
    return [sys.executable, "-m", "mochastore.backends.fetch", "kde", kind, url, filename]
