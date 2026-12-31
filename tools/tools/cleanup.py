"""Pulizia intelligente: mostra cosa occupa spazio e quanto si recupera; scegli tu cosa togliere.
Non cancella niente da sola. I file (doppioni, grandi) vanno nel Cestino, cioe' si possono recuperare;
le cache si ricreano da sole; svuotare il Cestino invece e' definitivo (e lo dice).
"""
import hashlib
import os
import re
import shutil
import subprocess
import threading
import time

import core
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import cartella, trad  # noqa: E402

H = core.HOME
CACHES = [  # (etichetta, percorso, nota)
    (trad("Miniature delle immagini"), os.path.join(H, ".cache/thumbnails"), trad("Si ricreano quando apri le cartelle")),
    (trad("Cache di Firefox"), os.path.join(H, ".cache/mozilla"), trad("Pagine e immagini già viste")),
    (trad("Cache di Firefox (Flatpak)"), os.path.join(H, ".var/app/org.mozilla.firefox/cache"), trad("Pagine e immagini già viste")),
    (trad("Cache di Chrome/Chromium"), os.path.join(H, ".cache/google-chrome"), trad("Pagine e immagini già viste")),
    (trad("Cache di Chromium"), os.path.join(H, ".cache/chromium"), trad("Pagine e immagini già viste")),
    (trad("Cache di Steam (pagine del negozio)"), os.path.join(H, ".steam/steam/appcache/httpcache"), trad("Si riscarica quando serve")),
    (trad("Cache dei pacchetti Python/npm"), os.path.join(H, ".cache/pip"), trad("Si riscarica quando serve")),
    (trad("Cache di npm"), os.path.join(H, ".npm/_cacache"), trad("Si riscarica quando serve")),
    (trad("Cache di Mocha OS"), os.path.join(H, ".cache/mochaglass-tools"), trad("Sfondi sfocati e anteprime")),
]
SCAN = [trad("Scaricati"), trad("Documenti"), trad("Immagini"), trad("Video"), trad("Musica"), "Desktop", "Downloads", "Documents", "Pictures"]
SCAN = list(dict.fromkeys([os.path.relpath(cartella(n, r), H) for n, r in (("DOWNLOAD", trad("Scaricati")), ("DOCUMENTS", trad("Documenti")), ("PICTURES", trad("Immagini")),
                                                                            ("VIDEOS", trad("Video")), ("MUSIC", trad("Musica")), ("DESKTOP", trad("Scrivania")))] + SCAN))


def size_of(path):
    total = 0
    for root, dirs, files in os.walk(path, onerror=lambda e: None):
        for f in files:
            try:
                total += os.lstat(os.path.join(root, f)).st_size
            except OSError:
                pass
    return total


def human(n):
    for unit, div in (("GB", 1e9), ("MB", 1e6), ("KB", 1e3)):
        if n >= div:
            return ("%.1f %s" % (n / div, unit)).replace(".", ",")
    return trad("%d byte") % n


# ------------------------------------------------------------------ logica (testata)
def duplicate_groups(entries, hasher):
    """entries: [(percorso, dimensione)]. Gruppi di file identici (stessa dimensione e stesso contenuto),
    il piu' vecchio/nome piu' corto per primo (quello da tenere)."""
    by_size = {}
    for p, s in entries:
        if s > 0:
            by_size.setdefault(s, []).append(p)
    groups = []
    for s, paths in by_size.items():
        if len(paths) < 2:
            continue
        by_hash = {}
        for p in paths:
            h = hasher(p)
            if h:
                by_hash.setdefault(h, []).append(p)
        for same in by_hash.values():
            if len(same) > 1:
                groups.append((s, sorted(same, key=lambda p: (len(os.path.basename(p)), p))))
    return sorted(groups, key=lambda g: -g[0] * (len(g[1]) - 1))


def unused_flatpaks(text):
    """Dall'elenco che stampa «flatpak uninstall --unused» (prima di chiedere conferma)."""
    refs = []
    for line in text.splitlines():
        m = re.match(r"^\s*\d+\.\s+(\S+)\s+(\S+)\s+(\S+)", line)
        if m:
            refs.append(m.group(1) + " " + m.group(2))
    return refs


