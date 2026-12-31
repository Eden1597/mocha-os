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
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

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


NUMERI = "mezzo|mezza|un|uno|una|un'|due|tre|quattro|cinque|sei|sette|otto|nove|dieci|dodici|qualche|poco|poca|q\\.? ?b\\.?|quanto basta"
QUANTITA = re.compile(r"(?:[€$£~]\s?)?[+-]?\d|(?:%s)(?![^\W\d_])" % NUMERI, re.I)
PRIMA_QUANTO = re.compile(r"((?:[€$£]\s?)?\d+(?:[.,/]\d+)?(?:\s?(?:kg|hg|g|gr|mg|l|dl|cl|ml|cm|mm|km|m|€|%%|ore|ora|min|minuti|pezzi|fette|fogli|cucchiai|cucchiaini|cucchiaio|cucchiaino|bicchieri|bicchiere|tazze|tazza|litri|litro|grammi|chili|chilo)(?![^\W\d_]))?|(?:%s)(?![^\W\d_])(?:\s(?:litro|litri|chilo|chili|bicchiere|tazza|cucchiaio|cucchiaino|bustina|pizzico|spicchio))?)\s+(?:di\s+|d['’]\s?)?([^\W\d_].*)" % NUMERI, re.I)


def coppia(pezzo):
    """«uova 2», «200 g di farina», «Totale: 12 €» -> (nome, valore); None se non è una voce con il suo valore."""
    p = pezzo.strip()
    p = p[:-1] if p.endswith(".") and not re.search(r"\bq\. ?b\.$", p, re.I) else p
    p = re.sub(r"^(?:[-*•·]\s+|\d+[.)]\s+)", "", p)
    m = re.fullmatch(r"([^:=]{1,40}?)\s*(?::\s|=)\s*(\S.*)", p)
    if m:
        n, v = m.groups()
    else:
        m = PRIMA_QUANTO.fullmatch(p)
        if m:
            v, n = m.groups()
        else:
            m = next((x for x in QUANTITA.finditer(p) if x.start() and p[x.start() - 1] == " "), None)
            if not m:
                return None
            n, v = p[:m.start()].strip(" -–,"), p[m.start():]
    if not n or not re.search(r"[^\W\d_]", n) or len(n) > 40 or len(v) > 40 or len(v.split()) > 5:
        return None
    return n[:1].upper() + n[1:], v.strip()


def pezzi(t):
    """Le voci di una frase o di un elenco: una per riga, oppure separate da «;» o da virgole (non quelle dei decimali)."""
    r = righe_piene(t)
    if len(r) == 1:
        r = [x.strip() for x in re.split(r";\s*" if ";" in t else r",\s+(?=\S)|,(?=[^\d\s])", r[0]) if x.strip()]
        if len(r) > 1:
            r[-1] = re.sub(r"^e\s+", "", r[-1])
            due = re.split(r"\s+e\s+", r[-1])            # «…, uova 2 e latte mezzo litro»
            if len(due) == 2 and all(coppia(x) for x in due):
                r[-1:] = due
    return r


def voci(t):
    """Testo -> (titolo, [(nome, valore)]) se ogni voce ha il suo valore; altrimenti ("", [])."""
    r = pezzi(t)
    tit = ""
    m = re.match(r"([^:]{1,60}):\s*(.*)", r[0], re.S) if len(r) > 1 else None
    if m and not any(re.search(r":\s", x) for x in r[1:]):     # «Ingredienti: farina 200 g, uova 2»
        resto = m.group(2).strip()
        if not resto or coppia(resto):
            tit, r = m.group(1).strip(), ([resto] if resto else []) + r[1:]
    c = [coppia(x) for x in r]
    return (tit, c) if len(c) > 1 and all(c) else ("", [])


def _html(x):
    return x.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def html_tabella(righe, titolo=""):
    """Una tabella vera per Writer, Calc, la posta e i siti; dove si può solo scrivere arriva il testo."""
    cella = '<td style="border:1px solid #999999;padding:4px 10px">%s</td>'
    return ('<meta charset="utf-8">' + ("<p>%s</p>" % _html(titolo) if titolo else "")
            + '<table border="1" width="100%" cellspacing="0" cellpadding="4" style="border-collapse:collapse">'
            + "".join("<tr>" + "".join(cella % _html(c) for c in r) + "</tr>" for r in righe) + "</table>")


