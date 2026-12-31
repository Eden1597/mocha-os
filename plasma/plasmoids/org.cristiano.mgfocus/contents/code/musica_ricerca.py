"""Mocha OS — ricerca musicale del widget (catalogo YouTube Music, lo stesso che usa Flow).

risultati(testo) -> {"brani":[…], "album":[…], "playlist":[…], "artisti":[…]}
  ogni voce: {titolo, sotto, img, v (brano), list (raccolta)}
brani(list) -> i primi brani di una raccolta, con titolo e artista
primo_brano(list) -> videoId del primo brano di una raccolta
"""
import json, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
import os
import sys
sys.path.append(os.path.expanduser("~/.local/share/mochaglass-lingue"))
from lingua import LINGUA, PAESE, trad  # noqa: E402

API = "https://music.youtube.com/youtubei/v1/"
CTX = {"client": {"clientName": "WEB_REMIX", "clientVersion": "1.20241211.01.00", "hl": LINGUA[:2], "gl": PAESE}}
FILTRI = {"brani": "EgWKAQIIAWoKEAkQBRAKEAMQBA==", "album": "EgWKAQIYAWoKEAkQBRAKEAMQBA==",
          "playlist": "EgeKAQQoAEABagoQAxAEEAoQCRAF", "artisti": "EgWKAQIgAWoKEAkQBRAKEAMQBA=="}
QUANTI = {"brani": 8, "album": 6, "playlist": 6, "artisti": 5}


def _post(ep, body):
    body = dict(body, context=CTX)
    r = urllib.request.Request(API + ep + "?prettyPrint=false", json.dumps(body).encode(),
                               {"Content-Type": "application/json", "User-Agent": "Mozilla/5.0",
                                "Origin": "https://music.youtube.com"})
    return json.load(urllib.request.urlopen(r, timeout=8))


def _cerca(nodo, chiave):
    """Primo valore di `chiave` ovunque dentro `nodo`."""
    pila = [nodo]
    while pila:
        n = pila.pop(0)
        if isinstance(n, dict):
            if chiave in n:
                return n[chiave]
            pila.extend(n.values())
        elif isinstance(n, list):
            pila.extend(n)
    return None


def _voci(nodo):
    pila, out = [nodo], []
    while pila:
        n = pila.pop()
        if isinstance(n, dict):
            if "musicResponsiveListItemRenderer" in n:
                out.append(n["musicResponsiveListItemRenderer"])
                continue
            pila.extend(reversed(list(n.values())))
        elif isinstance(n, list):
            pila.extend(reversed(n))
    return out


def _testo(col):
    runs = (((col or {}).get("musicResponsiveListItemFlexColumnRenderer") or {}).get("text") or {}).get("runs") or []
    return "".join(r.get("text", "") for r in runs)


def _voce(it, tipo):
    cols = it.get("flexColumns") or []
    titolo = _testo(cols[0]) if cols else ""
    parti = [x.strip() for c in cols[1:] for x in _testo(c).split(" • ")]
    sotto = " • ".join(x for x in parti if x and not any(k in x.lower() for k in ("riproduz", "visualizz", "ascoltatori")))
    # i sottotitoli iniziano col tipo ("Brano • …", "Album • …"): via, la scheda lo dice già
    for pref in ("Brano • ", "Video • ", "Album • ", "Singolo • ", "EP • ", "Playlist • ", "Artista • "):
        if sotto.startswith(pref):
            sotto = sotto[len(pref):]
    if tipo == "artisti":
        sotto = trad("Radio dell'artista")
    thumbs = _cerca(it.get("thumbnail"), "thumbnails") or []
    img = thumbs[-1]["url"] if thumbs else ""
    if "=w" in img:
        img = img.split("=w")[0] + "=w180-h180-l90-rj"
    over = it.get("overlay")
    v = _cerca(over, "videoId") or (_cerca(it.get("playlistItemData"), "videoId") if tipo == "brani" else None)
    lst = _cerca(over, "playlistId") or _cerca(it.get("menu"), "playlistId")
    if tipo == "brani" and not v:
        v = _cerca(cols, "videoId")
    if not (v or lst):
        return None
    return {"titolo": titolo, "sotto": sotto, "img": img, "v": v or "", "list": lst or ""}


def _categoria(testo, tipo):
    try:
        d = _post("search", {"query": testo, "params": FILTRI[tipo]})
    except Exception:
        return []
    out = []
    for it in _voci(d):
        x = _voce(it, tipo)
        if x and x["titolo"]:
            out.append(x)
        if len(out) >= QUANTI[tipo]:
            break
    return out


def risultati(testo):
    with ThreadPoolExecutor(4) as ex:
        fut = {t: ex.submit(_categoria, testo, t) for t in FILTRI}
        return {t: f.result() for t, f in fut.items()}


def brani(lista, quanti=4):
    """I primi brani di una raccolta: [{v, titolo, artista}]."""
    try:
        d = _post("next", {"playlistId": lista, "enablePersistentPlaylistPanel": True, "isAudioOnly": True})
    except Exception:
        return []
    out = []
    for c in (_cerca(d, "playlistPanelRenderer") or {}).get("contents") or []:
        n = _cerca(c, "playlistPanelVideoRenderer")
        if n and n.get("videoId"):
            t, a = ("".join(r.get("text", "") for r in (n.get(k) or {}).get("runs") or []) for k in ("title", "longBylineText"))
            out.append({"v": n["videoId"], "titolo": t, "artista": a.split(" • ")[0]})
    return out[:quanti]


def primo_brano(lista):
    return next((x["v"] for x in brani(lista, 1)), "")


if __name__ == "__main__":
    import sys
    r = risultati(" ".join(sys.argv[1:]) or "vasco rossi")
    for t, xs in r.items():
        print("==", t, len(xs))
        for x in xs[:3]:
            print("  ", x["titolo"], "|", x["sotto"][:50], "| v=", x["v"], "list=", x["list"][:20])
    lst = (r["album"] or [{}])[0].get("list")
    if lst:
        print("primo brano album:", primo_brano(lst))
