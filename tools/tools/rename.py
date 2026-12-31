"""Rinomina intelligente: data di scatto, numerazione, pulizia, trova e sostituisci — con anteprima."""
import datetime
import os
import re
import unicodedata
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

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


def lecito(nome, base):
    """Un nome che il disco accetta: senza «/» né caratteri di controllo, non vuoto, non troppo lungo."""
    stem, ext = os.path.splitext(re.sub(r"[/\x00-\x1f]+", "-", nome))
    if not stem.strip(" .") or stem == nome and stem.startswith(".") and not base.startswith("."):
        return base
    while len((stem + ext).encode()) > 240:          # 255 è il limite, e può servire « (2)»
        stem = stem[:-1]
    return stem + ext


def plan(paths, mode, label="", start=1, find="", repl="", dates=None):
    """Nuovi nomi (solo il nome, stessa cartella). Senza collisioni con altri file o tra loro."""
    digits = max(2, len(str(start + len(paths) - 1)))
    if mode == "data":
        dates = dates or {p: shot_date(p) for p in paths}
        paths = sorted(paths, key=lambda p: dates[p])
    voluti = {}
    for i, p in enumerate(paths):
        base = os.path.basename(p)
        stem, ext = os.path.splitext(base)
        if mode == "data":
            new = dates[p].strftime("%Y-%m-%d %H.%M.%S") + (" " + label.strip() if label.strip() else "") + ext.lower()
        elif mode == "numera":
            new = "%s %0*d%s" % (label.strip() or trad("File"), digits, start + i, ext.lower())
        elif mode == "pulisci":
            new = clean(stem) + ext.lower()
        elif mode == "sostituisci":
            new = (stem.replace(find, repl) if find else stem) + ext
        else:
            new = base
        voluti[p] = lecito(new, base)
    # chi tiene il suo nome lo tiene; chi lo cambia lascia libero quello vecchio, che un altro scelto può prendere
    presi = {p for p in paths if voluti[p] == os.path.basename(p)}
    liberi = set(paths) - presi
    out = []
    for p in paths:
        d, new = os.path.dirname(p), voluti[p]
        if p in presi:
            out.append((p, new))
            continue
        cand, k = new, 2
        while (q := os.path.join(d, cand)) in presi or (os.path.lexists(q) and q not in liberi):
            s, e = os.path.splitext(new)
            cand, k = "%s (%d)%s" % (s, k, e), k + 1
        presi.add(q)
        out.append((p, cand))
    return out


def esegui(pl):
    """Rinomina in due passaggi, così gli scambi di nome non si pestano. Se qualcosa va storto rimette tutto com'era."""
    fatti = []                                        # (adesso, prima)
    def sposta(da, a):
        if os.path.lexists(a):
            raise FileExistsError(a)
        os.rename(da, a)
        fatti.append((a, da))
    try:
        tmp = []
        for i, (p, n) in enumerate(pl):
            if os.path.basename(p) != n:
                d = os.path.dirname(p)
                t = os.path.join(d, ".mocha-rinomina-%d-%d" % (os.getpid(), i))
                sposta(p, t)
                tmp.append((t, os.path.join(d, n)))
        for t, finale in tmp:
            sposta(t, finale)
        return len(tmp)
    except OSError:
        for ora, prima in reversed(fatti):
            try:
                os.rename(ora, prima)
            except OSError:
                pass
        return -1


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
            n = esegui(pl)
            if n < 0:
                core.notify(trad("Nomi non cambiati"), trad("In questa cartella non si può scrivere, oppure un file è cambiato nel frattempo. È tutto come prima."), "dialog-warning")
            elif n == 0:
                core.notify(trad("Niente da rinominare"), trad("I nomi erano già così."), "edit-rename")
            else:
                core.notify(trad("File rinominati") if n > 1 else trad("File rinominato"), trad("%d file") % n if n > 1 else next(b for a, b in pl if os.path.basename(a) != b), "edit-rename")
            return n

    return core.run("Rename", Api(), props={"fileCount": len(paths)})
