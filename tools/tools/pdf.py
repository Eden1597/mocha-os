"""Strumenti PDF dal tasto destro di Dolphin (Mocha OS → PDF): unisci, dividi, ruota, comprimi, estrai pagine,
rendi ricercabile (OCR italiano/inglese) e firma con l'immagine della tua firma.
Non tocca mai l'originale: crea sempre un file nuovo accanto.
    mt.py pdf unisci|dividi|ruota|comprimi|estrai|ocr|firma <file...>
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

import core
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import OCR, trad  # noqa: E402

SIGN = os.path.join(core.CONF, "firma.png")


# ------------------------------------------------------------------ logica (testata)
def free_name(path):
    """Nome libero: «doc.pdf» -> «doc (2).pdf» se esiste gia'."""
    if not os.path.exists(path):
        return path
    base, ext = os.path.splitext(path)
    n = 2
    while os.path.exists("%s (%d)%s" % (base, n, ext)):
        n += 1
    return "%s (%d)%s" % (base, n, ext)


def out_name(src, suffix):
    base, _ = os.path.splitext(src)
    return free_name(base + " - " + suffix + ".pdf")


def valid_range(text, pages):
    """«1-3, 5, 8-» -> «1-3,5,8-z» per qpdf; None se non valido o fuori dal documento."""
    parts = []
    for p in re.split(r"[,\s;]+", text.strip()):
        if not p:
            continue
        m = re.fullmatch(r"(\d+)(?:-(\d*))?", p)
        if not m:
            return None
        a = int(m.group(1))
        b = m.group(2)
        if a < 1 or a > pages:
            return None
        if b is None:
            parts.append(str(a))
        elif b == "":
            parts.append("%d-z" % a)
        else:
            if int(b) < a or int(b) > pages:
                return None
            parts.append("%d-%s" % (a, b))
    return ",".join(parts) or None


def human(n):
    return ("%.1f MB" % (n / 1e6)).replace(".", ",") if n >= 1e6 else "%d KB" % max(1, n // 1000)


# ------------------------------------------------------------------ comandi
def pages_of(path):
    r = subprocess.run(["pdfinfo", path], capture_output=True, text=True)
    m = re.search(r"^Pages:\s+(\d+)", r.stdout, re.M)
    return int(m.group(1)) if m else 0


def page_size(path, page):
    r = subprocess.run(["pdfinfo", "-f", str(page), "-l", str(page), path], capture_output=True, text=True)
    m = re.search(r"Page\s+%d size:\s+([\d.]+) x ([\d.]+)" % page, r.stdout) or re.search(r"Page size:\s+([\d.]+) x ([\d.]+)", r.stdout)
    return (float(m.group(1)), float(m.group(2))) if m else (595.0, 842.0)


def need(tool):
    if shutil.which(tool):
        return True
    from tools import installa
    installa.chiedi(trad("Strumenti PDF"), {"gs": "ghostscript"}.get(tool, tool))
    return False


def done(title, path, extra=""):
    core.notify(title, os.path.basename(path) + (" · " + extra if extra else ""), icon="application-pdf")


def ask(title, text, default="", azione=trad("Continua")):
    r = subprocess.run([sys.executable, os.path.join(core.HERE, "mt.py"), "domanda", "--titolo", title, "--testo", text,
                        "--icona", "application-pdf", "--azione", azione, "--scrivi", default], capture_output=True, text=True)
    if r.returncode > 1:                      # 1 = annullato
        core.notify(trad("Non riesco ad aprire la domanda"), trad("Prova «Ripristina Mocha OS» dal menu delle app."), icon="dialog-warning")
    return r.stdout.strip() if r.returncode == 0 else None


def motivo(testo):
    """Dal messaggio del programma (in inglese) a una frase che dice cosa fare."""
    t = testo.lower()
    for parole, frase in ((("password", "encrypted"), trad("Il documento è protetto da una password.")),
                          (("permission denied", "permesso negato", "read-only"), trad("In quella cartella non si può scrivere: copia il documento altrove e riprova.")),
                          (("no space left", "spazio esaurito"), trad("Sul disco non c'è più spazio.")),
                          (("pdf header", "not a pdf", "may not be a pdf", "damaged", "xref"), trad("Il documento sembra rovinato, o non è un PDF."))):
        if any(p in t for p in parole):
            return frase
    return trad("Non sono riuscito a creare il nuovo PDF. Riprova, o prova con un altro documento.")


def run(cmd, cwd=None):
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd)
    if r.returncode != 0 and not (cmd[0] == "qpdf" and r.returncode == 3):   # 3: riuscito, con un avviso sul documento di partenza
        testo = (r.stderr or r.stdout).strip()
        print(testo, file=sys.stderr)
        for c in cmd:                              # un file che si chiama «password.pdf» non è per forza protetto
            testo = testo.replace(c, "") if os.path.isabs(c) else testo
        core.notify(trad("Non ci sono riuscito"), motivo(testo), icon="dialog-error")
        return False
    return True


