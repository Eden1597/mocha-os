"""Mocha Island: l'isola di vetro in alto al centro che cambia forma con quello che succede.

Musica, timer, conto alla rovescia dello spegnimento, microfono/webcam/schermo condiviso, download in corso
e appena finiti, suggerimenti dagli appunti (indirizzo -> mappa, numero -> chiama, pacco -> traccia...).
Dallo stesso processo parte il "bordo di luce" quando arriva una notifica.
Gira sempre (servizio utente mochaglass-island); quando non c'e' niente da mostrare non si vede.
"""
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time

import core
from tools import misure
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import LINGUA, OCR, misura as con_unita, trad  # noqa: E402

RUNTIME = os.environ.get("XDG_RUNTIME_DIR", "/tmp")
PIDFILE = os.path.join(RUNTIME, "mochaglass-island.pid")
SHELF = os.path.join(core.STATE, "scaffale.json")
PARTIAL = re.compile(r"\.(part|crdownload|download|!qb|opdownload)$", re.I)


# ------------------------------------------------------------------ appunti che capiscono (testato)
def _digits(s):
    return re.sub(r"\D", "", s)


def misura(text, chiesto=False, rete=True):
    """Misura, valuta o orario di un altro Paese -> scheda con il risultato, oppure None."""
    c = misure.converti(text, chiesto=chiesto, rete=rete)
    return c and {"kind": "misura", "icon": c["icona"], "label": c["a"], "sub": c["da"] + "  ·  " + c["nota"], "detail": c["a"],
                  "result": c["a"], "actions": [{"id": "copyresult", "label": trad("Copia")}]}


def classify_clip(text):
    """-> {kind, label, detail, actions:[{id, label}]} oppure None."""
    t = (text or "").strip()
    # testo lungo (un articolo, una mail): Mocha AI puo' riassumerlo, tradurlo o correggerlo
    if len(t) >= 280 and len(t.split()) >= 40:
        return {"kind": "text", "icon": "edit-copy", "label": trad("Testo copiato · %d parole") % len(t.split()),
                "detail": trad("Mocha AI può aiutarti"), "actions": [{"id": "ai-riassumi", "label": trad("Riassumi")},
                                                               {"id": "ai-traduci", "label": trad("Traduci")},
                                                               {"id": "ai-correggi", "label": trad("Correggi")}]}
    if not t or len(t) > 160 or "\n" in t.strip():
        return None
    one = " ".join(t.split())
    if re.fullmatch(r"[\w.+-]+@[\w-]+(\.[\w-]+)+", one):
        return {"kind": "email", "icon": "mail-message-new", "label": trad("Indirizzo email"), "detail": one,
                "actions": [{"id": "mailto", "label": trad("Scrivi")}]}
    if re.fullmatch(r"#?[0-9a-fA-F]{6}", one) and (one.startswith("#") or re.search(r"[a-fA-F]", one)):
        h = "#" + one.lstrip("#").lower()
        r, g, b = (int(h[i:i + 2], 16) for i in (1, 3, 5))
        return {"kind": "color", "icon": "color-picker", "label": trad("Colore ") + h, "detail": "rgb(%d, %d, %d)" % (r, g, b),
                "color": h, "actions": [{"id": "copyrgb", "label": trad("Copia RGB")}]}
    compact = one.replace(" ", "").upper()
    if re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{11,30}", compact) and compact[:2] in ("IT", "SM", "DE", "FR", "ES", "AT", "BE", "NL", "CH", "PT", "IE", "LU"):
        return {"kind": "iban", "icon": "wallet-open", "label": "IBAN", "detail": compact,
                "actions": [{"id": "copyclean", "label": trad("Copia senza spazi")}]}
    if re.fullmatch(r"1Z[0-9A-Z]{16}|[A-Z]{2}\d{9}[A-Z]{2}|TBA\d{12}|JJD\d{15,20}|[A-Z]{2,4}\d{10,20}", compact) \
            and re.search(r"\d", compact) and re.search(r"[A-Z]", compact):
        return {"kind": "parcel", "icon": "package-x-generic", "label": trad("Codice di spedizione"), "detail": compact,
                "actions": [{"id": "track", "label": trad("Traccia il pacco")}]}
    c = misura(one, rete=False)
    if c:
        return c
    d = _digits(one)
    if re.fullmatch(r"(\+|00)?[\d\s./-]{8,18}", one) and 9 <= len(d) <= 13 and \
            (one.startswith(("+", "00")) or d.startswith(("3", "0"))):
        return {"kind": "phone", "icon": "call-start", "label": trad("Numero di telefono"), "detail": one,
                "actions": [{"id": "call", "label": trad("Chiama col telefono")}, {"id": "copyclean", "label": trad("Copia senza spazi")}]}
    if re.search(r"\b(via|viale|v\.le|piazza|p\.za|corso|c\.so|largo|vicolo|strada|piazzale|lungomare|contrada)\s+\S+", one, re.I) \
            and re.search(r"\d", one) or re.search(r"\b\d{5}\s+[A-Z][a-zà-ù]+", one):
        return {"kind": "address", "icon": "mark-location", "label": trad("Indirizzo"), "detail": one,
                "actions": [{"id": "map", "label": trad("Apri sulla mappa")}]}
    if re.fullmatch(r"[\d\s.,+\-*/x×÷()%^]+", one) and re.search(r"\d\s*[-+*/x×÷^%]\s*\d", one):
        expr = one.replace("x", "*").replace("×", "*").replace("÷", "/").replace("^", "**")
        try:
            res = misure.scrivi(misure.calcola(misure.cifre(expr)), 10, gruppi=False)
        except ValueError:                             # non è un conto, o verrebbe un numero enorme
            return None
        return {"kind": "math", "icon": "accessories-calculator", "label": one + " = " + res, "detail": res,
                "result": res, "actions": [{"id": "copyresult", "label": trad("Copia ") + res}]}
    return None


# ---- conversione dei file (copiati, o lasciati sull'isola)
CONV_GROUPS = {
    "immagine": ({"jpg", "jpeg", "png", "webp", "heic", "heif", "avif", "bmp", "tif", "tiff", "gif", "jxl", "svg"},
                 ["jpg", "png", "webp", "pdf", "leggero"]),
    "audio": ({"mp3", "wav", "flac", "ogg", "oga", "m4a", "aac", "opus", "wma"}, ["mp3", "wav", "flac", "ogg"]),
    "video": ({"mp4", "mkv", "mov", "webm", "avi", "m4v", "wmv"}, ["mp4", "leggero", "gif", "mp3"]),
    "pdf": ({"pdf"}, ["png", "txt", "leggero"]),
    "documento": ({"doc", "docx", "odt", "rtf", "txt", "ppt", "pptx", "odp", "xls", "xlsx", "ods", "csv"}, ["pdf", "docx", "odt"]),
}
ETICHETTE = {"leggero": trad("Più leggero"), "unico": trad("PDF unico"), "txt": trad("Testo")}


class Annullata(Exception):
    pass


def _ext(path):
    return os.path.splitext(path)[1].lower().lstrip(".")


def peso(n):
    return con_unita(misure.scrivi(n / 1e9, 2) + " GB" if n >= 1e9 else misure.scrivi(n / 1e6, 1) + " MB" if n >= 1e6 else "%d KB" % max(1, round(n / 1000)))


def conv_group(paths):
    """Gruppo comune a tutti i file (immagine/audio/video/pdf/documento) oppure None."""
    groups = set()
    for p in paths:
        g = next((n for n, (exts, _t) in CONV_GROUPS.items() if _ext(p) in exts), None)
        if not g or not os.path.isfile(p):
            return None
        groups.add(g)
    return groups.pop() if len(groups) == 1 else None


def percorsi(indirizzi):
    """I percorsi di ciò che arriva dal QML: QUrl (file trascinati), indirizzi file:// o percorsi già pronti."""
    from urllib.parse import unquote
    return [u.toLocalFile() if hasattr(u, "toLocalFile") else unquote(u[7:]) if u.startswith("file://") else u for u in indirizzi]


def classify_files(paths):
    """File copiati (da Dolphin, dal desktop...) -> scheda con i formati in cui convertirli."""
    g = conv_group(paths)
    if not g or g == "documento" and not shutil.which("libreoffice"):
        return None
    exts = {_ext(p) for p in paths}
    targets = [t for t in CONV_GROUPS[g][1] if not (exts == {t} or (t == "jpg" and exts <= {"jpg", "jpeg"}))]
    if g == "documento" and exts <= {"xls", "xlsx", "ods", "csv"}:
        targets = ["pdf", "xlsx", "ods"]
        targets = [t for t in targets if {t} != exts]
    if g == "documento" and exts <= {"ppt", "pptx", "odp"}:
        targets = [t for t in ["pdf", "pptx", "odp"] if {t} != exts]
    if g == "pdf" and not shutil.which("gs"):
        targets.remove("leggero")
    if g == "immagine" and len(paths) > 1:
        targets = ["unico" if t == "pdf" else t for t in targets]        # più foto: un solo documento
    if g == "immagine" and exts == {"svg"}:
        targets.remove("leggero")
    name = os.path.basename(paths[0]) if len(paths) == 1 else trad("%d file") % len(paths)
    # l'isola ha posto per quattro pulsanti; «Più leggero» è fra i più chiesti e resta sempre
    if len(targets) > 4:
        targets = targets[:3] + targets[-1:]
    return {"kind": "files", "icon": file_icon(paths[0]), "label": name,
            "sub": trad("Converti") + "  ·  " + peso(sum(os.path.getsize(p) for p in paths)),
            "detail": "\n".join(paths), "actions": [{"id": "conv:" + t, "label": ETICHETTE.get(t, t.upper())} for t in targets]}


def _out_path(src, ext, dopo=""):
    base = os.path.splitext(src)[0] + dopo
    out, n = base + "." + ext, 2
    while os.path.exists(out):
        out, n = "%s (%d).%s" % (base, n, ext), n + 1
    return out


def _esegui(cmd, passo=None, durata=0, lavoro=None):
    """Lancia un programma; con ffmpeg racconta a che punto è (passo da 0 a 1). lavoro: dove mettere il processo, per annullarlo."""
    import tempfile
    if lavoro is not None and lavoro.get("stop"):
        raise Annullata()
    if cmd[0] == "ffmpeg":
        cmd = ["ffmpeg", "-hide_banner", "-nostdin", "-loglevel", "error", "-progress", "pipe:1", "-y"] + cmd[1:]
    with tempfile.TemporaryFile() as err:
        p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=err)
        if lavoro is not None:
            lavoro["proc"] = p
        with p.stdout:
            for line in p.stdout:
                m = re.match(rb"out_time_us=(\d+)", line)
                if m and passo and durata:
                    passo(min(0.99, int(m.group(1)) / 1e6 / durata))
        p.wait()
        if lavoro is not None and lavoro.get("stop"):
            raise Annullata()
        if p.returncode:
            err.seek(0)
            raise RuntimeError(err.read().decode(errors="ignore")[-300:].strip() or trad("%s: errore %d") % (cmd[0], p.returncode))


def _sonda(src):
    """Durata (secondi), codec video e audio, altezza: servono per l'avanzamento e per non ricodificare a vuoto."""
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,codec_name,height,pix_fmt", "-of", "json", src],
                       capture_output=True, text=True, timeout=30)
    try:
        d = json.loads(r.stdout)
    except ValueError:
        d = {}
    out = {"durata": 0.0, "video": "", "audio": "", "alto": 0, "pix": ""}
    try:
        out["durata"] = float(d.get("format", {}).get("duration", 0))
    except ValueError:
        pass
    for f in d.get("streams", []):
        k = f.get("codec_type")
        if k in ("video", "audio") and not out[k]:
            out[k] = f.get("codec_name", "")
            if k == "video":
                out["alto"], out["pix"] = int(f.get("height") or 0), f.get("pix_fmt", "")
    return out


