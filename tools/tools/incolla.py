"""«Incolla come…»: quello che hai copiato, nella forma che ti serve. Meta+Shift+V, poi un numero.

Riconosce il contenuto (testo, link, tabella, JSON, misura, immagine, file) e propone solo le forme utili.
L'originale resta negli appunti: dopo aver incollato torna al suo posto.
    mt.py incolla
"""
import json
import os
import re
import subprocess
import tempfile
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import core

SPIE = re.compile(r"^(utm_\w+|fbclid|gclid|dclid|msclkid|igshid|igsh|mc_eid|mc_cid|si|ref_src|ref_url|_hsenc|_hsmi|yclid|twclid|ttclid)$", re.I)
CORTE = {"di", "a", "da", "in", "con", "su", "per", "tra", "fra", "il", "lo", "la", "i", "gli", "le", "un", "uno", "una", "e", "o", "del",
         "dello", "della", "dei", "degli", "delle", "al", "allo", "alla", "ai", "agli", "alle", "dal", "dalla", "nel", "nella", "sul", "sulla"}


# ------------------------------------------------------------------ logica (testata)
def link_pulito(u):
    p = urlsplit(u)
    # «si» è una spia solo nei link di YouTube e Spotify; altrove può voler dire qualcosa
    spia = lambda k: SPIE.match(k) and (k.lower() != "si" or re.search(r"(youtu\.?be|spotify)", p.netloc))
    q = parse_qsl(p.query, keep_blank_values=True)
    buoni = [(k, v) for k, v in q if not spia(k)]
    return u if len(buoni) == len(q) else urlunsplit((p.scheme, p.netloc, p.path, urlencode(buoni), p.fragment))


def frase(t):
    """Tutto minuscolo, con la maiuscola a inizio frase."""
    return re.sub(r"(^|[.!?]\s+|\n\s*)([^\W\d_])", lambda m: m.group(1) + m.group(2).upper(), t.lower())


def titolo(t):
    n = [0]

    def una(m):
        n[0] += 1
        p = m.group(0).lower()
        return p if n[0] > 1 and p in CORTE else p[:1].upper() + p[1:]
    return re.sub(r"[^\W\d_]+", una, t)


def righe_piene(t):
    return [r.strip() for r in t.splitlines() if r.strip()]


def una_riga(t):
    """Unisce le righe e ricuce le parole spezzate a fine riga (i testi copiati dai PDF)."""
    return " ".join(re.sub(r"([^\W\d_])-\n\s*([a-zà-ù])", r"\1\2", t).split())


def tabella(t):
    """Righe con tabulazioni (da Calc, Excel o un sito) -> tabella Markdown."""
    r = [x.split("\t") for x in t.strip("\n").splitlines() if x.strip()]
    if len(r) < 2 or min(len(x) for x in r) < 2:
        return ""
    n = max(len(x) for x in r)
    fai = lambda x: "| " + " | ".join(c.strip().replace("|", "\\|") for c in x + [""] * (n - len(x))) + " |"
    return "\n".join([fai(r[0]), "|" + " --- |" * n] + [fai(x) for x in r[1:]])


def forme(testo, formattato=False, file=(), misura=None):
    """-> [{nome, testo, icona}] al massimo 8, senza doppioni né forme uguali all'originale."""
    out = []
    visti = set() if formattato else {testo}

    def agg(nome, t, icona):
        if t and t not in visti and len(out) < 8:
            visti.add(t)
            out.append({"nome": nome, "testo": t, "icona": icona})
    if file:
        agg("Percorso", "\n".join(file), "folder")
        agg("Solo il nome", "\n".join(os.path.basename(f.rstrip("/")) for f in file), "tag")
        agg("Percorso tra virgolette", " ".join("'%s'" % f.replace("'", "'\\''") for f in file), "utilities-terminal")
        return out
    t = testo.strip()
    if not t:
        return out
    if formattato:
        agg("Senza formattazione", testo, "edit-paste-symbolic")
    if re.fullmatch(r"https?://\S+", t):
        agg("Link pulito", link_pulito(t), "edit-clear-history")
        agg("Solo il sito", re.sub(r"^www\.", "", urlsplit(t).netloc), "internet-services")
        agg("Link Markdown", "[%s](%s)" % (re.sub(r"^www\.", "", urlsplit(t).netloc), link_pulito(t)), "insert-link")
        return out
    if misura:
        agg("Convertito", misura, "accessories-calculator")
    if t[0] in "{[":
        try:
            d = json.loads(t)
            agg("JSON ordinato", json.dumps(d, indent=2, ensure_ascii=False), "code-context")
            agg("JSON su una riga", json.dumps(d, ensure_ascii=False, separators=(",", ":")), "format-justify-left")
            return out
        except ValueError:
            pass
    agg("Tabella Markdown", tabella(testo), "table")
    r = righe_piene(testo)
    agg("Tutto su una riga" if len(r) > 1 else "Senza spazi in più", una_riga(testo), "format-justify-left")
    if len(r) > 1:
        agg("Elenco puntato", "\n".join("- " + re.sub(r"^([-*•·]|\d+[.)])\s+", "", x) for x in r), "format-list-unordered")
    if re.search(r"[^\W\d_]", t):
        agg("MAIUSCOLO", testo.upper(), "format-text-uppercase")
        agg("minuscolo", testo.lower(), "format-text-lowercase")
        agg("Prima lettera maiuscola", frase(testo), "format-text-capitalize")
        if len(t) <= 120 and len(r) == 1:
            agg("Come Un Titolo", titolo(testo), "draw-text")
    return out