def merge(files):
    files = sorted(files, key=lambda f: os.path.basename(f).lower())
    out = out_name(files[0], trad("uniti"))
    if run(["pdfunite"] + files + [out]):
        done(trad("PDF uniti (%d)") % len(files), out)


def split(f):
    d = free_name(os.path.splitext(f)[0] + " - " + trad("pagine"))
    try:
        os.makedirs(d)
    except OSError:
        core.notify(trad("Non posso scrivere qui"), trad("Copia il PDF in una tua cartella e riprova."), icon="dialog-warning")
        return
    n = pages_of(f)
    # percorso relativo: un % nel nome del documento verrebbe letto come numero di pagina. Gli zeri tengono le pagine in ordine
    if run(["pdfseparate", os.path.abspath(f), trad("pagina") + (" %d.pdf" if n < 10 else " %%0%dd.pdf" % len(str(n)))], cwd=d):
        done(trad("PDF diviso in %d pagine") % n if n != 1 else trad("PDF di una pagina sola"), d)
    elif not os.listdir(d):
        os.rmdir(d)


def rotate(files):
    if not need("qpdf"):
        return
    for f in files:
        out = out_name(f, trad("ruotato"))
        if run(["qpdf", f, "--rotate=+90", "--", out]):
            done(trad("PDF ruotato"), out)


def compress(files):
    if not need("gs"):
        return
    for f in files:
        out = out_name(f, trad("compresso"))
        if run(["gs", "-q", "-dNOPAUSE", "-dBATCH", "-dSAFER", "-sDEVICE=pdfwrite", "-dPDFSETTINGS=/ebook",
                "-dCompatibilityLevel=1.6", "-sOutputFile=" + out.replace("%", "%%"), f]):
            a, b = os.path.getsize(f), os.path.getsize(out)
            if b >= a:
                os.remove(out)
                core.notify(trad("Era già leggero"), os.path.basename(f) + " · " + human(a), icon="application-pdf")
            else:
                done(trad("PDF compresso"), out, "%s → %s (−%d%%)" % (human(a), human(b), round(100 - b * 100 / a)))


def extract(f):
    if not need("qpdf"):
        return
    n = pages_of(f)
    text = ask(trad("Estrai pagine"), trad("Quali pagine? (il documento ne ha %d)\nEsempi: 2  ·  1-3  ·  1-3, 5, 8-") % n, "1-%d" % min(n, 2), trad("Estrai"))
    if text is None:
        return
    rng = valid_range(text, n)
    if not rng:
        core.notify(trad("Pagine non valide"), trad("«%s»: il documento ha %d pagine") % (text, n), icon="dialog-warning")
        return
    out = out_name(f, trad("pagine") + " " + text.replace(" ", ""))
    if run(["qpdf", f, "--pages", f, rng, "--", out]):
        done(trad("Pagine estratte"), out)


