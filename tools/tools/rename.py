"""Rinomina intelligente: data di scatto, numerazione, pulizia, trova e sostituisci — con anteprima."""
import datetime
import os
import re
import unicodedata

PHOTO = {".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp", ".tif", ".tiff", ".dng", ".cr2", ".nef", ".arw", ".mp4", ".mov"}


def shot_date(path):
    """Data di scatto dall'EXIF (DateTimeOriginal), altrimenti data di modifica."""
    try:
        from PIL import Image
        with Image.open(path) as im:
            ex = im.getexif()
            raw = ex.get_ifd(0x8769).get(36867) or ex.get(306)
            if raw:
                return datetime.datetime.strptime(str(raw)[:19], "%Y:%m:%d %H:%M:%S")
    except Exception:
        pass
    return datetime.datetime.fromtimestamp(os.path.getmtime(path))


def clean(name):
    """minuscole, senza accenti, trattini al posto di spazi e simboli."""
    n = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    n = re.sub(r"[^A-Za-z0-9._-]+", "-", n).strip("-").lower()
    return re.sub(r"-{2,}", "-", n) or "file"


def plan(paths, mode, label="", start=1, find="", repl="", dates=None):
    """Nuovi nomi (solo il nome, stessa cartella). Senza collisioni con altri file o tra loro."""
    out, taken = [], set()
    digits = max(2, len(str(start + len(paths) - 1)))
    if mode == "data":
        dates = dates or {p: shot_date(p) for p in paths}
        paths = sorted(paths, key=lambda p: dates[p])
    for i, p in enumerate(paths):
        d, base = os.path.split(p)
        stem, ext = os.path.splitext(base)
        if mode == "data":
            new = dates[p].strftime("%Y-%m-%d %H.%M.%S") + (" " + label.strip() if label.strip() else "") + ext.lower()
        elif mode == "numera":
            new = "%s %0*d%s" % (label.strip() or "File", digits, start + i, ext.lower())
        elif mode == "pulisci":
            new = clean(stem) + ext.lower()
        elif mode == "sostituisci":
            new = (stem.replace(find, repl) if find else stem) + ext
        else:
            new = base
        cand, k = new, 2
        while (cand != base and os.path.exists(os.path.join(d, cand))) or cand in taken:
            s, e = os.path.splitext(new)
            cand, k = "%s (%d)%s" % (s, k, e), k + 1
        taken.add(cand)
        out.append((p, cand))
    return out


def main(cmd, args):
    from PySide6.QtCore import QObject, Slot
    import core

    paths = [os.path.abspath(a) for a in args if os.path.isfile(a)]
    if not paths:
        return 1
    dates = {}

    class Api(QObject):
        @Slot(result=bool)
        def photos(self):
            return all(os.path.splitext(p)[1].lower() in PHOTO for p in paths)

        @Slot(str, str, int, str, str, result="QVariantList")
        def preview(self, mode, label, start, find, repl):
            if mode == "data" and not dates:
                dates.update({p: shot_date(p) for p in paths})
            return [{"old": os.path.basename(p), "new": n, "same": os.path.basename(p) == n}
                    for p, n in plan(paths, mode, label, start, find, repl, dates)]

        @Slot(str, str, int, str, str, result=int)
        def apply(self, mode, label, start, find, repl):
            pl = plan(paths, mode, label, start, find, repl, dates)
            # in due passaggi, cosi' gli scambi di nome tra i file selezionati non si pestano
            tmp = []
            for p, n in pl:
                if os.path.basename(p) != n:
                    t = p + ".mg-rinomina"
                    os.rename(p, t)
                    tmp.append((t, os.path.join(os.path.dirname(p), n)))
            for t, final in tmp:
                os.rename(t, final)
            core.notify("File rinominati", "%d file" % len(tmp), "edit-rename")
            return len(tmp)

    return core.run("Rename", Api(), props={"fileCount": len(paths)})
