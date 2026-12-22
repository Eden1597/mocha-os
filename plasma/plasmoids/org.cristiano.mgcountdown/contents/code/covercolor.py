#!/usr/bin/env python3
"""Colore della copertina in riproduzione: il piu' vivace tra i colori principali (vuoto se e' tutta grigia).
  covercolor.py <artUrl>   ->  #rrggbb  (file:// o https://, con piccola cache)"""
import colorsys
import hashlib
import os
import subprocess
import sys
import urllib.parse
import urllib.request

CACHE = os.path.expanduser("~/.cache/mochaglass-widgets/covers")


def local(url):
    if url.startswith("file://"):
        return urllib.parse.unquote(url[7:])
    if url.startswith("/"):
        return url
    return None


def download(url):
    os.makedirs(CACHE, exist_ok=True)
    p = os.path.join(CACHE, hashlib.sha1(url.encode()).hexdigest()[:16])
    if not os.path.exists(p):
        req = urllib.request.Request(url, headers={"User-Agent": "mochaglass-widgets"})
        with urllib.request.urlopen(req, timeout=8) as r, open(p + ".tmp", "wb") as fh:
            fh.write(r.read(5_000_000))
        os.replace(p + ".tmp", p)
    return p


def histogram(path):
    r = subprocess.run(["magick", path + "[0]", "-resize", "48x48!", "-colors", "6", "-format", "%c", "histogram:info:"],
                       capture_output=True, text=True, timeout=20)
    out = []
    for line in r.stdout.splitlines():
        try:
            n = int(line.split(":")[0])
            rgb = line.split("(")[1].split(")")[0].split(",")[:3]
            out.append((n, tuple(int(float(v)) for v in rgb)))
        except (IndexError, ValueError):
            continue
    return out


def pick(hist):
    best, score = "", 0.0
    total = sum(n for n, _ in hist) or 1
    for n, (r, g, b) in hist:
        h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
        if s < 0.25 or l < 0.15 or l > 0.88:
            continue
        sc = s * (0.4 + n / total)
        if sc > score:
            best, score = "#%02x%02x%02x" % (r, g, b), sc
    return best


def main(url):
    try:
        path = local(url) or (download(url) if url.startswith(("http://", "https://")) else None)
        print(pick(histogram(path)) if path else "")
    except Exception:
        print("")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