def html_elenco(righe, titolo=""):
    return '<meta charset="utf-8">' + ("<p>%s</p>" % _html(titolo) if titolo else "") + '<ul>' + "".join("<li>%s</li>" % _html(x) for x in righe) + "</ul>"


def forme(testo, formattato=False, file=(), misura=None):
    """-> [{nome, testo, icona}] al massimo 8, senza doppioni né forme uguali all'originale."""
    out = []
    visti = set() if formattato else {testo}

    def agg(nome, t, icona, **altro):                   # con «html» la forma è diversa anche se il testo è lo stesso
        if t and (t not in visti or altro.get("html")) and len(out) < 8:
            visti.add(t)
            out.append(dict({"nome": nome, "testo": t, "icona": icona}, **altro))
    if file:
        agg(trad("Percorso"), "\n".join(file), "folder")
        agg(trad("Solo il nome"), "\n".join(os.path.basename(f.rstrip("/")) for f in file), "tag")
        agg(trad("Percorso tra virgolette"), " ".join("'%s'" % f.replace("'", "'\\''") for f in file), "utilities-terminal")
        return out
    t = testo.strip()
    if not t:
        return out
    if formattato:
        agg(trad("Senza formattazione"), testo, "edit-paste-symbolic")
    if re.fullmatch(r"https?://\S+", t):
        agg(trad("Link pulito"), link_pulito(t), "edit-clear-history")
        agg(trad("Solo il sito"), re.sub(r"^www\.", "", urlsplit(t).netloc), "internet-services")
        agg(trad("Link Markdown"), "[%s](%s)" % (re.sub(r"^www\.", "", urlsplit(t).netloc), link_pulito(t)), "insert-link")
        return out
    if misura:
        agg(trad("Convertito"), misura, "accessories-calculator")
    if t[0] in "{[":
        try:
            d = json.loads(t)
            agg(trad("JSON ordinato"), json.dumps(d, indent=2, ensure_ascii=False), "code-context")
            agg(trad("JSON su una riga"), json.dumps(d, ensure_ascii=False, separators=(",", ":")), "format-justify-left")
            return out
        except ValueError:
            pass
    r = righe_piene(testo)
    tit, v = voci(testo)
    if v:                                                # «farina 200 g, uova 2»: ogni voce col suo valore
        agg(trad("Elenco"), "\n".join(([tit] if tit else []) + ["• %s %s" % x for x in v]), "format-list-unordered", html=html_elenco(("%s %s" % x for x in v), tit))
        agg(trad("Tabella"), "\n".join(([tit] if tit else []) + ["%s\t%s" % x for x in v]), "table", html=html_tabella(v, tit),
            anteprima=" ⏎ ".join("%s | %s" % x for x in v))
    md = tabella(testo)
    if md:
        celle = [[c.strip() for c in x.split("\t")] for x in testo.strip("\n").splitlines() if x.strip()]
        if not formattato:                               # da Calc e dai siti arriva già come tabella
            agg(trad("Tabella"), testo.strip("\n"), "table", html=html_tabella(celle), anteprima=" ⏎ ".join(" | ".join(x) for x in celle))
        agg(trad("Tabella Markdown"), md, "table")
    agg(trad("Tutto su una riga") if len(r) > 1 else trad("Senza spazi in più"), una_riga(testo), "format-justify-left")
    if len(r) > 1 and not v:
        x = [re.sub(r"^([-*•·]|\d+[.)])\s+", "", y) for y in r]
        agg(trad("Elenco"), "\n".join("• " + y for y in x), "format-list-unordered", html=html_elenco(x))
    if re.search(r"[^\W\d_]", t):
        agg(trad("MAIUSCOLE"), testo.upper(), "format-text-uppercase")
        agg(trad("minuscole"), testo.lower(), "format-text-lowercase")
        agg(trad("Prima lettera maiuscola"), frase(testo), "format-text-capitalize")
        if len(t) <= 120 and len(r) == 1:
            agg(trad("Come Un Titolo"), titolo(testo), "draw-text")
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
        return {"tipo": "segreto", "titolo": trad("È una password"), "forme": []}
    file = island.clipboard_files()
    if file:
        return {"tipo": "file", "titolo": os.path.basename(file[0]) if len(file) == 1 else trad("%d file") % len(file), "forme": forme("", file=file)}
    testuali = any(t.startswith("text/plain") or t in ("UTF8_STRING", "STRING", "TEXT") for t in tipi)
    if not testuali and any(t.startswith("image/") for t in tipi):
        return {"tipo": "immagine", "titolo": trad("Un'immagine"), "forme": [{"nome": trad("Il testo che c'è dentro"), "testo": "", "icona": "edit-select-text", "ocr": True}]}
    testo = _wl("--type", "text") if testuali else ""
    if not testo.strip():
        return {"tipo": "vuoto", "titolo": trad("Gli appunti sono vuoti"), "forme": []}
    m = island.misura(testo.strip(), rete=False) if len(testo) < 60 else None
    return {"tipo": "testo", "titolo": " ".join(testo.split())[:80],
            "forme": forme(testo, "text/html" in tipi or "text/rtf" in tipi, misura=(m or {}).get("result", "")), "traduci": len(testo) > 3 and bool(re.search(r"[^\W\d_]{2}", testo))}