# ------------------------------------------------------------------ analisi
def sha(p, limit=None):
    h = hashlib.sha1()
    try:
        with open(p, "rb") as fh:
            while True:
                b = fh.read(1 << 20)
                if not b:
                    break
                h.update(b)
    except OSError:
        return None
    return h.hexdigest()


def home_files():
    out = []
    for d in SCAN:
        base = os.path.join(H, d)
        for root, dirs, files in os.walk(base, onerror=lambda e: None):
            dirs[:] = [x for x in dirs if not x.startswith(".")]
            for f in files:
                p = os.path.join(root, f)
                try:
                    st = os.lstat(p)
                except OSError:
                    continue
                if os.path.islink(p):
                    continue
                out.append((p, st.st_size))
    return out


def analyse():
    items = []
    for label, path, note in CACHES:
        if os.path.isdir(path):
            s = size_of(path)
            if s > 5_000_000:
                items.append({"id": "cache:" + path, "kind": "cache", "title": label, "detail": note, "size": s,
                              "sizeText": human(s), "icon": "edit-clear-all", "danger": False})
    trash = os.path.join(H, ".local/share/Trash")
    s = size_of(os.path.join(trash, "files")) if os.path.isdir(trash) else 0
    if s > 0:
        items.append({"id": "trash", "kind": "trash", "title": trad("Svuota il Cestino"), "detail": trad("Definitivo: non si torna indietro"),
                      "size": s, "sizeText": human(s), "icon": "user-trash-full", "danger": True})
    if shutil.which("flatpak"):
        r = subprocess.run(["flatpak", "uninstall", "--unused"], input="n\n", capture_output=True, text=True, timeout=60)
        refs = unused_flatpaks(r.stdout)
        if refs:
            items.append({"id": "flatpak", "kind": "flatpak", "title": trad("%d componenti Flatpak non più usati") % len(refs),
                          "detail": ", ".join(r.split("/")[0] if "/" in r else r.split()[0] for r in refs[:3]) + ("…" if len(refs) > 3 else ""),
                          "size": 0, "sizeText": "", "icon": "flatpak-discover", "danger": False})
    files = home_files()
    big = sorted([f for f in files if f[1] >= 300_000_000], key=lambda f: -f[1])[:12]
    cand = [f for f in files if f[1] >= 1_000_000]
    groups = duplicate_groups(cand, sha)[:20]
    for s, same in groups:
        extra = same[1:]
        items.append({"id": "dup:" + "\n".join(extra), "kind": "dup", "title": trad("Doppione: ") + os.path.basename(same[0]),
                      "detail": trad("%s in più · tengo %s") % (trad("1 copia") if len(extra) == 1 else trad("%d copie") % len(extra), same[0].replace(H, "~")),
                      "size": s * len(extra), "sizeText": human(s * len(extra)), "icon": "edit-copy", "danger": False,
                      "path": same[0]})
    for p, s in big:
        items.append({"id": "big:" + p, "kind": "big", "title": os.path.basename(p), "detail": os.path.dirname(p).replace(H, "~"),
                      "size": s, "sizeText": human(s), "icon": "folder-documents", "danger": False, "path": p})
    du = shutil.disk_usage(H)
    return {"items": items, "free": human(du.free), "total": human(du.total), "usedPct": round(100 - du.free * 100 / du.total)}


def svuota_cestino():
    """Prima il programma di KDE: «gio» senza gvfs, che su un sistema appena installato non c'è, non sa svuotarlo."""
    for c in (["ktrash6", "--empty"], ["gio", "trash", "--empty"]):
        try:
            if subprocess.run(c, capture_output=True, timeout=300).returncode == 0:
                return True
        except (OSError, subprocess.SubprocessError):
            pass
    return False