def ocr(files):
    if not need("ocrmypdf"):
        return
    # «osd» serve solo a raddrizzare le pagine girate: se manca si fa il resto
    r = subprocess.run(["tesseract", "--list-langs"], capture_output=True, text=True)
    lingue = (r.stdout + r.stderr).split()
    for f in files:
        out = out_name(f, trad("ricercabile"))
        core.osd(trad("Rendo ricercabile: ") + os.path.basename(f), "application-pdf")
        if run(["ocrmypdf", "-l", "+".join(x for x in dict.fromkeys((OCR, "eng")) if x in lingue) or "eng", "--skip-text"]
               + (["--rotate-pages"] if "osd" in lingue else []) + ["--deskew", "-q", f, out]):
            done(trad("Ora puoi cercare e copiare il testo"), out)


def sign(f):
    if not need("qpdf"):
        return
    if not os.path.exists(SIGN):
        r = subprocess.run(["kdialog", "--title", trad("Scegli la foto della tua firma, su carta bianca"), "--getopenfilename", core.HOME,
                            "image/png image/jpeg"], capture_output=True, text=True)
        img = r.stdout.strip()
        if r.returncode != 0 or not img:
            return
        os.makedirs(core.CONF, exist_ok=True)
        # sfondo bianco -> trasparente, ritaglio ai bordi: la firma si appoggia sul documento
        r = subprocess.run(["magick", img + "[0]", "-auto-orient", "-fuzz", "12%", "-transparent", "white", "-trim", "+repage", SIGN], capture_output=True)
        if r.returncode != 0 or not os.path.exists(SIGN):
            core.notify(trad("Firma non salvata"), trad("Non riesco a leggere quell'immagine. Prova con un'altra foto."), icon="dialog-warning")
            return
        core.notify(trad("Firma salvata"), trad("La userò da ora in poi. Per cambiarla elimina firma.png in ~/.config/mochaglass."), icon="document-sign")
    n = pages_of(f)
    page = ask(trad("Firma"), trad("Su quale pagina metto la firma? (in basso a destra)"), str(n), trad("Firma"))
    if page is None:
        return
    if not page.strip().isdigit() or not 1 <= int(page) <= n:
        core.notify(trad("Pagina non valida"), trad("Il documento va da 1 a %d.") % n if n > 1 else trad("Il documento ha una pagina sola."), icon="dialog-warning")
        return
    page = int(page)
    w, h = page_size(f, page)
    with tempfile.TemporaryDirectory() as tmp:
        ov = os.path.join(tmp, "firma.pdf")
        scale = 2                                   # 144 dpi
        W, H = int(w * scale), int(h * scale)
        sw = int(W * 0.28)
        subprocess.run(["magick", "-size", "%dx%d" % (W, H), "xc:none", "(", SIGN, "-resize", "%dx%d" % (sw, int(H * 0.12)), ")",
                        "-gravity", "southeast", "-geometry", "+%d+%d" % (int(W * 0.08), int(H * 0.07)), "-composite",
                        "-density", str(72 * scale), "-units", "PixelsPerInch", "-compress", "zip", ov], capture_output=True)
        out = out_name(f, trad("firmato"))
        if run(["qpdf", f, "--overlay", ov, "--to=%d" % page, "--from=1", "--", out]):
            done(trad("PDF firmato (pagina %d)") % page, out)


def main(cmd, args):
    if len(args) < 2:
        print(__doc__)
        return 2
    op, files = args[0], [f for f in args[1:] if f.lower().endswith(".pdf") and os.path.exists(f)]
    if not files:
        return 1
    if op == "unisci":
        if len(files) < 2:
            core.notify(trad("Unisci PDF"), trad("Seleziona almeno due PDF"), icon="dialog-information")
            return 1
        merge(files)
    elif op == "dividi":
        for f in files:
            split(f)
    elif op == "ruota":
        rotate(files)
    elif op == "comprimi":
        compress(files)
    elif op == "estrai":
        extract(files[0])
    elif op == "ocr":
        ocr(files)
    elif op == "firma":
        sign(files[0])
    return 0
