"""Anteprima veloce: immagini, PDF, video/audio, testo; per il resto icona e informazioni."""
import os
import subprocess
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

TEXT_MAX = 300_000
IMAGE = {"png", "jpg", "jpeg", "webp", "gif", "bmp", "svg", "avif", "jxl", "tif", "tiff", "ico", "heic"}
TEXTY = ("text/", "application/json", "application/xml", "application/x-shellscript", "application/javascript",
         "application/x-yaml", "application/toml", "application/x-desktop", "application/sql")


def human(n):
    for u in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or u == "TB":
            return ("%d %s" % (n, u)) if u == "B" else ("%.1f %s" % (n, u)).replace(".", ",")
        n /= 1024


def kind_of(path, mime):
    ext = path.rsplit(".", 1)[-1].lower() if "." in os.path.basename(path) else ""
    if os.path.isdir(path):
        return "folder"
    if ext in IMAGE or mime.startswith("image/"):
        return "image"
    if mime == "application/pdf":
        return "pdf"
    if mime.startswith("video/"):
        return "video"
    if mime.startswith("audio/"):
        return "audio"
    if mime.startswith(TEXTY) or mime.endswith(("+xml", "+json")):
        return "text"
    return "other"


def siblings(path):
    """File visibili della stessa cartella, nell'ordine di Dolphin (nome, senza maiuscole)."""
    d = os.path.dirname(os.path.abspath(path))
    try:
        names = [n for n in os.listdir(d) if not n.startswith(".")]
    except OSError:
        return [path]
    names.sort(key=lambda n: (not os.path.isdir(os.path.join(d, n)), n.casefold()))
    return [os.path.join(d, n) for n in names]


def main(cmd, args):
    from PySide6.QtCore import QObject, QUrl, Slot
    from PySide6.QtCore import QMimeDatabase
    import core

    files = [os.path.abspath(a) for a in args if os.path.exists(a)]
    if not files:
        return 1
    if len(files) == 1:
        lst = siblings(files[0])
        idx = lst.index(files[0]) if files[0] in lst else 0
    else:
        lst, idx = files, 0
    mdb = QMimeDatabase()

    class Api(QObject):
        @Slot(result=int)
        def count(self):
            return len(lst)

        @Slot(result=int)
        def start(self):
            return idx

        @Slot(int, result="QVariantMap")
        def info(self, i):
            p = lst[i % len(lst)]
            mt = mdb.mimeTypeForFile(p)
            mime = mt.name()
            kind = kind_of(p, mime)
            st = os.stat(p)
            out = {"path": p, "name": os.path.basename(p), "kind": kind, "mime": mt.comment() or mime,
                   "icon": mt.iconName() if kind != "folder" else "folder", "url": QUrl.fromLocalFile(p).toString(),
                   "size": human(st.st_size) if kind != "folder" else trad("%d elementi") % len(os.listdir(p)),
                   "text": ""}
            if kind == "text":
                with open(p, "rb") as fh:
                    raw = fh.read(TEXT_MAX)
                out["text"] = raw.decode("utf-8", "replace") + ("\n…" if st.st_size > TEXT_MAX else "")
            return out

        @Slot(str)
        def open(self, p):
            subprocess.Popen(["xdg-open", p])

        @Slot(str)
        def reveal(self, p):
            subprocess.Popen(["dolphin", "--select", p])

    return core.run("QuickLook", Api())