def _video_mp4(src, out, leggero, passo, lavoro):
    """MP4 che si apre ovunque (H.264). Fedora non ha libx264: si prova con la scheda video, poi con OpenH264."""
    i = _sonda(src)
    aud = ["-c:a", "aac", "-b:a", "128k" if leggero else "192k"]
    fine = ["-movflags", "+faststart", out]
    if not leggero and i["video"] == "h264" and i["pix"] in ("yuv420p", "yuvj420p"):      # cambia solo il contenitore: un attimo, nessuna perdita
        try:
            return _esegui(["ffmpeg", "-i", src, "-map", "0:v:0", "-map", "0:a:0?", "-c:v", "copy", *(["-c:a", "copy"] if i["audio"] in ("aac", "mp3") else aud), *fine],
                           passo, i["durata"], lavoro)
        except RuntimeError:
            pass
    alto = min(i["alto"] or 1080, 720 if leggero else 2160) // 2 * 2
    scala = "scale=-2:%d" % alto
    kbit = int((1100 if leggero else 5000) * max(0.15, (alto / (720 if leggero else 1080)) ** 1.5))
    prove = []
    for dri in sorted(f for f in (os.listdir("/dev/dri") if os.path.isdir("/dev/dri") else []) if f.startswith("renderD")):
        prove.append((["-vaapi_device", "/dev/dri/" + dri], ["-vf", scala + ",format=nv12,hwupload", "-c:v", "h264_vaapi", "-qp", "28" if leggero else "23"]))
    prove.append(([], ["-vf", scala + ",format=yuv420p", "-c:v", "libx264", "-preset", "fast", "-crf", "27" if leggero else "22"]))
    prove.append(([], ["-vf", scala + ",format=yuv420p", "-c:v", "libopenh264", "-b:v", "%dk" % kbit]))
    ultimo = None
    for prima, cod in prove:
        try:
            return _esegui(["ffmpeg", *prima, "-i", src, "-map", "0:v:0", "-map", "0:a:0?", *cod, *aud, *fine], passo, i["durata"], lavoro)
        except RuntimeError as e:
            ultimo = e
    raise ultimo


def _testo_chiaro(src, d):
    """TXT e CSV non dicono in che codifica sono, e LibreOffice può storpiare gli accenti: una copia in UTF-8 dichiarato (BOM)
    toglie il dubbio. -> (file da convertire, opzioni in più)"""
    if _ext(src) not in ("txt", "csv"):
        return src, []
    with open(src, "rb") as fh:
        dati = fh.read()
    for cod in ("utf-8-sig", "utf-16", "cp1252", "latin-1"):
        if cod == "utf-16" and dati[:2] not in (b"\xff\xfe", b"\xfe\xff"):
            continue
        try:
            testo = dati.decode(cod)
            break
        except UnicodeDecodeError:
            continue
    copia = os.path.join(d, os.path.basename(src))
    with open(copia, "w", encoding="utf-8-sig", newline="") as fh:
        fh.write(testo)
    if _ext(src) == "txt":
        return copia, []
    sep = max(";,\t", key=testo.split("\n")[0].count)
    return copia, ["--infilter=CSV:%d,34,76,1" % ord(sep)]


def convert_file(src, ext, passo=None, lavoro=None):
    """Converte un file accanto all'originale. -> percorso del nuovo file (eccezione se non riesce).
    ext: un formato, oppure «leggero» (stessa cosa, meno peso; RuntimeError("già leggero") se non ci guadagna)."""
    g = conv_group([src])
    leggero = ext == "leggero"
    if leggero:
        ext = {"video": "mp4", "pdf": "pdf"}.get(g) or {"jpeg": "jpg"}.get(_ext(src), _ext(src))
        if g == "immagine" and ext not in ("jpg", "webp"):
            opaca = subprocess.run(["magick", "identify", "-format", "%[opaque]", src + "[0]"], capture_output=True, text=True, timeout=60).stdout
            ext = "jpg" if opaca.strip().lower() == "true" else "webp"
    out = _out_path(src, ext, " " + trad("leggero") if leggero else "")
    primo = "[0]" if _ext(src) in ("gif", "tif", "tiff", "heic", "heif") and ext not in ("gif", "pdf") else ""
    try:
        if g == "immagine" and _ext(src) == "svg":
            fondo = ["--background-color", "white"] if ext == "jpg" else []
            if ext == "pdf":
                _esegui(["rsvg-convert", "-f", "pdf", "-o", out, src], lavoro=lavoro)
            else:
                import tempfile
                with tempfile.TemporaryDirectory(prefix="mocha-conv-") as d:       # disegni piccoli: almeno 1024 punti
                    _esegui(["rsvg-convert", *fondo, "--keep-aspect-ratio", "-w", "1024", "-o", d + "/a.png", src], lavoro=lavoro)
                    _esegui(["magick", d + "/a.png", out], lavoro=lavoro)
        elif g == "immagine":
            _esegui(["magick", src + primo, "-auto-orient", *(["-background", "white", "-flatten"] if ext == "jpg" else []),
                     *(["-resize", "2560x2560>", "-strip", "-quality", "80"] if leggero else ["-quality", "92"] if ext in ("jpg", "webp") else []), out], lavoro=lavoro)
        elif g == "audio" or (g == "video" and ext == "mp3"):
            q = {"mp3": ["-vn", "-c:a", "libmp3lame", "-q:a", "2"], "ogg": ["-vn", "-c:a", "libvorbis", "-q:a", "6"],
                 "flac": ["-vn", "-c:a", "flac"], "wav": ["-vn", "-c:a", "pcm_s16le"]}[ext]
            _esegui(["ffmpeg", "-i", src, *q, out], passo, _sonda(src)["durata"], lavoro)
        elif g == "video" and ext == "gif":
            _esegui(["ffmpeg", "-t", "20", "-i", src, "-vf",
                     "fps=12,scale='min(720,iw)':-2:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse", out],
                    passo, min(20, _sonda(src)["durata"]), lavoro)
        elif g == "video" and ext == "mp4":
            _video_mp4(src, out, leggero, passo, lavoro)
        elif g == "pdf" and leggero:
            _esegui(["gs", "-q", "-dNOPAUSE", "-dBATCH", "-dSAFER", "-sDEVICE=pdfwrite", "-dPDFSETTINGS=/ebook", "-dCompatibilityLevel=1.6",
                     "-sOutputFile=" + out.replace("%", "%%"), src], lavoro=lavoro)
        elif g == "pdf" and ext == "txt":
            _esegui(["pdftotext", "-layout", src, out], lavoro=lavoro)
            with open(out, encoding="utf-8", errors="ignore") as fh:
                vuoto = not fh.read().strip()
            if vuoto:
                raise RuntimeError(trad("questo PDF è fatto di immagini, non contiene testo"))
        elif g == "pdf" and ext == "png":
            n = re.search(r"^Pages:\s*(\d+)", subprocess.run(["pdfinfo", src], capture_output=True, text=True, timeout=30,
                                                              env=dict(os.environ, LC_ALL="C")).stdout, re.M)
            if n and int(n.group(1)) > 1:             # più pagine: una cartella con un'immagine per pagina
                base = os.path.splitext(src)[0] + " (%s)" % trad("pagine")
                out, k = base, 2
                while os.path.exists(out):
                    out, k = "%s %d" % (base, k), k + 1
                os.mkdir(out)
                _esegui(["pdftoppm", "-r", "150", "-png", src, os.path.join(out, "pagina")], lavoro=lavoro)
            else:
                _esegui(["pdftoppm", "-r", "150", "-png", "-singlefile", src, out[:-4]], lavoro=lavoro)
        elif g == "documento":
            import tempfile
            with tempfile.TemporaryDirectory(prefix="mocha-conv-") as d:
                da, extra = _testo_chiaro(src, d)
                # profilo a parte: con LibreOffice già aperto la conversione altrimenti non parte
                _esegui(["libreoffice", "-env:UserInstallation=file://" + d + "/profilo", "--headless", *extra, "--convert-to", ext, "--outdir", d + "/fatto", da], lavoro=lavoro)
                made = os.listdir(d + "/fatto") if os.path.isdir(d + "/fatto") else []
                if not made:
                    raise RuntimeError(trad("LibreOffice non è riuscito ad aprirlo"))
                shutil.move(os.path.join(d, "fatto", made[0]), out)
        else:
            raise RuntimeError("formato")
        if not os.path.exists(out):
            raise RuntimeError(trad("nessun risultato"))
        if leggero and os.path.getsize(out) >= os.path.getsize(src) * 0.95:
            raise RuntimeError(trad("già leggero"))
    except BaseException:
        if os.path.isfile(out):
            os.remove(out)
        raise
    return out


def pdf_unico(paths, lavoro=None):
    """Più immagini in un solo PDF, una per pagina, nell'ordine dei nomi."""
    paths = sorted(paths, key=lambda p: [int(x) if x.isdigit() else x.lower() for x in re.split(r"(\d+)", os.path.basename(p))])
    out = _out_path(os.path.join(os.path.dirname(paths[0]), trad("Immagini")), "pdf")
    try:
        _esegui(["magick", *[p + ("[0]" if _ext(p) in ("gif", "heic", "heif", "tif", "tiff") else "") for p in paths],
                 "-auto-orient", "-background", "white", "-alpha", "remove", "-resize", "2560x2560>", "-quality", "88", out], lavoro=lavoro)
    except BaseException:
        if os.path.isfile(out):
            os.remove(out)
        raise
    return out


def leggi_testo(immagine):
    """Testo di un'immagine, con le lingue installate. Le zone piccole si ingrandiscono: tesseract le legge meglio."""
    lingue = subprocess.run(["tesseract", "--list-langs"], capture_output=True, text=True, timeout=10).stdout.split("\n")[1:]
    usa = [x for x in dict.fromkeys((OCR, "eng")) if x in lingue] or ["eng"]
    r = subprocess.run(
        ["bash", "-c", 'magick "$1" -colorspace Gray -resize 200% png:- | tesseract - - -l "$2" 2>/dev/null', "_", immagine, "+".join(usa)],
        capture_output=True, text=True, timeout=60)
    return re.sub(r"\n{3,}", "\n\n", r.stdout.replace("\x0c", "")).strip()


def clipboard_files():
    """Percorsi dei file copiati negli appunti (text/uri-list), se ci sono."""
    try:
        types = subprocess.run(["wl-paste", "--list-types"], capture_output=True, text=True, timeout=2).stdout.split()
        if "text/uri-list" not in types:
            return []
        raw = subprocess.run(["wl-paste", "--no-newline", "--type", "text/uri-list"], capture_output=True, text=True,
                             timeout=2).stdout
    except Exception:
        return []
    from urllib.parse import unquote, urlparse
    out = []
    for line in raw.splitlines():
        line = line.strip()
        if line.startswith("file://"):
            out.append(unquote(urlparse(line).path))
    return out


def file_icon(path):
    if os.path.isdir(path):
        return "folder"
    try:
        from gi.repository import Gio
        ct, _ = Gio.content_type_guess(path, None)
        names = Gio.content_type_get_icon(ct).get_names()
        return names[0] if names else "text-x-generic"
    except Exception:
        return "text-x-generic"


def screencasts(pwcli_text):
    """App che stanno catturando lo schermo (registrazione o condivisione), dal testo di `pw-cli ls Node`."""
    apps, cur = [], {}
    blocks = re.split(r"\n\s*id \d+, type PipeWire:Interface:Node", "\n" + pwcli_text)
    for b in blocks:
        cur = dict(re.findall(r'(\S+) = "([^"]*)"', b))
        if cur.get("media.class") == "Stream/Input/Video":
            name = cur.get("application.name") or cur.get("node.name") or trad("Un'app")
            if name.lower() not in ("kwin", "kwin_wayland", "plasmashell") and name not in apps:
                apps.append(name)
    return apps


NOTIFYRC = os.path.join(core.HOME, ".config", "plasmanotifyrc")
OWN_APPS = ("Mocha OS", "Mocha Glass", "mochaglass-island", "Mocha Island")     # niente bordo di luce per i nostri avvisi
KDE_ALERTS = "/usr/share/knotifications6"       # un file .notifyrc per ogni servizio di KDE che manda avvisi (batteria, rete, disco...)
# app che avvisano già al primo accesso (aggiornamenti, telefono): i popup di Plasma si spengono prima che
# arrivi il primo avviso, altrimenti quello comparirebbe due volte. Un gruppo che non serve non cambia nulla.
EARLY_APPS = (("Applications", "org.kde.discover.notifier"), ("Services", "discoverabstractnotifier"),
              ("Applications", "org.kde.discover"), ("Applications", "org.kde.kdeconnect.daemon"),
              ("Services", "kdeconnect"))


LOW_LEVEL = ("freespacenotifier", "oom_notifier", "org.kde.kded.smart")     # spazio, memoria, disco che si guasta: sempre «attenzione»


