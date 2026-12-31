#!/usr/bin/env python3
"""Mocha OS — cosa sta suonando: audio o video, e testi sincronizzati (LRCLIB).

  media.py kind '<json {identity, art, url}>'          -> {"kind": "audio"|"video", ...}
  media.py now <titolo>                                 -> il lettore con quel titolo: servizio, url, tipo
  media.py lyrics <artista> <titolo> <durata in s>      -> {"synced": bool, "lines": [{t (ms), text}]}

I testi vengono da LRCLIB (https://lrclib.net, libero, senza account): riceve artista, titolo e durata.
Le risposte restano in ~/.cache/mochaglass-widgets/lyrics."""
import hashlib
import json
import os
import re
import sys
import urllib.parse
import urllib.request
sys.path.append(os.path.expanduser("~/.local/share/mochaglass-lingue"))
from lingua import trad  # noqa: E402

CACHE = os.path.expanduser("~/.cache/mochaglass-widgets/lyrics")
VIDEO_EXT = {".mkv", ".mp4", ".webm", ".avi", ".mov", ".m4v", ".wmv", ".flv", ".mpg", ".mpeg", ".ts", ".ogv"}
VIDEO_APPS = ("vlc", "mpv", "haruna", "celluloid", "totem", "showtime", "dragon", "smplayer", "kodi", "parole", "clapper")
YT_ID = r"([A-Za-z0-9_-]{11})"


def kind(meta):
    url = meta.get("url") or ""
    art = meta.get("art") or ""
    ident = (meta.get("identity") or "").lower()
    if "music.youtube.com" in url:
        return {"kind": "audio"}
    m = (re.search(r"youtube\.com/(?:watch\?(?:.*&)?v=|shorts/|embed/)" + YT_ID, url)
         or re.search(r"youtu\.be/" + YT_ID, url)
         or re.search(r"(?:ytimg\.com|img\.youtube\.com)/vi(?:_webp)?/" + YT_ID, art))
    if m:
        return {"kind": "video", "source": "youtube", "id": m.group(1)}
    if url.startswith("file://"):
        path = urllib.parse.unquote(url[7:])
        if os.path.splitext(path)[1].lower() in VIDEO_EXT:
            return {"kind": "video", "source": "file", "path": path}
        return {"kind": "audio"}
    if any(a in ident for a in VIDEO_APPS):
        return {"kind": "video", "source": "app"}
    return {"kind": "audio"}


NOISE = re.compile(r"\s*[\(\[][^\)\]]*(official|video|audio|lyrics?|testo|visuali[sz]er|remaster|hd|4k|live|mv|clip)[^\)\]]*[\)\]]",
                   re.I)


def clean(title, artist):
    """Titolo e artista "da YouTube" -> come li cerca un archivio di testi."""
    artist = re.sub(r"\s*(-\s*Topic|VEVO|Official)$", "", artist or "", flags=re.I).strip()
    t = NOISE.sub("", title or "")
    t = re.sub(r"\s+(ft\.?|feat\.?|featuring)\s.*$", "", t, flags=re.I).strip()
    if " - " in t:
        a, b = t.split(" - ", 1)
        if not artist or a.strip().lower() in artist.lower() or artist.lower() in a.strip().lower():
            artist, t = a.strip(), b.strip()
    return artist, t.strip(" -")


def parse_lrc(text):
    out = []
    for line in (text or "").splitlines():
        stamps = re.findall(r"\[(\d+):(\d+(?:\.\d+)?)\]", line)
        if not stamps:
            continue
        words = re.sub(r"\[[^\]]*\]", "", line).strip()
        for mm, ss in stamps:
            out.append({"t": int(round((int(mm) * 60 + float(ss)) * 1000)), "text": words})
    out.sort(key=lambda x: x["t"])
    return out


def pick(results, duration):
    if not results:
        return None
    def score(r):
        return (0 if r.get("syncedLyrics") else 1, abs((r.get("duration") or 0) - (duration or 0)))
    return sorted(results, key=score)[0]


