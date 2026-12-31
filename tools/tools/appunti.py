"""Appunti: quello che hai copiato, in ogni forma, le copie recenti e le frasi pronte. Si cerca in tutto, Invio incolla.

  mt.py appunti

Le tre scorciatoie di sempre restano: Meta+V (cronologia di KDE), Meta+Shift+V (Incolla come…), Meta+Alt+T (Frasi pronte).
"""
import ast
import os
import subprocess
import sys

import core
from tools import incolla, snippets
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
import frasi  # noqa: E402
from lingua import trad  # noqa: E402

QUANTE = 30
MT = [sys.executable, os.path.join(core.HERE, "mt.py")]


def cronologia(uscita, adesso=""):
    """Le copie recenti dall'uscita di gdbus, senza vuote, doppie e quella che è già negli appunti."""
    try:
        v = ast.literal_eval(uscita.strip())
        v = v[0] if isinstance(v, tuple) else v
    except (ValueError, SyntaxError):
        return []
    out = []
    for x in v if isinstance(v, list) else []:
        if isinstance(x, str) and x.strip() and x.strip() != adesso.strip() and x not in out:
            out.append(x)
    return out[:QUANTE]


def klipper():
    try:
        return subprocess.run(["gdbus", "call", "--session", "--dest", "org.kde.klipper", "--object-path", "/klipper",
                               "--method", "org.kde.klipper.klipper.getClipboardHistoryMenu"], capture_output=True, text=True, timeout=3).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def corta(t, n=160):
    t = " ".join(t.split())
    return t if len(t) <= n else t[:n - 1] + "…"


def righe(q, copie, frasi):
    """Le righe della lista, già divise: prima le copie, poi le frasi. `n` è il posto nell'elenco da cui vengono."""
    parole = q.lower().split()
    va = lambda *t: all(any(p in x.lower() for x in t) for p in parole)
    a = [{"tipo": "copia", "n": i, "testo": corta(x), "sotto": "", "gruppo": trad("Copiati di recente")} for i, x in enumerate(copie) if va(x)]
    b = [{"tipo": "frase", "n": i, "testo": corta(snippets.expand(f["text"])) or trad("Vuota: scrivila con Gestisci"), "sotto": f["code"], "gruppo": trad("Frasi pronte")}
         for i, f in enumerate(frasi) if va(f["code"], f["text"], f.get("note") or "")]
    return (a if parole else a[:3]) + b


def main(cmd, args):
    from PySide6.QtCore import QObject, Slot
    d = incolla.leggi()
    adesso = incolla._wl("--type", "text") if d["tipo"] == "testo" else ""
    copie, frasi, poi = cronologia(klipper(), adesso), snippets.load(), []

    class Api(QObject):
        @Slot(result="QVariantMap")
        def dati(self):
            f = [{"nome": x["nome"], "i": i} for i, x in enumerate(d["forme"])]
            if d.get("traduci"):
                f.append({"nome": trad("Traduci"), "i": len(d["forme"])})
            return {"titolo": corta(d["titolo"], 34), "tipo": d["tipo"], "forme": f}

        @Slot(str, result="QVariantList")
        def cerca(self, q):
            return righe(q, copie, frasi)

        @Slot(int, result=bool)
        def forma(self, i):
            """True: la finestra può chiudersi; False: si nasconde e finisce incolla_ricco()."""
            if 0 <= i < len(d["forme"]) and d["forme"][i].get("html"):
                incolla.incolla_ricco(d["forme"][i])
                return False
            poi.append(("forma", i))
            return True

        @Slot(str, int)
        def scegli(self, tipo, n):
            poi.append((tipo, n))

        @Slot()
        def gestisci(self):
            subprocess.Popen(MT + ["testo"], start_new_session=True)

    def incolla_scelta(_rc):
        if not poi:
            return
        # la finestra di prima è di nuovo attiva
        tipo, n = poi[0]
        if tipo == "copia":
            snippets.paste(copie[n])
        elif tipo == "frase":
            snippets.insert(frasi[n]["code"])
        else:
            incolla.incolla_forma(d, n)

    return core.run("Appunti", Api(), fine=incolla_scelta)
