#!/usr/bin/env python3
"""Trasforma gli sfondi di Plasma in file immagine, uno per riga.
Un file resta com'e'. Un pacchetto KDE (cartella con contents/images) diventa la sua
immagine piu' grande, preferendo la versione scura (images_dark) e quella orizzontale.
Percorsi inesistenti o pacchetti vuoti vengono saltati."""
import hashlib, os, re, sys

EXT = (".jpg", ".jpeg", ".png", ".webp", ".avif", ".jxl", ".bmp")


def best_image(folder):
    best = None
    for n in os.listdir(folder):
        if not n.lower().endswith(EXT):
            continue
        m = re.match(r"(\d+)x(\d+)", n)
        w, h = (int(m.group(1)), int(m.group(2))) if m else (0, 0)
        key = (w >= h, w * h, n)          # prima orizzontale, poi la piu' grande
        if best is None or key > best[0]:
            best = (key, os.path.join(folder, n))
    return best[1] if best else None


def resolve(path):
    path = path.replace("file://", "").rstrip("/") or "/"
    if os.path.isfile(path):
        return path
    for sub in ("contents/images_dark", "contents/images"):
        folder = os.path.join(path, sub)
        if os.path.isdir(folder):
            img = best_image(folder)
            if img:
                return img
    return None


def pulito(path, nomi=os.path.expanduser("~/.local/share/mochaglass-accent/nomi")):
    """Plasma legge lo sfondo come indirizzo: # ? % nel nome lo spezzano. Si passa da un collegamento dal nome semplice."""
    if not re.search(r"[#?%]", path):
        return path
    vero = path.rstrip("/")
    link = os.path.join(nomi, hashlib.sha1(vero.encode()).hexdigest()[:16] + os.path.splitext(vero)[1].lower())
    try:
        os.makedirs(nomi, exist_ok=True)
        if os.path.lexists(link):
            os.remove(link)
        os.symlink(vero, link)
    except OSError:
        return path
    return link + ("/" if path.endswith("/") else "")


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        img = resolve(arg)
        if img:
            print(img)