def event_icon(service, event, folder=KDE_ALERTS):
    """Icona scritta da KDE per un suo avviso (Plasma inoltra solo quella del servizio): serve a scegliere il segno animato."""
    if not re.fullmatch(r"[\w.-]+", service or "") or not event:
        return ""
    try:
        lines = open(os.path.join(folder, service + ".notifyrc"), encoding="utf-8").read().splitlines()
    except OSError:
        return ""
    cur, icons = "", {}
    for line in lines:
        if line.startswith("["):
            cur = line.strip()
        elif line.startswith("IconName="):
            icons[cur] = line[9:].strip()
    return icons.get("[Event/%s]" % event, "")


def service_groups(folder=KDE_ALERTS):
    """Avvisi senza un'app propria (i nostri, gli script) e quelli dei servizi di KDE -> gruppi di plasmanotifyrc."""
    try:
        names = sorted(f[:-9] for f in os.listdir(folder) if f.endswith(".notifyrc"))
    except OSError:
        names = []
    return [("Applications", "@other")] + [("Services", n) for n in names]


def critical_in_dnd(text):
    """Gli avvisi urgenti passano anche con Non disturbare? (stessa scelta di KDE, di serie si')"""
    cur = ""
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("["):
            cur = line
        elif cur == "[Notifications]" and line.split("=")[0].strip() == "CriticalInDndMode":
            return line.split("=", 1)[-1].strip().lower() == "true"
    return True


def schermi_spenti(radice=os.environ.get("MOCHA_DRM", "/sys/class/drm")):      # MOCHA_DRM: solo per le prove
    """True se tutti gli schermi collegati sono spenti (risparmio energetico). Nel dubbio: accesi."""
    stati = []
    for f in glob.glob(os.path.join(radice, "card*-*", "status")):
        try:
            with open(f) as fh:
                if fh.read().strip() != "connected":
                    continue
            with open(os.path.join(os.path.dirname(f), "dpms")) as fh:
                stati.append(fh.read().strip())
        except OSError:
            return False
    return bool(stati) and all(x == "Off" for x in stati)


def popup_groups(text):
    """Gruppi per app di plasmanotifyrc -> {(sezione, nome): ha_già_ShowPopups}."""
    out, cur = {}, None
    for line in text.splitlines():
        line = line.strip()
        m = re.fullmatch(r"\[(Applications|Services)\]\[([^\]]+)\]", line)
        if m:
            cur = (m.group(1), m.group(2))
            out.setdefault(cur, False)
        elif line.startswith("["):
            cur = None
        elif cur and line.split("=")[0].strip() == "ShowPopups":
            out[cur] = True
    return out


def clean_body(text):
    """Testo della notifica senza markup (Plasma accetta un sottoinsieme di HTML)."""
    import html
    t = re.sub(r"<br\s*/?>", " ", text or "", flags=re.I)
    t = re.sub(r"<[^>]+>", "", t)
    return " ".join(html.unescape(t).split())


REPLY = "mocha-rispondi"

# preferenze predefinite dell'isola (isola.json: "mostra", "riposo", "aspetto"; le scrive Mocha Studio)
ISLAND_SHOW = {"musica": True, "musicaPausa": True, "timer": True, "download": True, "privacy": True,
               "volume": True, "appunti": True, "spegnimento": True}
ISLAND_IDLE = {"stile": "oragiorno", "secondi": False, "meteo": False, "impegno": False, "modalita": False}
ISLAND_LOOK = {"opacita": 0.97, "bordo": "accento", "apriPassando": True}
# schede dell'isola aperta (Mocha Studio › Isola › Schede), nell'ordine in cui compaiono
ISLAND_PAGES = {"calendario": True, "meteo": True, "media": True, "scorciatoie": True, "comandi": True}
ISLAND_PAGE_ORDER = ["calendario", "meteo", "media", "scorciatoie", "comandi"]
KEYS = {"copia": "29:1 46:1 46:0 29:0", "incolla": "29:1 47:1 47:0 29:0", "taglia": "29:1 45:1 45:0 29:0",
        "tutto": "29:1 30:1 30:0 29:0", "annulla": "29:1 44:1 44:0 29:0"}


def is_logo(path):
    """Un marchio (angoli trasparenti, non tondo) si mostra intero; le foto e gli avatar riempiono il cerchio."""
    if path.lower().endswith((".svg", ".svgz")):
        return True
    from PySide6.QtGui import QImage
    im = QImage(path)
    if im.isNull() or not im.hasAlphaChannel():
        return False

    def full(x, y):
        return im.pixelColor(int(x * (im.width() - 1)), int(y * (im.height() - 1))).alphaF() > 0.5
    if all(full(x, y) for x in (0.01, 0.99) for y in (0.01, 0.99)):
        return False
    tondo = all(full(x, y) for x, y in ((0.5, 0.04), (0.5, 0.96), (0.04, 0.5), (0.96, 0.5))) and not full(0.11, 0.11)
    return not tondo


def parse_notify(args, img_dir):
    """Argomenti di org.kde.NotificationWatcher.Notify -> dizionario per l'isola."""
    nid, app, _rep, icon, summary, body, actions, hints, timeout = args
    hints = hints or {}
    pairs = [{"key": str(actions[i]), "label": str(actions[i + 1])} for i in range(0, len(actions) - 1, 2)]
    has_default = any(a["key"] == "default" for a in pairs)
    acts = [a for a in pairs if a["key"] not in ("default", "inline-reply") and a["label"].strip()]
    # risposta veloce (Telegram, KDE Connect, ...): Plasma non permette ad altri programmi di consegnare
    # il testo, quindi "Rispondi" apre la chat nell'app (azione predefinita, o l'app stessa)
    if any(a["key"] == "inline-reply" for a in pairs) and not any(a["label"].strip().lower().startswith("rispond") for a in acts):
        acts.insert(0, {"key": REPLY, "label": trad("Rispondi")})
    ours = str(app or "") in OWN_APPS
    acts = acts[:3 if ours else 2]
    inline = any(a["key"] == "inline-reply" for a in pairs)
    image = ""
    data = hints.get("image-data") or hints.get("image_data") or hints.get("icon_data")
    if data:
        try:
            from PySide6.QtGui import QImage
            w, h, stride, alpha, _bits, _ch, raw = data
            fmt = QImage.Format_RGBA8888 if alpha else QImage.Format_RGB888
            img = QImage(bytes(raw), w, h, stride, fmt).copy()
            os.makedirs(img_dir, exist_ok=True)
            image = os.path.join(img_dir, "n%d.png" % nid)
            img.save(image)
        except Exception as e:
            print("isola: immagine della notifica non letta:", e, file=sys.stderr)
            image = ""
    path = str(hints.get("image-path") or hints.get("image_path") or "")
    for cand in (path, icon or ""):
        if not image and cand:
            cand = cand[7:] if cand.startswith("file://") else cand
            if cand.startswith("/") and os.path.exists(cand):
                image = cand
    entry = str(hints.get("desktop-entry", "") or "")
    # il nome dell'icona può stare anche in image-path (notify-send -i fa così): è quello scelto per questo avviso
    theme_icon = next((c for c in (path, icon or "") if c and not c.startswith(("/", "file://"))), "")
    urg = hints.get("urgency", 1)
    urg = urg[0] if isinstance(urg, (bytes, bytearray)) else urg
    if image and is_logo(image):
        theme_icon, image = image, ""
    title, text = (summary or "").strip(), clean_body(body)
    if not title:
        title, text = app or trad("Notifica"), text
    return {"id": int(nid), "app": str(app or ""), "title": title, "body": text, "image": image,
            "inlineReply": inline, "canType": any(a["key"] == REPLY for a in acts),
            "icon": theme_icon, "entry": entry, "actions": acts, "hasDefault": has_default,
            "urgent": urg == 2, "timeout": int(timeout), "nostra": ours,
            "resta": ours and str(hints.get("x-mocha-resta", "")) == "si",         # un promemoria: finché non lo tocchi
            "iconaEvento": event_icon(str(hints.get("x-kde-appname", "") or ""), str(hints.get("x-kde-eventId", "") or "")),
            "segno": str(hints.get("x-mocha-segno", "") or "")
                     or ("attenzione" if hints.get("x-kde-appname") in LOW_LEVEL else "")}         # icona animata: vedi qml/segni.js


def desktop_icon(entry):
    """Icona dell'app dal suo file .desktop ("" se non c'e')."""
    try:
        from gi.repository import Gio
        info = Gio.DesktopAppInfo.new(entry if entry.endswith(".desktop") else entry + ".desktop")
        ic = info.get_icon() if info else None
        return ic.to_string() if ic else ""
    except Exception:
        return ""


def cached_art(url, folder):
    """Copertine via http (Spotify, browser): scaricate una volta in una cartella temporanea."""
    import hashlib
    import urllib.request
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, hashlib.sha1(url.encode()).hexdigest()[:16] + ".img")
    if not os.path.exists(path):
        with urllib.request.urlopen(url, timeout=4) as r:
            data = r.read(4_000_000)
        with open(path + ".tmp", "wb") as fh:
            fh.write(data)
        os.replace(path + ".tmp", path)
    return path