def lyrics_from(r):
    if not r:
        return {"synced": False, "lines": []}
    if r.get("syncedLyrics"):
        return {"synced": True, "lines": parse_lrc(r["syncedLyrics"])}
    return {"synced": False, "lines": [{"t": -1, "text": l} for l in (r.get("plainLyrics") or "").splitlines()]}


def players():
    """Lettori MPRIS attivi: [{service, identity, title, art, url}]."""
    import dbus
    bus = dbus.SessionBus()
    out = []
    for name in bus.list_names():
        if not str(name).startswith("org.mpris.MediaPlayer2."):
            continue
        try:
            props = dbus.Interface(bus.get_object(name, "/org/mpris/MediaPlayer2"), "org.freedesktop.DBus.Properties")
            md = props.Get("org.mpris.MediaPlayer2.Player", "Metadata")
            ident = props.Get("org.mpris.MediaPlayer2", "Identity")
        except Exception:
            continue
        artist = md.get("xesam:artist", [])
        out.append({"service": str(name), "identity": str(ident), "title": str(md.get("xesam:title", "")),
                    "artist": str(artist[0]) if len(artist) else "", "length": int(md.get("mpris:length", 0)) / 1e6,
                    "art": str(md.get("mpris:artUrl", "")), "url": str(md.get("xesam:url", ""))})
    return out


SONG_TOLERANCE = 6      # secondi di differenza ammessi tra il brano e il testo trovato


def now(title, found=None, find=None):
    """Il lettore con quel titolo. Un video di YouTube che ha un testo della stessa durata e' una canzone:
    si tratta come audio (testo), tenendo il video come alternativa."""
    found = players() if found is None else found
    p = next((x for x in found if x["title"] == title), None)
    if not p:
        return {"kind": "audio"}
    k = dict(kind(p), service=p["service"])
    if k["kind"] == "video" and k.get("source") == "youtube" and p.get("length"):
        lyr = (find or lyrics)(p.get("artist", ""), p["title"], p["length"])
        if lyr.get("lines") and lyr.get("duration") and abs(lyr["duration"] - p["length"]) <= SONG_TOLERANCE:
            return {"kind": "audio", "video": {"source": "youtube", "id": k["id"]}, "service": p["service"]}
    return k


def fetch_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "mochaglass-widgets (https://github.com/)"})
    with urllib.request.urlopen(req, timeout=12) as r:
        return json.load(r)


def lyrics(artist, title, duration, fetch_json=fetch_json):
    artist, title = clean(title, artist)
    key = hashlib.sha1(("v2|%s|%s|%d" % (artist.lower(), title.lower(), round(duration or 0))).encode()).hexdigest()
    path = os.path.join(CACHE, key + ".json")
    try:
        with open(path) as fh:
            return json.load(fh)
    except (OSError, ValueError):
        pass
    q = urllib.parse.urlencode({"track_name": title, "artist_name": artist})
    try:
        res = fetch_json("https://lrclib.net/api/search?" + q)
        if not res:
            res = fetch_json("https://lrclib.net/api/search?" + urllib.parse.urlencode({"q": artist + " " + title}))
    except Exception:
        return {"synced": False, "lines": [], "error": trad("Testi non raggiungibili")}
    best = pick(res if isinstance(res, list) else [], duration)
    out = lyrics_from(best)
    out.update(artist=artist, title=title, duration=(best or {}).get("duration"))
    os.makedirs(CACHE, exist_ok=True)
    with open(path, "w") as fh:
        json.dump(out, fh, ensure_ascii=False)
    return out


if __name__ == "__main__":
    if sys.argv[1:2] == ["kind"]:
        print(json.dumps(kind(json.loads(sys.argv[2] if len(sys.argv) > 2 else "{}"))))
    elif sys.argv[1:2] == ["now"]:
        print(json.dumps(now(" ".join(sys.argv[2:]))))
    elif sys.argv[1:2] == ["lyrics"]:
        a = sys.argv[2:] + ["", "", "0"]
        print(json.dumps(lyrics(a[0], a[1], float(a[2] or 0)), ensure_ascii=False))
