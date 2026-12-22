#!/usr/bin/env python3
"""Miniature 220x220 degli sfondi per l'analisi dei colori, in cache.
Uso: thumb.py SFONDO...        stampa la miniatura di ogni sfondo (file o pacchetto KDE)
     thumb.py --warm CARTELLA... prepara in anticipo le miniature di tutti gli sfondi trovati
La chiave della cache e' percorso + data di modifica + dimensione: se l'immagine cambia,
la miniatura si rifa'. Decodificare un PNG 5120x2880 costa secondi, la miniatura millisecondi."""
import hashlib, importlib.util, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.environ.get("MOCHAGLASS_THUMB_CACHE",
                       os.path.join(os.path.expanduser("~/.cache"), "mochaglass-accent", "thumbs"))
_spec = importlib.util.spec_from_file_location("resolve_wallpaper", os.path.join(HERE, "resolve-wallpaper.py"))
rw = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(rw)


def thumb(img):
    st = os.stat(img)
    key = hashlib.sha1(("%s|%d|%d" % (os.path.realpath(img), st.st_mtime_ns, st.st_size)).encode()).hexdigest()
    out = os.path.join(CACHE, key + ".png")
    if os.path.exists(out):
        return out
    os.makedirs(CACHE, exist_ok=True)
    tmp = out + ".%d.tmp.png" % os.getpid()
    # jpeg:size fa decodificare i JPEG gia' ridotti (molto piu' veloce)
    r = subprocess.run(["magick", "-define", "jpeg:size=440x440", img + "[0]", "-resize", "220x220!", tmp],
                       capture_output=True)
    if r.returncode != 0 or not os.path.exists(tmp):
        return None
    os.replace(tmp, out)
    return out


def warm(dirs):
    seen = set()
    for top in dirs:
        if not os.path.isdir(top):
            continue
        for root, subdirs, files in os.walk(top):
            if os.path.isdir(os.path.join(root, "contents")):      # pacchetto KDE
                img = rw.resolve(root)
                subdirs[:] = []
                if img and img not in seen:
                    seen.add(img); thumb(img)
                continue
            for f in files:
                p = os.path.join(root, f)
                if f.lower().endswith(rw.EXT) and "/contents/" not in p and p not in seen:
                    seen.add(p); thumb(p)


def main(args):
    if args[:1] == ["--warm"]:
        warm(args[1:])
        return
    for a in args:
        img = rw.resolve(a)
        if img:
            t = thumb(img)
            if t:
                print(t)


if __name__ == "__main__":
    main(sys.argv[1:])