def clean(ids):
    freed = 0
    for i in ids:
        kind, _, arg = i.partition(":")
        if kind == "cache" and arg.startswith(H) and os.path.isdir(arg):
            freed += size_of(arg)
            for e in os.listdir(arg):
                p = os.path.join(arg, e)
                shutil.rmtree(p, ignore_errors=True) if os.path.isdir(p) and not os.path.islink(p) else os.remove(p)
        elif kind == "trash":
            cestino = os.path.join(H, ".local/share/Trash/files")
            prima = size_of(cestino)
            svuota_cestino()
            freed += max(0, prima - size_of(cestino))
        elif kind == "flatpak":
            subprocess.run(["flatpak", "uninstall", "--unused", "-y", "--noninteractive"], capture_output=True, timeout=900)
        elif kind in ("dup", "big"):
            for p in arg.split("\n"):
                if p.startswith(H) and os.path.isfile(p):
                    s = os.path.getsize(p)
                    if subprocess.run(["gio", "trash", p], capture_output=True).returncode == 0:
                        freed += s
    return freed


def main(cmd, args):
    from PySide6.QtCore import QObject, Signal, Slot

    class Api(QObject):
        ready = Signal("QVariantMap")
        cleaned = Signal(str)
        mappa = Signal("QVariantMap")
        conto = Signal(int)

        def __init__(self):
            super().__init__()
            self.albero, self.radice, self.quando, self.giro = None, H, 0, 0

        @Slot(result=str)
        def scheda(self):
            return "mappa" if args and args[0] == "mappa" else "pulizia"

        @Slot(str, bool)
        def leggiMappa(self, radice, daccapo):
            """Prima quello che si ricorda, subito; poi si rilegge in sottofondo e si aggiorna."""
            from tools import spazio
            radice = radice or H
            self.giro += 1
            mio = self.giro
            if radice != self.radice or self.albero is None or daccapo:
                self.radice = radice
                self.albero, self.quando = spazio.ricordato(radice)
                self.mappa.emit({"pronta": bool(self.albero), "radice": radice, "quando": self.quando * 1000, "legge": True})

            def lavora():
                ultimo = [0.0]

                def passo(n):
                    if time.monotonic() - ultimo[0] > 0.25:
                        ultimo[0] = time.monotonic()
                        self.conto.emit(n)
                try:
                    a = spazio.leggi(radice, passo, lambda: mio != self.giro)
                except spazio.Fermato:
                    return
                spazio.ricorda(radice, a)
                self.albero, self.quando = a, int(time.time())
                self.mappa.emit({"pronta": True, "radice": radice, "quando": self.quando * 1000, "legge": False})
            threading.Thread(target=lavora, daemon=True).start()

        @Slot(str, float, float, result="QVariantMap")
        def vista(self, percorso, w, h):
            from tools import spazio
            n = spazio.trova(self.albero, self.radice, percorso) if self.albero else None
            if not n:
                return {"c": False, "voci": []}
            v = spazio.voci(n)
            if percorso == H:                                    # le cartelle nascoste hanno un nome che si capisce
                chi = {".local": trad("Programmi e giochi"), ".cache": trad("File temporanei"), ".config": trad("Impostazioni delle app"), ".var": trad("App Flatpak"),
                       ".wine": trad("Programmi Windows"), ".steam": "Steam", ".mozilla": "Firefox"}
                for x in v:
                    if x["nome"] in chi:
                        x["percorso"], x["nome"] = os.path.join(percorso, x["nome"]), "%s (%s)" % (chi[x["nome"]], x["nome"])
            for x, r in zip(v, spazio.riquadri([x["peso"] for x in v], w, h)):
                x.update(x=r[0], y=r[1], w=r[2], h=r[3], testo=human(x["peso"]), percorso=percorso if x.get("altro") else x.get("percorso") or os.path.join(percorso, x["nome"]))
            return {"c": True, "peso": human(n["s"]), "negate": n.get("x", 0), "voci": v}

        @Slot(str, bool)
        def apriCartella(self, p, cartella):
            subprocess.Popen(["dolphin", p] if cartella else ["dolphin", "--select", p], start_new_session=True)

        @Slot()
        def load(self):
            threading.Thread(target=lambda: self.ready.emit(analyse()), daemon=True).start()

        @Slot("QVariantList")
        def clean(self, ids):
            def work():
                n = clean([str(i) for i in ids])
                self.cleaned.emit(human(n))
            threading.Thread(target=work, daemon=True).start()

        @Slot(str)
        def show(self, path):
            subprocess.Popen(["dolphin", "--select", path], start_new_session=True)

    return core.run("Cleanup", Api())