def testo_immagine():
    from tools import island
    with tempfile.NamedTemporaryFile(suffix=".png") as fh:
        fh.write(_wl("--type", "image/png", binario=True))
        fh.flush()
        return island.leggi_testo(fh.name)


def incolla_ricco(forma):
    """Tabelle ed elenchi veri: negli appunti vanno insieme la versione per i documenti (HTML) e quella solo testo.
    wl-copy offre un tipo solo, quindi li tiene Qt: va chiamata mentre la finestra ha la tastiera, e con Qt che gira."""
    from PySide6.QtCore import QMimeData, QTimer
    from PySide6.QtGui import QGuiApplication
    from tools import snippets
    QGuiApplication.setQuitOnLastWindowClosed(False)     # la finestra si nasconde, ma gli appunti li teniamo noi: si esce da soli
    rimetti = snippets._appunti_di_prima()
    m = QMimeData()
    m.setText(forma["testo"])
    m.setHtml(forma["html"])
    QGuiApplication.clipboard().setMimeData(m)

    def premi():
        if snippets.ctrl_v():
            QTimer.singleShot(900, lambda: (rimetti(), QGuiApplication.quit()))
        else:
            core.osd(trad("È negli appunti: incollalo con Ctrl+V"), "edit-paste")
            QTimer.singleShot(60000, QGuiApplication.quit)     # finché siamo qui gli appunti hanno anche la tabella vera
            QGuiApplication.clipboard().dataChanged.connect(lambda: QGuiApplication.clipboard().ownsClipboard() or QGuiApplication.quit())
    QTimer.singleShot(250, premi)                        # il tempo che la finestra di prima torni attiva


def incolla_forma(d, i):
    """Incolla la forma scelta nella finestra attiva; dopo l'ultima c'è «Traduci», che apre Mocha AI."""
    if i >= len(d["forme"]):
        subprocess.Popen(["python3", os.path.join(core.HERE, "mt.py"), "chiedi", "--appunti", "traduci"], start_new_session=True)
        return
    from tools import snippets
    t = testo_immagine() if d["forme"][i].get("ocr") else d["forme"][i]["testo"]
    if t:
        snippets.paste(t)
    else:
        core.osd(trad("Qui non trovo testo"), "dialog-warning")


def main(cmd, args):
    from PySide6.QtCore import QObject, Slot
    d = leggi()
    scelta = []

    class Api(QObject):
        @Slot(result="QVariantMap")
        def dati(self):
            v = [{"nome": f["nome"], "icona": f["icona"], "anteprima": (f.get("anteprima") or " ⏎ ".join(f["testo"].split("\n")))[:140]} for f in d["forme"]]
            if d.get("traduci"):
                v.append({"nome": trad("Traduci"), "testo": "", "icona": "translate", "anteprima": trad("Apre Mocha AI"), "ai": True})
            return {"titolo": d["titolo"], "tipo": d["tipo"], "forme": v}

        @Slot(int, result=bool)
        def scegli(self, i):
            """True = la finestra può chiudersi del tutto; False = si nasconde, e finisce incolla_ricco()."""
            if i < len(d["forme"]) and d["forme"][i].get("html"):
                incolla_ricco(d["forme"][i])
                return False
            scelta.append(i)
            return True

    rc = core.run("Incolla", Api(), layer=True)
    if scelta:                                   # la finestra di prima è di nuovo attiva
        incolla_forma(d, scelta[0])
    return rc