def ago_size(n):
    return con_unita("%.1f GB" % (n / 1e9) if n >= 1e9 else "%d MB" % max(1, n // 1_000_000))


def app_color(entry, icon, app):
    """Colore dell'app che notifica: dall'icona (media dei pixel saturi), altrimenti l'accento."""
    from PySide6.QtGui import QColor, QIcon
    from gi.repository import Gio
    name = icon
    if entry:
        try:
            from gi.repository import GioUnix
            info = GioUnix.DesktopAppInfo.new(entry + ".desktop")
        except (ImportError, AttributeError):
            info = Gio.DesktopAppInfo.new(entry + ".desktop")
        except TypeError:                      # l'app non ha un file .desktop con quel nome: resta l'icona dell'avviso
            info = None
        if info and info.get_icon():
            name = info.get_icon().to_string()
    ic = QIcon(name) if name.startswith("/") else QIcon.fromTheme(name or app.lower())
    img = ic.pixmap(24, 24).toImage()
    tot, r, g, b = 0.0, 0.0, 0.0, 0.0
    for x in range(img.width()):
        for y in range(img.height()):
            c = QColor.fromRgba(img.pixel(x, y))      # QColor(int) sarebbe un colore predefinito di Qt
            a = c.alphaF()
            s = c.hsvSaturationF() * a * c.valueF()
            tot, r, g, b = tot + s, r + c.redF() * s, g + c.greenF() * s, b + c.blueF() * s
    if tot < 1.5:
        return core.accent()
    c = QColor.fromRgbF(r / tot, g / tot, b / tot)
    h, s, v, _ = c.getHsvF()
    return QColor.fromHsvF(max(h, 0), min(1, max(s, 0.55)), max(v, 0.9)).name()



# ------------------------------------------------------------------ servizio
def give_back_popups():
    """Riaccende i riquadri di Plasma spenti dall'isola (config di isola.json): se l'isola muore, gli avvisi si vedono lo stesso."""
    path = os.path.join(core.CONF, "isola.json")
    conf = core.load_json(path, {})
    for section, name in conf.get("popupSpenti", []):
        plasma_popup(section, name, False)
    if conf.pop("popupSpenti", None) is not None:
        core.save_json(path, conf)


def plasma_popup(section, name, hidden):
    cmd = ["kwriteconfig6", "--notify", "--file", "plasmanotifyrc", "--group", section, "--group", name, "--key", "ShowPopups"]
    subprocess.run(cmd + (["false"] if hidden else ["--delete"]), capture_output=True, timeout=5)


def scelgo_zona():
    """Cattura sta facendo scegliere la zona? Conta solo se chi l'ha scritto è ancora vivo."""
    try:
        with open(os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "mocha-scelgo-zona")) as fh:
            return os.path.exists("/proc/%d" % int(fh.read()))
    except (OSError, ValueError):
        return False


def main(cmd, args):
    if args[:1] == ["popup"]:                # dal servizio, dopo ogni chiusura dell'isola
        return give_back_popups()
    os.environ["QT_WAYLAND_SHELL_INTEGRATION"] = "layer-shell"     # prima di creare l'applicazione
    from PySide6.QtCore import QFileSystemWatcher, QObject, QTimer, Signal, Slot
    from PySide6.QtGui import QIcon, QRegion
    from PySide6.QtWidgets import QApplication
    qapp = QApplication.instance() or QApplication(sys.argv[:1])   # i timer qui sotto ne hanno bisogno
    qapp.setQuitOnLastWindowClosed(False)    # un monitor spento chiude le sue finestre: l'isola deve restare viva
    core.restore_env()                       # le app aperte dall'isola non devono nascere come pannelli
    from gi.repository import Gio, GLib
    sys.path.insert(0, os.path.join(core.HOME, ".local/share/mochaglass-hover-extra"))
    from tools import privacy, shutdown

    with open(PIDFILE, "w") as fh:
        fh.write(str(os.getpid()))
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    dl_dir = subprocess.run(["xdg-user-dir", "DOWNLOAD"], capture_output=True, text=True).stdout.strip()

    class Api(QObject):
        changed = Signal("QVariant")
        clip = Signal("QVariant")
        glow = Signal(str, bool)
        volume = Signal(int, bool, str)
        posto = Signal(str)
        notif = Signal("QVariant")                   # una notifica da mostrare nell'isola
        notifGone = Signal(int)                      # chiusa dall'app o da Plasma
        said = Signal(str, bool)                     # esito di un comando rapido (testo, riuscito)
        _converted = Signal("QVariant")              # conversione finita (dal thread di lavoro)
        _said_bg = Signal(str, bool)
        _notified = Signal(str, str, str, bool)      # dal thread del monitor D-Bus al thread principale
        _watched = Signal("QVariant")                # dal thread di GDBus al thread principale

        def __init__(self):
            super().__init__()
            self.n = 0
            self.st = {}
            self.last_dump = ""
            self.slow = {"mic": [], "cam": [], "muted": False, "screen": [], "timers": []}
            self.audio_nuovo, self.mic_nuovo, self.audio_vivo = True, True, False
            self.partials = {}
            self.done = None
            self.players, self.players_at = [], 0
            self.t = QTimer(self)
            self.t.timeout.connect(self.poll)
            self.t.start(1000)
            d = os.path.join(RUNTIME, "mochaglass-isola")          # l'isola si ritira subito, senza aspettare il giro dopo
            os.makedirs(d, exist_ok=True)
            self.guardia = QFileSystemWatcher([d], self)
            self.guardia.directoryChanged.connect(lambda *_: self.posto.emit(self.leggi_sopra()))
            bus.signal_subscribe("org.kde.klipper", "org.kde.klipper.klipper", "clipboardHistoryUpdated",
                                 "/klipper", None, 0, self.on_clip)
            self.last_clip = ""
            self._notified.connect(self.fire_glow)
            self._watched.connect(self.on_watched)
            self._converted.connect(self.clip.emit)        # segnali tra thread: arrivano sul thread principale
            self._said_bg.connect(self.said.emit)
            self.tmax = {}
            self.seen = {}
            self.attesa = []          # avvisi arrivati a schermo spento
            self.sveglia = QTimer(self)
            self.sveglia.timeout.connect(self.risveglio)
            self.portal_meta = {}     # notifiche del portale: id -> (azione predefinita, parametro GVariant)
            self.conf = self.read_conf()
            if not os.environ.get("MT_NOMON"):
                from tools import perche                     # un'app che si chiude appena aperta: dico perché
                self.in_fondo(lambda: perche.segui(lambda s: self._converted.emit(perche.scheda(s))))
                bus.signal_subscribe(None, "org.mochaos.Custodia", "Copia", "/org/mochaos/Custodia", None, 0, self.on_custodia)
                bus.signal_subscribe(None, "org.mochaos.Ponte", "Arrivo", "/org/mochaos/Ponte", None, 0, self.on_ponte)
                self.watch_notifications()
            import threading
            if "demo" not in sys.argv:
                threading.Thread(target=self.watch_volume, daemon=True).start()
                bus.signal_subscribe("org.kde.plasmashell", "org.kde.osdService", "osdProgress", "/org/kde/osdService", None, 0, self.on_tasto_volume)

        # --- volume: l'isola prende il posto dell'indicatore di Plasma
        def read_volume(self):
            from tools import audio
            name = subprocess.run(["pactl", "get-default-sink"], capture_output=True, text=True).stdout.strip()
            for s in audio.pactl_json("sinks"):
                if s.get("name") == name:
                    vol = next(iter(s.get("volume", {}).values()), {})
                    return (int(vol.get("value_percent", "0%").rstrip("%")), bool(s.get("mute")), audio.nice(s)[0])
            return None

        def watch_volume(self):
            last = self.volume_ora = self.read_volume()
            import ctypes, signal
            libc = ctypes.CDLL("libc.so.6", use_errno=True)
            while True:                                  # se l'audio del sistema si riavvia si torna ad ascoltare
                last = self.volume_ora = self.segui_audio(last, libc, signal)
                self.audio_vivo = False
                time.sleep(3)

        def segui_audio(self, last, libc, signal):
            p = subprocess.Popen(["pactl", "subscribe"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                                 env=dict(os.environ, LC_ALL="C"),
                                 preexec_fn=lambda: libc.prctl(1, signal.SIGTERM))   # muore con l'isola
            self.audio_nuovo, self.mic_nuovo, self.audio_vivo = True, True, True
            for line in p.stdout:
                if "on source" in line or "on server" in line:      # anche «source-output»: un'app apre il microfono
                    self.mic_nuovo = True
                if "on sink #" in line or "on server" in line:
                    self.audio_nuovo = True
                    cur = self.read_volume()
                    if cur and last and cur != last:
                        print("volume:", cur[0], file=sys.stderr, flush=True)
                        self.volume.emit(*cur)
                    last = self.volume_ora = cur or last
            p.wait()
            return last

        def guarda_audio(self):
            """Microfono e volume: si chiedono solo se è arrivato un evento, e comunque una volta al minuto."""
            giro = self.n % 60 == 1 or not self.audio_vivo
            if self.mic_nuovo or giro:
                self.mic_nuovo = False
                self.slow.update(privacy.microfono())
            if self.audio_nuovo or giro:
                self.audio_nuovo = False
                v = subprocess.run(["wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@"], capture_output=True, text=True, timeout=1).stdout
                self._out_muted, self._vol = "MUTED" in v, round(float(re.search(r"[\d.]+", v).group(0)) * 100)

        def on_tasto_volume(self, _conn, _mitt, _via, _ifc, _nome, par):
            """Tasto del volume premuto quando non può più salire o scendere: niente cambia, ma si risponde lo stesso."""
            icona, valore, *_ = par.unpack()
            ora = getattr(self, "volume_ora", None)
            if icona.startswith("audio-volume") and ora and ora[0] == valore:
                self.volume.emit(*ora)

        # --- appunti
        def on_clip(self, *a):
            try:
                text = bus.call_sync("org.kde.klipper", "/klipper", "org.kde.klipper.klipper", "getClipboardContents",
                                     None, None, 0, 1000, None).unpack()[0]
            except GLib.Error:
                return
            if text == self.last_clip:
                return
            self.last_clip = text
            c = classify_clip(text)
            if c:
                c["text"] = text
                self.clip.emit(c)
            elif len(text) < 40 and re.search(r"\d", text):
                self.in_fondo(lambda: [self._converted.emit(c) for c in (misura(text),) if c])

        def on_ponte(self, _conn, _mitt, _via, _ifc, _nome, par):
            """È arrivato qualcosa dal telefono (finestra «Telefono»)."""
            from tools import ponte
            try:
                ev = json.loads(par.unpack()[0])
                if ev.get("testo"):
                    self.last_clip = ev["testo"]          # è già negli appunti: una scheda sola, non due
                s = ponte.scheda(ev)
                if s:
                    self._converted.emit(s)
            except (ValueError, KeyError, TypeError) as e:
                print("isola: ponte:", type(e).__name__, file=sys.stderr, flush=True)

        def on_custodia(self, _conn, _mitt, _via, _ifc, _nome, par):
            """La copia dei file: avanzamento, poi l'esito."""
            from tools import custodia
            try:
                ev = json.loads(par.unpack()[0])
                if ev["fase"] == "corre":
                    self.slow["custodia"] = {"p": float(ev["p"]), "t": time.time()}
                    return
                self.slow.pop("custodia", None)
                s = custodia.scheda(ev)
                if s:
                    self._converted.emit(s)
            except (ValueError, KeyError, TypeError) as e:
                print("isola: custodia:", type(e).__name__, file=sys.stderr, flush=True)

        def in_fondo(self, fn):
            """Un lavoro lento fuori dal thread dell'interfaccia; se va storto si dice nel registro."""
            import threading

            def run():
                try:
                    fn()
                except Exception as e:
                    print("isola:", type(e).__name__, e, file=sys.stderr, flush=True)
            threading.Thread(target=run, daemon=True).start()

        # --- notifiche: Plasma le inoltra all'isola (stessa interfaccia di KDE Connect)
        def read_conf(self):
            return core.load_json(os.path.join(core.CONF, "isola.json"), {})

        def write_conf(self, conf):
            core.save_json(os.path.join(core.CONF, "isola.json"), conf)
            self.conf = conf

        def watch_notifications(self):
            bus.add_filter(self._filter)
            # se plasmashell riparte, ci si registra di nuovo
            bus.signal_subscribe("org.freedesktop.DBus", "org.freedesktop.DBus", "NameOwnerChanged", "/org/freedesktop/DBus",
                                 "org.freedesktop.Notifications", 0,
                                 lambda *a: QTimer.singleShot(1500, self.register_watcher))
            self.register_watcher()
            self.watch_portal()

        def watch_portal(self):
            try:
                addr = Gio.dbus_address_get_for_bus_sync(Gio.BusType.SESSION, None)
                self.portal_mon = Gio.DBusConnection.new_for_address_sync(
                    addr, Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION,
                    None, None)
                self.portal_mon.call_sync(
                    "org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus.Monitoring",
                    "BecomeMonitor", GLib.Variant("(asu)", ([
                        "type='method_call',interface='org.freedesktop.portal.Notification',member='AddNotification'",
                        "type='method_call',interface='org.freedesktop.portal.Notification',member='RemoveNotification'"
                    ], 0)), None, 0, 3000, None)
                self.portal_mon.add_filter(self._on_portal)
            except GLib.Error as e:
                print("isola: portale notifiche non monitorato:", e.message, file=sys.stderr, flush=True)

        def _portal_entry(self, sender):
            try:
                pid = bus.call_sync("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus",
                                    "GetConnectionUnixProcessID", GLib.Variant("(s)", (sender,)),
                                    None, 0, 1000, None).unpack()[0]
                info = f"/proc/{pid}/root/.flatpak-info"
                if os.path.exists(info):
                    m = re.search(r"^name=(.+)$", open(info, encoding="utf-8", errors="ignore").read(), re.M)
                    if m:
                        return m.group(1).strip()
                cg = open(f"/proc/{pid}/cgroup", encoding="utf-8", errors="ignore").read()
                m = re.search(r"app-flatpak-([A-Za-z0-9._\\-]+?)(?:-\d+|@|\.scope|\.service)", cg)
                if m:
                    return m.group(1).replace("\\x2d", "-")
                cmd = open(f"/proc/{pid}/cmdline", "rb").read().decode("utf-8", "ignore")
                m = re.search(r"/\.flatpak/([^/\x00]+)/", cmd)
                if m:
                    finfo = os.path.join(RUNTIME, ".flatpak", m.group(1), "info")
                    if os.path.exists(finfo):
                        m2 = re.search(r"^name=(.+)$", open(finfo, encoding="utf-8", errors="ignore").read(), re.M)
                        if m2:
                            return m2.group(1).strip()
            except Exception as e:
                print("isola: _portal_entry err:", e, file=sys.stderr, flush=True)
            return ""

        def _kwin_raise(self, app_id):
            import json, tempfile, time
            target = app_id.lower()
            js = (
                f"const target = {json.dumps(target)};\n"
                "const shortName = target.split('.').pop();\n"
                "const wins = workspace.windowList();\n"
                "for (let i = 0; i < wins.length; i++) {\n"
                "  const w = wins[i];\n"
                "  if (w.normalWindow === false) continue;\n"
                "  const df = (w.desktopFileName || '').toLowerCase();\n"
                "  const rc = (w.resourceClass || '').toLowerCase();\n"
                "  const rn = (w.resourceName || '').toLowerCase();\n"
                "  if (df === target || df === target + '.desktop' || rc === target || rc === shortName || rn === shortName || df.indexOf(target) !== -1) {\n"
                "    w.minimized = false;\n"
                "    workspace.activeWindow = w;\n"
                "    break;\n"
                "  }\n"
                "}\n"
            )
            js_path = None
            plugin = f"mocha_raise_{int(time.time() * 1000)}"
            try:
                with tempfile.NamedTemporaryFile("w", suffix=".js", prefix="mocha_raise_", delete=False, encoding="utf-8") as f:
                    f.write(js)
                    js_path = f.name
                sid = bus.call_sync("org.kde.KWin", "/Scripting", "org.kde.kwin.Scripting", "loadScript",
                                    GLib.Variant("(ss)", (js_path, plugin)), None, 0, 1500, None).unpack()[0]
                if sid >= 0:
                    bus.call_sync("org.kde.KWin", f"/Scripting/Script{sid}", "org.kde.kwin.Script", "run",
                                  None, None, 0, 1500, None)
                    bus.call_sync("org.kde.KWin", "/Scripting", "org.kde.kwin.Scripting", "unloadScript",
                                  GLib.Variant("(s)", (plugin,)), None, 0, 1500, None)
            except Exception as e:
                print("isola: _kwin_raise err:", e, file=sys.stderr, flush=True)
            finally:
                if js_path and os.path.exists(js_path):
                    try:
                        os.unlink(js_path)
                    except OSError:
                        pass

        def _activate_app(self, entry):
            app_id = entry[:-8] if entry.endswith(".desktop") else entry
            obj_path = "/" + app_id.replace(".", "/").replace("-", "_")
            activated = False
            try:
                bus.call_sync(app_id, obj_path, "org.freedesktop.Application", "Activate",
                              GLib.Variant("(a{sv})", ({},)), None, 0, 1500, None)
                activated = True
            except Exception:
                pass
            if not activated:
                try:
                    info = Gio.DesktopAppInfo.new(app_id + ".desktop")
                    if info:
                        info.launch([], None)
                        activated = True
                except Exception:
                    pass
            if not activated and "." in app_id:
                subprocess.Popen(["flatpak", "run", app_id], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            self._kwin_raise(app_id)
            QTimer.singleShot(250, lambda: self._kwin_raise(app_id))

        def _on_portal(self, conn, msg, incoming):
            try:
                member, body = msg.get_member(), msg.get_body()
                if body is None:
                    return None
                if member == "AddNotification":
                    pid, props = body.unpack()
                    title = str(props.get("title", "") or trad("Notifica")).strip()
                    text = clean_body(str(props.get("body", "") or ""))
                    prio = str(props.get("priority", "normal"))
                    nid = (abs(hash(str(pid))) % 900_000) + 100_000
                    pv = body.get_child_value(1)
                    act = pv.lookup_value("default-action", None)
                    self.portal_meta[nid] = (act.get_string() if act else "", pv.lookup_value("default-action-target", None))
                    if len(self.portal_meta) > 50:
                        self.portal_meta.pop(next(iter(self.portal_meta)))
                    n = {"id": nid, "app": title, "title": title, "body": text, "image": "",
                         "icon": "", "entry": "", "actions": [], "hasDefault": False,
                         "urgent": prio == "urgent", "timeout": -1, "portal": True}
                    self._watched.emit({"op": "add", "n": n, "portal_sender": msg.get_sender()})
                elif member == "RemoveNotification":
                    pid = body.unpack()[0]
                    nid = (abs(hash(str(pid))) % 900_000) + 100_000
                    self._watched.emit({"op": "close", "id": nid})
            except Exception as e:
                print("isola: notifica portale non letta:", e, file=sys.stderr, flush=True)
            return None

        def register_watcher(self):
            try:
                bus.call_sync("org.freedesktop.Notifications", "/org/freedesktop/Notifications",
                              "org.kde.NotificationManager", "RegisterWatcher", None, None, 0, 3000, None)
                self.watching = True
            except GLib.Error as e:
                print("isola: notifiche non inoltrate (%s): le mostra Plasma, riprovo" % e.message, file=sys.stderr, flush=True)
                self.watching = False
                if not getattr(self, "mon", None):
                    self.monitor()
                self.restore_popups()                      # nessun avviso perso: intanto tornano i riquadri di Plasma
                QTimer.singleShot(20000, self.register_watcher)
                return
            if self.conf.get("notifiche", True):
                QTimer.singleShot(2000, self.sync_popups)

        def _filter(self, conn, msg, incoming):
            # thread di GDBus: si risponde subito e si passa il lavoro al thread principale
            if not (incoming and msg.get_message_type() == Gio.DBusMessageType.METHOD_CALL
                    and msg.get_path() == "/NotificationWatcher"):
                return msg
            try:
                member, body = msg.get_member(), msg.get_body()
                if member == "Notify" and body is not None and body.unpack()[7].get("x-kde-eventId") == "exitkde":
                    # Plasma non esce finché questo avviso non si chiude, o per 5 secondi: si chiude subito, senza mostrarlo.
                    # Un attimo dopo, così chi l'ha mandato conosce già il numero (serve Action=Popup in plasma_workspace.notifyrc)
                    chiudi = GLib.Variant("(u)", (int(body.unpack()[0]),))
                    import threading
                    threading.Timer(0.15, lambda: conn.call("org.freedesktop.Notifications", "/org/freedesktop/Notifications",
                                    "org.freedesktop.Notifications", "CloseNotification", chiudi, None, 0, 1000, None)).start()
                elif member == "Notify" and body is not None:
                    self._watched.emit({"op": "add", "n": parse_notify(body.unpack(), os.path.join(RUNTIME, "mochaglass-island"))})
                elif member == "CloseNotification" and body is not None:
                    self._watched.emit({"op": "close", "id": int(body.unpack()[0])})
            except Exception as e:
                print("isola: notifica non letta:", e, file=sys.stderr, flush=True)
            conn.send_message(msg.new_method_reply(), Gio.DBusSendMessageFlags.NONE)
            return None

        # A schermo spento KWin non libera più le immagini delle finestre: mostrarne una (il bordo di luce) fermava
        # tutta l'isola fino al risveglio, e se intanto ripartiva Plasma gli avvisi si perdevano. Quindi si aspetta.
        def aspetta_schermo(self, ev):
            """True se l'avviso è stato messo da parte. Al risveglio passano gli urgenti e gli ultimi 5."""
            if not schermi_spenti():
                return False
            self.attesa.append(ev)
            normali = [e for e in self.attesa if not e["n"]["urgent"]]
            for e in normali[:-5]:
                self.attesa.remove(e)
            if not self.sveglia.isActive():
                self.sveglia.start(2000)
            return True

        def risveglio(self):
            if schermi_spenti():
                return
            self.sveglia.stop()
            pronti, self.attesa = self.attesa, []
            for ev in pronti:
                self.on_watched(ev)

        @Slot("QVariant")
        def on_watched(self, ev):
            if ev["op"] == "close":
                self.attesa = [e for e in self.attesa if e["n"]["id"] != ev["id"]]
                self.notifGone.emit(ev["id"])
                return
            n = ev["n"]
            if ev.get("portal_sender"):
                entry = self._portal_entry(ev["portal_sender"])
                if entry:
                    n["entry"] = entry
                    n["hasDefault"] = True
                    n["actions"] = [{"key": REPLY, "label": trad("Rispondi")}]
                    n["canType"] = True
                    try:
                        info = Gio.DesktopAppInfo.new(entry + ".desktop")
                        if info and info.get_name():
                            n["app"] = info.get_name()
                    except Exception:
                        pass
            if self.aspetta_schermo(ev):
                return
            if self.dnd() and not (n["urgent"] and self.urgent_passes()):
                print("notifica in silenzio (non disturbare):", n["app"], file=sys.stderr, flush=True)
                return
            if not n["icon"] and n["entry"]:
                n["icon"] = desktop_icon(n["entry"])
            try:
                n["color"] = app_color(n["entry"], n["icon"] or n["image"], n["app"])
            except Exception as e:                          # un colore non letto non deve far perdere l'avviso
                print("isola: colore dell'app non letto:", e, file=sys.stderr, flush=True)
                n["color"] = core.accent()
            print("notifica:", n["app"], n["color"], "urgente" if n["urgent"] else "", "icona=" + n["icon"], "segno=" + n.get("segno", ""), file=sys.stderr, flush=True)
            if n["app"] not in OWN_APPS:
                self.glow.emit(n["color"], n["urgent"])
            self.seen[n["id"]] = n
            if len(self.seen) > 50:
                self.seen.pop(next(iter(self.seen)))
            if self.conf.get("notifiche", True):
                self.notif.emit(n)
                QTimer.singleShot(2500, self.sync_popups)      # Plasma intanto ha registrato l'app (se nuova)

        @Slot(int, str)
        def notifAction(self, nid, key):
            n = self.seen.get(nid, {})
            if n.get("portal") and n.get("entry") and key in (REPLY, "default"):
                self._activate_app(n["entry"])
                return
            if key == REPLY:
                if n.get("hasDefault") or not n.get("entry"):
                    key = "default"
                else:
                    self._activate_app(n["entry"])
                    return
            bus.call("org.freedesktop.Notifications", "/org/freedesktop/Notifications", "org.kde.NotificationManager",
                     "InvokeAction", GLib.Variant("(us)", (nid, key)), None, 0, 2000, None, None, None)

        # ---- risposta scritta nell'isola
        @Slot(int, str)
        def notifReply(self, nid, text):
            n = self.seen.get(nid, {})
            text = text.strip()
            if not n or not text:
                return
            if n.get("inlineReply"):
                # risposta vera: la consegna Plasma stesso, tramite il Centro di controllo (vive in plasmashell
                # e ha il modello delle notifiche con reply()). Gli si passa la richiesta nella sua configurazione.
                req = json.dumps({"id": nid, "text": text, "t": time.time()})
                js = ("for (const c of panels().concat(desktops())) for (const w of c.widgets('org.cristiano.quicktoggles')) {"
                      "w.currentConfigGroup = ['General']; w.writeConfig('replyRequest', %s) }" % json.dumps(req))
                try:
                    bus.call_sync("org.kde.plasmashell", "/PlasmaShell", "org.kde.PlasmaShell", "evaluateScript",
                                  GLib.Variant("(s)", (js,)), None, 0, 3000, None)
                    print("isola: risposta consegnata a Plasma per", n.get("app"), file=sys.stderr, flush=True)
                    return
                except Exception as e:
                    print("isola: risposta via Plasma non riuscita:", e, file=sys.stderr, flush=True)
            # nessuna risposta rapida (es. Karere, WhatsApp): apri la chat giusta e scrivila li'
            entry = n.get("entry", "")
            app_id = entry[:-8] if entry.endswith(".desktop") else entry
            act, target = self.portal_meta.get(nid, ("", None))
            opened = False
            if n.get("portal") and app_id and act.startswith("app."):
                try:
                    params = [target] if target is not None else []
                    bus.call_sync(app_id, "/" + app_id.replace(".", "/").replace("-", "_"), "org.gtk.Actions", "Activate",
                                  GLib.Variant("(sava{sv})", (act[4:], params, {})), None, 0, 2000, None)
                    opened = True
                except Exception as e:
                    print("isola: azione della chat non riuscita:", e, file=sys.stderr, flush=True)
            if not opened and n.get("hasDefault") and not n.get("portal"):
                bus.call("org.freedesktop.Notifications", "/org/freedesktop/Notifications", "org.kde.NotificationManager",
                         "InvokeAction", GLib.Variant("(us)", (nid, "default")), None, 0, 2000, None, None, None)
                opened = True
            if not opened and entry:
                self._activate_app(entry)
            if app_id:
                QTimer.singleShot(900, lambda: self._kwin_raise(app_id))

            def typeit():
                import threading
                def run():
                    try:
                        from tools import snippets
                        if snippets.paste(text):
                            time.sleep(0.3)
                            sock = os.path.join(RUNTIME, ".ydotool_socket")
                            subprocess.run(["ydotool", "key", "28:1", "28:0"], env=dict(os.environ, YDOTOOL_SOCKET=sock),
                                           capture_output=True, timeout=5)
                    except Exception as e:
                        print("isola: scrittura risposta non riuscita:", e, file=sys.stderr, flush=True)
                threading.Thread(target=run, daemon=True).start()
            QTimer.singleShot(1700, typeit)

        # popup di Plasma: quando le notifiche le mostra l'isola, quelli di Plasma sarebbero un doppione.
        # Si spengono per app (ShowPopups=false) solo dove non li hai impostati tu, e si riaccendono
        # quando togli l'opzione o l'isola si chiude. La cronologia delle notifiche resta com'e'.
        def sync_popups(self):
            if not self.conf.get("notifiche", True) or not getattr(self, "watching", False):
                return
            try:
                groups = popup_groups(open(NOTIFYRC).read())
            except OSError:
                groups = {}
            for g in EARLY_APPS + tuple(service_groups()):
                groups.setdefault(g, False)
            mine = [tuple(g) for g in self.conf.get("popupSpenti", [])]
            new = [g for g, has in groups.items() if not has and g not in mine]
            for g in new:
                plasma_popup(g[0], g[1], True)
            if new:
                conf = self.read_conf()
                conf["popupSpenti"] = [list(g) for g in mine + new]
                self.write_conf(conf)

        def restore_popups(self):
            give_back_popups()
            self.conf = self.read_conf()

        # --- vecchio metodo (se Plasma non accetta il watcher): solo bordo di luce
        def monitor(self):
            try:
                addr = Gio.dbus_address_get_for_bus_sync(Gio.BusType.SESSION, None)
                self.mon = Gio.DBusConnection.new_for_address_sync(
                    addr, Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION,
                    None, None)
                self.mon.call_sync("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus.Monitoring",
                                   "BecomeMonitor", GLib.Variant("(asu)", ([
                                       "type='method_call',interface='org.freedesktop.Notifications',member='Notify'"], 0)),
                                   None, 0, 3000, None)
                self.mon.add_filter(self.on_message)
            except GLib.Error as e:
                print("isola: niente bordo di luce:", e.message, file=sys.stderr)

        def on_message(self, conn, msg, incoming):
            try:
                if msg.get_member() == "Notify":
                    b = msg.get_body().unpack()
                    hints = b[6] or {}
                    urg = hints.get("urgency", 1)
                    icon = b[2] or str(hints.get("image-path", "")) or str(hints.get("app_icon", ""))
                    if icon.startswith("file://"):
                        icon = icon[7:]
                    self._notified.emit(b[0], icon, str(hints.get("desktop-entry", "")), urg in (2, b"\x02"))
            except Exception as e:
                print("isola: notifica non letta:", e, file=sys.stderr, flush=True)
            return None     # un "monitor" non deve mai rispondere: altrimenti il bus lo scollega

        @Slot(str, str, str, bool)
        def fire_glow(self, app, icon, entry, urgent):
            if getattr(self, "watching", False) or app in OWN_APPS or self.dnd() or schermi_spenti():     # se Plasma ce le inoltra ci pensa on_watched
                return
            col = app_color(entry, icon, app)
            print("bordo di luce:", app, col, "urgente" if urgent else "", file=sys.stderr, flush=True)
            self.glow.emit(col, urgent)

        def urgent_passes(self):
            try:
                return critical_in_dnd(open(NOTIFYRC).read())
            except OSError:
                return True

        def dnd(self):
            try:
                v = bus.call_sync("org.freedesktop.Notifications", "/org/freedesktop/Notifications",
                                  "org.freedesktop.DBus.Properties", "Get",
                                  GLib.Variant("(ss)", ("org.freedesktop.Notifications", "Inhibited")),
                                  None, 0, 500, None).unpack()[0]
                return bool(v)
            except GLib.Error:
                return False

        @Slot(str, str, float)
        def salta(self, dove, brano, secondi):
            """Sposta il brano (barra della scheda Media)."""
            if not GLib.Variant.is_object_path(brano):
                return
            bus.call(dove, "/org/mpris/MediaPlayer2", "org.mpris.MediaPlayer2.Player", "SetPosition",
                     GLib.Variant("(ox)", (brano, int(secondi * 1e6))), None, 0, 1000, None, None, None)

        def luce_notturna(self):
            try:
                return bool(bus.call_sync("org.kde.KWin", "/org/kde/KWin/NightLight", "org.freedesktop.DBus.Properties", "Get",
                                          GLib.Variant("(ss)", ("org.kde.KWin.NightLight", "enabled")), None, 0, 500, None).unpack()[0])
            except GLib.Error:
                return False

        @Slot(result=int)
        def luminosita(self):
            """Luminosità dello schermo (1-100), -1 se il monitor non la fa regolare."""
            try:
                return int(self._modi().bright_get() or -1)
            except Exception:
                return -1

        @Slot(str, int)
        def cursore(self, che, v):
            """Dai cursori della scheda Comandi."""
            if che == "volume":
                self._vol = v
                subprocess.Popen(["sh", "-c", "wpctl set-volume @DEFAULT_AUDIO_SINK@ %d%%; wpctl set-mute @DEFAULT_AUDIO_SINK@ 0" % v])
            else:
                self.vuole_luce = max(1, v)
                if not getattr(self, "luce_viva", False):       # un solo giro alla volta: conta l'ultimo valore scelto
                    self.luce_viva = True

                    def regola():
                        try:
                            self._modi()
                            sys.path.insert(0, os.path.join(core.HOME, ".local/share/mochaglass-accent"))
                            import daycycle
                            fatto = None
                            while fatto != self.vuole_luce:
                                fatto = self.vuole_luce
                                daycycle.luminosita_subito(fatto)
                        finally:
                            self.luce_viva = False
                    self.in_fondo(regola)

        def _modi(self):
            d = os.path.join(core.HOME, ".local/share/mochaglass-ai")
            if d not in sys.path:
                sys.path.insert(0, d)
            import comandi
            return comandi._modes()

        def meteo_letto(self):
            """Le ultime previsioni, scritte dal widget. Se sono ancora in un'altra lingua le fa riscrivere (weather.py), al massimo ogni 10 minuti."""
            c = core.load_json(os.path.join(core.HOME, ".cache/mochaglass-widgets/weather.json"), {})
            if c and c.get("lingua") != LINGUA:
                chiesto, prg = getattr(self, "_meteo_chiesto", ("", 0)), os.path.join(core.HOME, ".local/share/mochaglass-widgets/code/weather.py")
                if (chiesto[0] != LINGUA or time.time() - chiesto[1] > 600) and os.path.exists(prg):
                    self._meteo_chiesto = (LINGUA, time.time())
                    subprocess.Popen(["setsid", "-f", sys.executable, prg], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return c.get("data") or {}

        # --- preferenze dell'isola (Mocha Studio › Isola): cosa mostrare, cosa vedere a riposo, aspetto
        def prefs(self):
            c = self.conf
            out = {"mostra": dict(ISLAND_SHOW, **c.get("mostra", {})), "riposo": dict(ISLAND_IDLE, **c.get("riposo", {})),
                   "aspetto": dict(ISLAND_LOOK, **c.get("aspetto", {}))}
            if out["riposo"].get("meteo"):
                try:
                    d = self.meteo_letto()
                    if "temp" in d:
                        out["meteo"] = {"temp": d["temp"], "icon": d.get("icon", "")}
                except Exception:
                    pass
            sc = dict(ISLAND_PAGES, **c.get("schede", {}))
            out["schede"] = [k for k in ISLAND_PAGE_ORDER if sc.get(k)]
            if sc.get("meteo"):
                try:
                    d = self.meteo_letto()
                    if "temp" in d:
                        out["meteoPieno"] = {k: d.get(k) for k in ("temp", "feels", "text", "icon", "humidity", "wind",
                                                                    "sunrise", "sunset")}
                        out["meteoPieno"]["hours"] = (d.get("hours") or [])[:8]
                        out["meteoPieno"]["days"] = (d.get("days") or [])[:5]
                except Exception:
                    pass
            if "comandi" in out["schede"] and (self.n % 3 == 0 or not hasattr(self, "_dnd")):
                self._dnd = self.dnd()
                self._notte = self.luce_notturna()
            out["dnd"] = getattr(self, "_dnd", False)
            out["muto"] = getattr(self, "_out_muted", False)
            out["volume"], out["notte"] = getattr(self, "_vol", -1), getattr(self, "_notte", False)
            if out["riposo"].get("modalita"):
                m = core.load_json(os.path.join(core.HOME, ".local/state/mochaglass-mode.json"), {}).get("mode", "")
                if m and m not in ("normale", "standard"):
                    out["modalita"] = m.capitalize()
            return out

        # --- ciclo
        def poll(self):
            passo = 4000 if schermi_spenti() else 1000        # nessuno la vede: basta un giro ogni 4 secondi
            if self.t.interval() != passo:
                self.t.setInterval(passo)
            self.n += 1
            st = {"accent": core.accent(heat=True), "music": self.music(), "download": None, "done": None,
                  "shutdown": None, "isola": self.prefs(), "scosta": scelgo_zona()}
            if self.n % 4 == 1:
                self.in_fondo(lambda: self.slow.update(cam=privacy._extras().camera_users()))
            if self.n % 2 == 1 and (self.audio_vivo or self.n % 4 == 1):
                self.in_fondo(self.guarda_audio)
            if self.n % 5 == 1:
                try:
                    out = subprocess.run(["pw-cli", "ls", "Node"], capture_output=True, text=True, timeout=3).stdout
                    self.slow["screen"] = screencasts(out)
                    # registrazione con Spectacle: da quando (per il cronometro nell'isola)
                    if any("spectacle" in x.lower() for x in self.slow["screen"]):
                        self.slow.setdefault("recStart", int(time.time()))
                    else:
                        self.slow.pop("recStart", None)
                except Exception:
                    pass
                try:
                    import runner
                    timers = []
                    for u, d, l in runner.active_timers():
                        self.tmax[u] = max(self.tmax.get(u, 0), l)
                        timers.append({"unit": u, "label": d.split(" (")[0], "end": int(time.time() + l), "total": int(self.tmax[u])})
                    self.slow["timers"] = timers
                except Exception:
                    self.slow["timers"] = []
            if self.n % 3 == 0 and not os.environ.get("MT_NOMON"):
                was, self.conf = self.conf.get("notifiche", True), self.read_conf()
                now_on = self.conf.get("notifiche", True)
                if was != now_on:
                    self.sync_popups() if now_on else self.restore_popups()
            if time.time() - self.slow.get("custodia", {}).get("t", time.time()) > 180:
                self.slow.pop("custodia", None)          # la copia è morta senza salutare: niente attività fantasma
            st.update(self.slow)
            sd = core.load_json(shutdown.STATEF, None)
            if sd:
                import datetime
                left = (datetime.datetime.fromisoformat(sd["at"]) - datetime.datetime.now()).total_seconds()
                if 0 < left <= 30 * 60:
                    st["shutdown"] = {"verb": shutdown.VERBS[sd["verb"]][1], "end": int(time.time() + left)}
            st["sopra"] = self.leggi_sopra()
            # sotto l'isola non ci sono finestre: musica e timer possono restare grandi (non sapendolo, si fanno piccoli)
            try:
                p = os.path.join(RUNTIME, "mochaglass-isola-coperta")
                segno = (os.stat(p).st_mtime_ns, self.conf.get("monitor"))
                if segno != getattr(self, "_sotto", None):       # islandScreen può costare un programma: solo quando cambia
                    sotto = core.load_json(p, None)
                    self._libera, self._sotto = isinstance(sotto, list) and self.islandScreen() not in sotto, segno
                st["libera"] = self._libera
            except OSError:
                st["libera"] = False
            try:                                          # un telefono sta comandando il PC: si vede finché dura
                st["webcam"] = open(os.path.join(RUNTIME, "mochaglass-webcam")).read(60)
            except OSError:
                st["webcam"] = ""
            try:
                st["telecomando"] = open(os.path.join(RUNTIME, "mochaglass-telecomando")).read(60)
            except OSError:
                st["telecomando"] = ""
            self.downloads(st)
            self.log_music(st["music"])
            dump = json.dumps(st, sort_keys=True)
            if dump != self.last_dump:            # il QML lavora solo quando qualcosa cambia davvero
                self.last_dump = dump
                self.changed.emit(st)

        def leggi_sopra(self):
            """Che cosa occupa il posto dell'isola sul suo monitor: "", "finestra" o "intero" (lo scrive mochaglass-auto)."""
            p = os.path.join(RUNTIME, "mochaglass-isola", "sopra")
            try:
                segno = (os.stat(p).st_mtime_ns, self.conf.get("monitor"))
            except OSError:
                return ""
            if segno != getattr(self, "_segno_sopra", None):
                d = core.load_json(p, {})
                self._sopra, self._segno_sopra = (d.get(self.islandScreen(), "") if isinstance(d, dict) else ""), segno
            return self._sopra

        def log_music(self, m):
            """Brani ascoltati oggi, per "Dove eravamo" (tiene due settimane)."""
            if not m or not m["playing"]:
                return
            key = (m["title"], m["artist"])
            if key == getattr(self, "last_track", None):
                return
            self.last_track = key
            d = os.path.join(core.STATE, "musica")
            os.makedirs(d, exist_ok=True)
            p = os.path.join(d, time.strftime("%Y-%m-%d") + ".json")
            items = core.load_json(p, [])
            items.append({"t": int(time.time()), "title": m["title"], "artist": m["artist"], "art": m["art"]})
            core.save_json(p, items)
            for old in sorted(os.listdir(d))[:-14]:
                os.remove(os.path.join(d, old))

        def downloads(self, st):
            if not dl_dir or not os.path.isdir(dl_dir):
                return
            now, seen = time.time(), {}
            try:
                for e in os.scandir(dl_dir):
                    if PARTIAL.search(e.name):
                        seen[e.name] = e.stat().st_size
            except OSError:
                return
            for name in set(self.partials) - set(seen):      # finito: il file vero ora esiste
                final = PARTIAL.sub("", name)
                if os.path.exists(os.path.join(dl_dir, final)):
                    self.done = {"name": final, "path": os.path.join(dl_dir, final), "until": now + 8}
            grow = {k: v for k, v in seen.items() if v > 0}
            self.partials = seen
            if grow:
                name, size = max(grow.items(), key=lambda kv: kv[1])
                st["download"] = {"name": PARTIAL.sub("", name), "size": ago_size(size), "count": len(grow)}
            if self.done and self.done["until"] > now:
                st["done"] = self.done

        def music(self):
            now = time.time()
            if now - self.players_at > 5:
                self.players_at = now
                try:
                    names = bus.call_sync("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus",
                                          "ListNames", None, None, 0, 1000, None).unpack()[0]
                    self.players = [n for n in names if n.startswith("org.mpris.MediaPlayer2.")]
                except GLib.Error:
                    self.players = []
            best = None
            for n in self.players:
                try:
                    pr = bus.call_sync(n, "/org/mpris/MediaPlayer2", "org.freedesktop.DBus.Properties", "GetAll",
                                       GLib.Variant("(s)", ("org.mpris.MediaPlayer2.Player",)), None, 0, 500, None).unpack()[0]
                except GLib.Error:
                    continue
                md = pr.get("Metadata", {})
                title = md.get("xesam:title", "")
                if not title:
                    continue
                art = md.get("mpris:artUrl", "")
                if art.startswith("http"):
                    art = self.http_art(art)
                item = {"bus": n, "title": title, "artist": ", ".join(md.get("xesam:artist", []) or []),
                        "art": art if art.startswith(("file://", "/")) else "",
                        "playing": pr.get("PlaybackStatus") == "Playing", "length": 0}
                durata = md.get("mpris:length", 0)
                if isinstance(durata, (int, float)) and durata > 0:
                    item.update(length=round(durata / 1e6), pos=max(0, round(pr.get("Position", 0) / 1e6)),
                                seek=bool(pr.get("CanSeek")), track=str(md.get("mpris:trackid", "")))
                if item["playing"]:
                    return item
                best = best or item
            return best

        def http_art(self, url):
            """Percorso locale della copertina; la prima volta la scarica in un thread e intanto non c'e'."""
            folder = os.path.join(RUNTIME, "mochaglass-island", "copertine")
            done = getattr(self, "arts", None)
            if done is None:
                done = self.arts = {}
            if url in done:
                return done[url] or ""
            done[url] = None
            import threading

            def fetch():
                try:
                    done[url] = cached_art(url, folder)
                except Exception as e:
                    print("isola: copertina non scaricata:", e, file=sys.stderr)
            threading.Thread(target=fetch, daemon=True).start()
            return ""

        # --- azioni
        @Slot(str, str)
        def action(self, kind, arg):
            def mpris(method):
                bus.call(arg, "/org/mpris/MediaPlayer2", "org.mpris.MediaPlayer2.Player", method, None, None, 0, 1000,
                         None, None, None)
            if kind in ("PlayPause", "Next", "Previous"):
                mpris(kind)
            elif kind == "timer-cancel":
                subprocess.Popen(["systemctl", "--user", "stop", arg, arg.replace(".timer", ".service")])
            elif kind == "rec-stop":      # la stessa richiesta a Spectacle ferma la registrazione e la salva
                subprocess.Popen(["spectacle", "-R", "region"], start_new_session=True,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            elif kind == "shutdown-cancel":
                subprocess.Popen([sys.executable, os.path.join(core.HERE, "mt.py"), "spegni", "annulla"])
            elif kind == "ponte-scollega":
                subprocess.Popen([sys.executable, os.path.join(core.HERE, "mt.py"), "ponte", "scollega"])
            elif kind == "ponte-webcam":
                subprocess.Popen([sys.executable, os.path.join(core.HERE, "mt.py"), "ponte", "webcam-ferma"])
            elif kind.startswith("ponte-consenti:"):
                subprocess.Popen([sys.executable, os.path.join(core.HERE, "mt.py"), "ponte", "consenti", kind.split(":", 1)[1]])
            elif kind == "mute":
                subprocess.Popen(["pactl", "set-source-mute", "@DEFAULT_SOURCE@", "toggle"])
            elif kind == "open":
                subprocess.Popen(["xdg-open", arg], start_new_session=True)
            elif kind == "show":
                subprocess.Popen(["dolphin", "--select", arg], start_new_session=True)
            elif kind == "mailto":
                subprocess.Popen(["xdg-open", "mailto:" + arg.strip()], start_new_session=True)
            elif kind == "call":
                subprocess.Popen(["xdg-open", "tel:" + re.sub(r"[^\d+]", "", arg)], start_new_session=True)
            elif kind == "map":
                from urllib.parse import quote
                subprocess.Popen(["xdg-open", "https://www.openstreetmap.org/search?query=" + quote(arg)], start_new_session=True)
            elif kind == "track":
                subprocess.Popen(["xdg-open", "https://parcelsapp.com/%s/tracking/" % LINGUA[:2] + arg.replace(" ", "")], start_new_session=True)
            elif kind.startswith("ai-"):
                subprocess.Popen([sys.executable, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "mt.py"),
                                  "chiedi", "--appunti", kind[3:]], start_new_session=True,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            elif kind in ("copyclean", "copyrgb", "copyresult"):
                subprocess.run(["wl-copy", arg])
                self.last_clip = arg
            elif kind == "conv-stop":
                lav = getattr(self, "lavoro", None)
                if lav is not None:
                    lav["stop"] = True
                    if lav.get("proc"):
                        lav["proc"].terminate()
            elif kind.startswith("perche-"):
                from tools import perche
                s = perche.ultima()
                if kind == "perche-dettagli" or not s or s["app"] != arg:
                    subprocess.Popen([sys.executable, os.path.join(core.HERE, "mt.py"), "perche"], start_new_session=True,
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                elif kind == "perche-riprova":
                    perche.riprova(s)
                else:
                    def lavora():
                        ok, frase = perche.ripara(s)
                        if frase:
                            self._said_bg.emit(frase, ok)
                    self.in_fondo(lavora)
            elif kind == "custodia-apri":
                subprocess.Popen([sys.executable, os.path.join(core.HERE, "mt.py"), "custodia"], start_new_session=True,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            elif kind == "shelf-add":
                self.shelfAdd(arg.split("\n"))
                self.said.emit(trad("Nello scaffale"), True)
            elif kind.startswith("conv:"):
                self.converti_file(kind[5:], [p for p in arg.split("\n") if p])

        def converti_file(self, ext, paths):
            if self.slow.get("conv"):
                self.said.emit(trad("Finisco prima la conversione in corso"), False)
                return
            nome = ETICHETTE.get(ext, ext.upper())
            lav = self.lavoro = {}
            stato = {"text": os.path.basename(paths[0]) if len(paths) == 1 else trad("1 di %d") % len(paths), "sub": nome, "p": 0.0}
            self.slow["conv"] = stato

            def work():
                done, errori, prima = [], [], sum(os.path.getsize(p) for p in paths)
                try:
                    if ext == "unico":
                        done.append(pdf_unico(paths, lav))
                    else:
                        for i, p in enumerate(paths):
                            if len(paths) > 1:
                                stato["text"] = trad("%d di %d · %s") % (i + 1, len(paths), os.path.basename(p))
                            stato["p"] = i / len(paths)
                            try:
                                done.append(convert_file(p, ext, lambda x, i=i: stato.update(p=round((i + x) / len(paths), 2)), lav))
                            except Annullata:
                                raise
                            except Exception as e:
                                print("isola: conversione non riuscita", p, e, file=sys.stderr, flush=True)
                                errori.append(str(e))
                except Annullata:
                    self._said_bg.emit(trad("Conversione annullata"), True)
                    return
                except Exception as e:
                    print("isola: conversione non riuscita", e, file=sys.stderr, flush=True)
                    errori.append(str(e))
                finally:
                    self.slow.pop("conv", None)
                if done:
                    last = done[-1]
                    dopo = sum(os.path.getsize(p) for p in done if os.path.isfile(p))
                    sub = "%s → %s" % (peso(prima), peso(dopo)) if ext == "leggero" and not errori else trad("Pronto, accanto all'originale")
                    if errori:
                        sub = trad("%d non riusciti") % len(errori) if len(errori) > 1 else trad("1 non riuscito")
                    self._converted.emit({"kind": "files", "icon": file_icon(last),
                                          "label": os.path.basename(last) if len(done) == 1 else trad("%d file in %s") % (len(done), nome),
                                          "sub": sub, "detail": last, "actions": [{"id": "open", "label": trad("Apri")}, {"id": "show", "label": trad("Mostra")}]})
                elif errori:
                    noto = next((e for e in errori if e in (trad("già leggero"),) or e == trad("questo PDF è fatto di immagini, non contiene testo")), "")
                    self._said_bg.emit({trad("già leggero"): trad("Era già leggero, non cambio nulla")}.get(noto) or
                                       (noto and noto[0].upper() + noto[1:]) or trad("Conversione non riuscita"), False)
            self.in_fondo(work)
            self.poll()                                  # l'attività compare subito

        @Slot("QVariantList")
        def drop(self, urls):
            """File lasciati sull'isola: si convertono, o si parcheggiano nello scaffale."""
            from urllib.parse import unquote
            paths = [p for p in (unquote(str(u)[7:]) if str(u).startswith("file://") else str(u) for u in urls) if os.path.exists(p)]
            if not paths:
                return
            c = classify_files(paths) or {"kind": "files", "icon": file_icon(paths[0]), "detail": "\n".join(paths), "actions": [],
                                          "label": os.path.basename(paths[0].rstrip("/")) if len(paths) == 1 else trad("%d elementi") % len(paths),
                                          "sub": trad("Tienilo a portata di mano")}
            c["actions"] = c["actions"][:4] + [{"id": "shelf-add", "label": trad("Scaffale")}]
            self.clip.emit(c)

        def testo_dallo_schermo(self):
            """Scegli una zona: il testo che c'è dentro finisce negli appunti (tesseract, tutto in locale)."""
            import tempfile
            with tempfile.TemporaryDirectory(prefix="mocha-testo-") as d:
                f = os.path.join(d, "zona.png")
                subprocess.run(["spectacle", "--region", "--background", "--nonotify", "--output", f], capture_output=True, timeout=180)
                if not os.path.exists(f):
                    return                                # hai premuto Esc
                testo = leggi_testo(f)
            if not testo:
                self._said_bg.emit(trad("Qui non trovo testo"), False)
                return
            self.last_clip = testo
            subprocess.run(["wl-copy"], input=testo, text=True)
            c = classify_clip(testo) or misura(testo) or {"actions": []}
            una = " ".join(testo.split())
            self._converted.emit({"kind": "text", "icon": "edit-select-text", "label": trad("Testo copiato"), "color": "",
                                  "sub": una[:60] + ("…" if len(una) > 60 else ""), "detail": c.get("detail", testo),
                                  "result": c.get("result", ""), "actions": c["actions"]})

        # --- schede: scorciatoie e comandi rapidi
        @Slot(str, str)
        def quick(self, kind, arg):
            env = dict(os.environ, YDOTOOL_SOCKET=os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/run/user/%d" % os.getuid()),
                                                                ".ydotool_socket"))
            mt = [sys.executable, os.path.join(core.HERE, "mt.py")]

            def bg(*cmd):
                subprocess.Popen(list(cmd), start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
            if kind == "key" and arg in KEYS:
                # l'isola non prende il fuoco: i tasti arrivano alla finestra che stavi usando
                bg("sh", "-c", "sleep 0.15; ydotool key " + KEYS[arg])
            elif kind == "appunti":
                bg("gdbus", "call", "--session", "--dest", "org.kde.kglobalaccel", "--object-path", "/component/plasmashell",
                   "--method", "org.kde.kglobalaccel.Component.invokeShortcut", "show-on-mouse-pos")
            elif kind == "converti":
                files = clipboard_files()
                if files:
                    c = classify_files(files)
                    if c:
                        self.clip.emit(c)
                    else:
                        self.said.emit(trad("Questi file insieme non si convertono"), False)
                    return
                try:
                    text = subprocess.run(["wl-paste", "--no-newline", "--type", "text"], capture_output=True, text=True,
                                          timeout=2).stdout
                except Exception:
                    text = ""
                def cerca():
                    c = misura(text, chiesto=True) or classify_clip(text)
                    if c:
                        self._converted.emit(c)
                    else:
                        self._said_bg.emit(trad("Copia una misura, un prezzo, un colore o un file e riprova"), False)
                self.in_fondo(cerca)
            elif kind == "ocr":
                self.in_fondo(self.testo_dallo_schermo)
            elif kind == "cattura":
                bg("spectacle", "-r")
            elif kind == "registra":
                bg("spectacle", "-R", "region")
            elif kind == "lens":
                bg("gtk-launch", "mochaglass-lens")
            elif kind == "frasi":
                bg(*(mt + ["testo"]))
            elif kind == "incolla":
                bg("sh", "-c", "sleep 0.3; exec \"$@\"", "_", *(mt + ["incolla"]))
            elif kind == "mt" and arg in ("colore", "lento", "perche", "cattura-lunga", "sottotitoli", "detta"):
                bg("sh", "-c", "sleep 0.3; exec \"$@\"", "_", *(mt + [arg]))
            elif kind == "note":
                bg(*(mt + ["note"]))
            elif kind == "ai":
                bg(*(mt + ["chiedi"]))
            elif kind == "emoji":
                bg("plasma-emojier")
            elif kind == "cmd":
                import threading

                def work():
                    ai_dir = os.path.join(core.HOME, ".local/share/mochaglass-ai")
                    if ai_dir not in sys.path:
                        sys.path.insert(0, ai_dir)
                    try:
                        c = misura(arg, chiesto=True) or classify_clip(arg)
                        if c and c["kind"] in ("misura", "math", "color"):
                            self._converted.emit(c)
                            return
                        import comandi
                        acts = comandi.parse(arg)
                        if not acts:
                            # non e' un comando di sistema: la domanda va a Mocha AI
                            subprocess.Popen(mt + ["chiedi", arg], start_new_session=True,
                                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                            self.said.emit(trad("Lo chiedo a Mocha AI…"), True)
                            return
                        esiti = comandi.esegui(acts)
                        self.said.emit("  ·  ".join(r.replace("\n", "  ·  ") if a.get("info") else r.split("\n")[0].rstrip(":") for a, _, r in esiti),
                                       all(ok for _, ok, _ in esiti))
                    except Exception as e:
                        self.said.emit(trad("Non riuscito: %s") % e, False)
                threading.Thread(target=work, daemon=True).start()

        @Slot(QObject, int, int, int, int)
        def setMask(self, win, x, y, w, h):
            win.setMask(QRegion(x, y, max(1, w), max(1, h)))

        # --- scaffale: file parcheggiati sul bordo destro dello schermo principale
        shelfChanged = Signal()

        @Slot(result="QVariantList")
        def shelf(self):
            out = []
            for p in core.load_json(SHELF, []):
                if os.path.exists(p):
                    out.append({"path": p, "name": os.path.basename(p.rstrip("/")) or p, "icon": file_icon(p),
                                "thumb": p if re.search(r"\.(png|jpe?g|webp|gif|bmp)$", p, re.I) else ""})
            return out

        @Slot("QVariantList")
        def shelfAdd(self, urls):
            items = core.load_json(SHELF, [])
            for p in percorsi(urls):
                if os.path.exists(p) and p not in items:
                    items.append(p)
            core.save_json(SHELF, items)
            self.shelfChanged.emit()

        @Slot(str)
        def shelfRemove(self, path):
            core.save_json(SHELF, [p for p in core.load_json(SHELF, []) if p != path])
            self.shelfChanged.emit()

        @Slot()
        def shelfClear(self):
            core.save_json(SHELF, [])
            self.shelfChanged.emit()

        # --- agenda dell'isola (al posto dell'orologio di KDE)
        @Slot(result="QVariantList")
        def reminders(self):
            """Promemoria non fatti dei prossimi 7 giorni: {at (ms), title}."""
            import time as _t
            now = _t.time()
            return [{"at": r["at"] * 1000, "title": r["text"]}
                    for r in sorted(core.load_json(os.path.join(core.CONF, "promemoria.json"), []), key=lambda r: r["at"])
                    if not r.get("done") and now - 3600 < r["at"] < now + 7 * 86400]

        @Slot(str)
        def openCalendar(self, day):
            # le app calendario non accettano un giorno da riga di comando: si aprono su oggi
            subprocess.Popen([sys.executable, os.path.join(core.HERE, "mt.py"), "calendario"], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        @Slot(result=str)
        def islandScreen(self):
            """Monitor dell'isola: quello scelto (clic destro sull'isola), altrimenti il principale di KDE."""
            return core.load_json(os.path.join(core.CONF, "isola.json"), {}).get("monitor") or self.primaryScreen()

        @Slot(str, str)
        def segnaBlocco(self, monitor, stile):
            """Dice alla schermata di blocco dove sta l'isola: sbloccando, il suo orologio viene a finire qui (Continuo.qml)."""
            p = os.path.expanduser("~/.local/share/plasma/shells/org.kde.plasma.desktop/contents/lockscreen/MochaIsola.js")
            nuovo = ".pragma library\nvar monitor = %s, stile = %s;\n" % (json.dumps(monitor), json.dumps(stile))
            try:
                with open(p) as f:              # se non c'e', la schermata di blocco e' quella di KDE: niente da dire
                    if f.read() == nuovo:
                        return
                with open(p + ".tmp", "w") as f:
                    f.write(nuovo)
                os.replace(p + ".tmp", p)
            except OSError:
                pass

        @Slot(str)
        def setIslandScreen(self, name):
            path = os.path.join(core.CONF, "isola.json")
            conf = core.load_json(path, {})
            conf["monitor"] = name
            core.save_json(path, conf)

        @Slot(result=str)
        def primaryScreen(self):
            try:
                r = subprocess.run(["kscreen-doctor", "-j"], capture_output=True, text=True, timeout=3)
                outs = [o for o in json.loads(r.stdout)["outputs"] if o.get("enabled")]
                return min(outs, key=lambda o: o.get("priority", 99))["name"]
            except (ValueError, KeyError, OSError, subprocess.TimeoutExpired):
                return ""

    api = Api()
    if args and args[0] == "demo":                       # prova: stato finto, niente lettura del sistema
        api.t.stop()
        what = set(args[1:])
        now = int(time.time())
        demo = {"accent": core.accent(), "mic": [], "cam": [], "muted": False, "screen": [], "timers": [],
                "music": None, "download": None, "done": None, "shutdown": None}
        if "musica" in what or "tutto" in what or "aperta" in what:
            demo["music"] = {"bus": "x", "title": "Moonlit Harbor", "artist": "Paper Kites Trio",
                             "art": os.environ.get("MT_DEMO_ART", ""), "playing": True, "length": 214, "pos": 83, "seek": True, "track": "/x"}
        if "timer" in what or "tutto" in what or "aperta" in what:
            demo["timers"] = [{"unit": "x.timer", "label": trad("Pasta"), "end": now + 452, "total": 600}]
        if "microfono" in what or "tutto" in what:
            demo["mic"] = ["Firefox"]
        if "download" in what or "tutto" in what:
            demo["download"] = {"name": "fedora-45.iso", "size": "1,2 GB", "count": 1}
        if "spegnimento" in what:
            demo["shutdown"] = {"verb": trad("Spegnimento"), "end": now + 95}
        if "conversione" in what:
            demo["conv"] = {"text": "vacanze.mkv", "sub": "MP4", "p": 0.42}
        if "custodia" in what:
            demo["custodia"] = {"p": 0.42}
        if "misura" in what:
            QTimer.singleShot(600, lambda: api.clip.emit(misura("5 miles")))
        if "perche" in what:
            from tools import perche
            QTimer.singleShot(600, lambda: api.clip.emit(perche.scheda({"icona": "gimp", "nome": "GIMP", "motivo": trad("Manca un pezzo") + ": libfoo.so.1", "ripara": "libreria", "app": "x"})))
        if "ponte" in what:
            from tools import ponte
            ev = {"tipo": "file", "da": "iPhone", "file": [x for x in os.environ.get("MT_DEMO_FILE", "").split(":") if x]}
            QTimer.singleShot(600, lambda: api.clip.emit(ponte.scheda(ev if ev["file"] else {"tipo": "link", "da": "iPhone", "testo": "https://www.example.org/ricetta"})))
        if "file" in what:
            QTimer.singleShot(600, lambda: api.clip.emit({"kind": "files", "icon": "video-x-generic", "label": "vacanze.mkv", "sub": trad("Converti") + "  ·  1,2 GB", "detail": "/x",
                                                          "actions": [{"id": "conv:" + t, "label": ETICHETTE.get(t, t.upper())} for t in ("mp4", "leggero", "gif", "mp3")]}))
        try:
            demo["isola"] = api.prefs()
        except Exception:
            pass
        QTimer.singleShot(300, lambda: api.changed.emit(demo))
        if os.environ.get("MT_DEMO_PAGE"):
            QTimer.singleShot(400, lambda: core.run.engine.rootObjects()[0].setProperty("page", os.environ["MT_DEMO_PAGE"]))
        def later(ms, fn):        # conta dal momento in cui l'interfaccia e' pronta (come la cattura di prova)
            QTimer.singleShot(0, lambda: QTimer.singleShot(ms, fn))
        if "notifica" in what:
            n = {"id": 7, "app": "Telegram", "title": "Giulia", "body": trad("Stasera alle 8 al solito posto?"), "image": "",
                 "icon": "", "entry": "", "actions": [{"key": "reply", "label": trad("Rispondi")}], "hasDefault": True,
                 "urgent": False, "timeout": -1, "color": "#89b4fa"}
            later(int(os.environ.get("MT_DEMO_NOTE_MS", "500")), lambda: api.notif.emit(n))
        if "aperta" in what:
            QTimer.singleShot(500, lambda: core.run.engine.rootObjects()[0].setProperty("open", True))
        if "volume" in what:
            QTimer.singleShot(500, lambda: api.volume.emit(64, False, trad("Casse Pebble")))
    else:
        # SIGTERM (logout, systemctl stop): si esce pulendo, cosi' i popup di Plasma tornano come prima
        import signal
        from PySide6.QtWidgets import QApplication as _A
        signal.signal(signal.SIGTERM, lambda *a: _A.quit())
        import socket
        from PySide6.QtCore import QSocketNotifier
        svegliami, sveglia = socket.socketpair()        # il segnale sveglia Qt subito, senza controlli ogni mezzo secondo
        svegliami.setblocking(False); sveglia.setblocking(False)
        signal.set_wakeup_fd(sveglia.fileno())
        campanello = QSocketNotifier(svegliami.fileno(), QSocketNotifier.Read)
        campanello.activated.connect(lambda *a: svegliami.recv(64))
    try:
        return core.run("Island", api, layer=True)
    finally:
        if not (args and args[0] == "demo") and not os.environ.get("MT_NOMON"):
            try:
                bus.call_sync("org.freedesktop.Notifications", "/org/freedesktop/Notifications",
                              "org.kde.NotificationManager", "UnRegisterWatcher", None, None, 0, 1000, None)
            except GLib.Error:
                pass
            api.restore_popups()
        try:
            os.remove(PIDFILE)
        except OSError:
            pass