# ------------------------------------------------------------------ appunti
def _wl(*args, binario=False):
    r = subprocess.run(["wl-paste", "--no-newline"] + list(args), capture_output=True, timeout=3)
    return r.stdout if binario else r.stdout.decode("utf-8", "replace")


def leggi():
    """-> {tipo: testo|immagine|file|vuoto, …, forme}"""
    from tools import island
    tipi = subprocess.run(["wl-paste", "--list-types"], capture_output=True, text=True, timeout=3).stdout.split()
    if "x-kde-passwordManagerHint" in tipi:
        return {"tipo": "segreto", "titolo": "È una password", "forme": []}
    file = island.clipboard_files()
    if file:
        return {"tipo": "file", "titolo": os.path.basename(file[0]) if len(file) == 1 else "%d file" % len(file), "forme": forme("", file=file)}
    testuali = any(t.startswith("text/plain") or t in ("UTF8_STRING", "STRING", "TEXT") for t in tipi)
    if not testuali and any(t.startswith("image/") for t in tipi):
        return {"tipo": "immagine", "titolo": "Un'immagine", "forme": [{"nome": "Il testo che c'è dentro", "testo": "", "icona": "edit-select-text", "ocr": True}]}
    testo = _wl("--type", "text") if testuali else ""
    if not testo.strip():
        return {"tipo": "vuoto", "titolo": "Gli appunti sono vuoti", "forme": []}
    m = island.misura(testo.strip(), rete=False) if len(testo) < 60 else None
    return {"tipo": "testo", "titolo": " ".join(testo.split())[:80],
            "forme": forme(testo, "text/html" in tipi or "text/rtf" in tipi, misura=(m or {}).get("result", "")), "traduci": len(testo) > 3 and bool(re.search(r"[^\W\d_]{2}", testo))}


def testo_immagine():
    from tools import island
    with tempfile.NamedTemporaryFile(suffix=".png") as fh:
        fh.write(_wl("--type", "image/png", binario=True))
        fh.flush()
        return island.leggi_testo(fh.name)


def main(cmd, args):
    from PySide6.QtCore import QObject, Slot
    d = leggi()
    scelta = []

    class Api(QObject):
        @Slot(result="QVariantMap")
        def dati(self):
            v = [dict(f, anteprima=" ⏎ ".join(f["testo"].split("\n"))[:140]) for f in d["forme"]]
            if d.get("traduci"):
                v.append({"nome": "Traduci", "testo": "", "icona": "translate", "anteprima": "Apre Mocha AI", "ai": True})
            return {"titolo": d["titolo"], "tipo": d["tipo"], "forme": v}

        @Slot(int)
        def scegli(self, i):
            scelta.append(i)

    rc = core.run("Incolla", Api(), layer=True)
    if scelta:                                   # la finestra di prima è di nuovo attiva
        i = scelta[0]
        if i >= len(d["forme"]):
            subprocess.Popen(["python3", os.path.join(core.HERE, "mt.py"), "chiedi", "--appunti", "traduci"], start_new_session=True)
            return rc
        from tools import snippets
        t = testo_immagine() if d["forme"][i].get("ocr") else d["forme"][i]["testo"]
        if t:
            snippets.paste(t)
        else:
            core.osd("Qui non trovo testo", "dialog-warning")
    return rc
