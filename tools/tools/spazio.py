"""Cosa occupa spazio: legge le cartelle e le dispone in una mappa a riquadri (scheda di Pulizia).

Conta i blocchi davvero usati sul disco, una volta sola per i file con più nomi. Con le istantanee e la
compressione di Btrfs il totale non torna mai al byte: la finestra lo dice.
"""
import json
import os
import time

import core
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

MEMORIA = os.path.join(core.HOME, ".cache/mochaglass-tools/spazio.json")
SALTA = {"/proc", "/sys", "/dev", "/run", "/tmp", "/.snapshots", "/home/.snapshots", "/mnt", "/media", "/var/lib/snapd/snap", "/snap"}
MINIMO = 1_000_000                                       # sotto 1 MB finisce in «altro»


class Fermato(Exception):
    pass


def leggi(radice, avanza=lambda n: None, fermo=lambda: False):
    """Albero {n: nome, s: byte, d: [cartelle], f: [[file, byte]]}, dal più grande; le briciole si sommano soltanto."""
    visti, conto = set(), [0]

    def giro(p, nome):
        if fermo():
            raise Fermato()
        tot, dd, ff = 0, [], []
        try:
            voci = list(os.scandir(p))
        except OSError:
            return {"n": nome, "s": 0, "x": 1}            # non si può leggere: si dice, non si finge vuota
        negate = 0
        for v in voci:
            try:
                if v.is_symlink():
                    continue
                if v.is_dir(follow_symlinks=False):
                    if v.path in SALTA or (os.path.ismount(v.path) and v.path not in ("/home", "/var", "/root", "/opt", "/srv", "/usr", "/boot")):
                        continue
                    f = giro(v.path, v.name)
                    negate += f.get("x", 0)
                    tot += f["s"]
                    if f["s"] >= MINIMO:
                        dd.append(f)
                else:
                    st = v.stat(follow_symlinks=False)
                    if st.st_nlink > 1:
                        if (st.st_dev, st.st_ino) in visti:
                            continue
                        visti.add((st.st_dev, st.st_ino))
                    b = st.st_blocks * 512
                    tot += b
                    if b >= MINIMO:
                        ff.append([v.name, b])
            except OSError:
                continue
        conto[0] += len(voci)
        avanza(conto[0])
        r = {"n": nome, "s": tot}
        if dd:
            r["d"] = sorted(dd, key=lambda x: -x["s"])
        if ff:
            r["f"] = sorted(ff, key=lambda x: -x[1])[:60]
        if negate:
            r["x"] = negate
        return r

    import sys
    sys.setrecursionlimit(max(5000, sys.getrecursionlimit()))
    return giro(radice, radice)


def trova(albero, radice, percorso):
    rel = os.path.relpath(percorso, radice)
    n = albero
    for pezzo in [] if rel == "." else rel.split("/"):
        n = next((x for x in n.get("d", []) if x["n"] == pezzo), None)
        if n is None:
            return None
    return n


def voci(nodo, quante=28):
    """Cosa si vede in una cartella: sottocartelle e file grandi insieme, il resto in «altro»."""
    lst = [{"nome": d["n"], "peso": d["s"], "cartella": True} for d in nodo.get("d", [])]
    lst += [{"nome": f, "peso": s, "cartella": False} for f, s in nodo.get("f", [])]
    lst.sort(key=lambda x: -x["peso"])
    taglio = nodo["s"] * 0.004                           # riquadri invisibili: inutili
    su = [x for x in lst[:quante] if x["peso"] >= taglio]
    resto = nodo["s"] - sum(x["peso"] for x in su)
    if resto > 0:
        su.append({"nome": trad("Altro"), "peso": resto, "cartella": False, "altro": True})
    return su


def riquadri(pesi, w, h):
    """Mappa a riquadri «squarified»: aree proporzionali, forme più quadrate possibile. -> [(x, y, w, h)]"""
    tot = sum(pesi)
    if tot <= 0 or w <= 0 or h <= 0:
        return [(0, 0, 0, 0) for _ in pesi]
    ord_ = sorted(range(len(pesi)), key=lambda i: -pesi[i])
    aree = [pesi[i] * w * h / tot for i in ord_]
    out = [(0, 0, 0, 0)] * len(pesi)
    x = y = 0.0
    i = 0

    def peggio(riga, lato):
        s = sum(riga)
        return max(lato * lato * max(riga) / (s * s), s * s / (lato * lato * max(min(riga), 1e-12)))

    while i < len(aree):
        lato = min(w, h)
        riga = [aree[i]]
        while i + len(riga) < len(aree) and peggio(riga + [aree[i + len(riga)]], lato) <= peggio(riga, lato):
            riga.append(aree[i + len(riga)])
        s = sum(riga)
        spesso = s / lato if lato else 0
        pos = 0.0
        for k, a in enumerate(riga):
            lungo = a / spesso if spesso else 0
            out[ord_[i + k]] = (x, y + pos, spesso, lungo) if w >= h else (x + pos, y, lungo, spesso)
            pos += lungo
        if w >= h:
            x, w = x + spesso, max(0.0, w - spesso)
        else:
            y, h = y + spesso, max(0.0, h - spesso)
        i += len(riga)
    return out


def ricorda(radice, albero):
    os.makedirs(os.path.dirname(MEMORIA), exist_ok=True)
    tutto = core.load_json(MEMORIA, {})
    tutto = tutto if isinstance(tutto, dict) else {}
    tutto[radice] = {"quando": int(time.time()), "albero": albero}
    fd = os.open(MEMORIA + ".tmp", os.O_CREAT | os.O_WRONLY | os.O_TRUNC, 0o600)     # nomi di file: solo per chi li possiede
    with os.fdopen(fd, "w") as fh:
        json.dump(tutto, fh, ensure_ascii=False)
    os.replace(MEMORIA + ".tmp", MEMORIA)


def ricordato(radice):
    r = core.load_json(MEMORIA, {})
    r = r.get(radice) if isinstance(r, dict) else None
    return (r["albero"], r["quando"]) if r else (None, 0)
