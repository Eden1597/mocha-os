"""Mocha OS — i temi fatti da te (Mocha Studio > Temi > «Crea un tema»): stessi ingredienti di quelli pronti.

Ognuno sta in ~/.local/share/mochaglass-temi/ID: tema.json e, se lo sfondo e' una foto, la foto (la tua resta dov'e').
Lo sfondo e' uno dei nostri, che sa gia' passare dal giorno alla notte, oppure una foto: l'altro momento si ricava
da lei cambiando solo luce e colori, o si sceglie una seconda foto. Il motore che li applica e' temi.py.
"""
import contextlib
import glob
import hashlib
import json
import math
import os
import re
import secrets
import shutil
import subprocess
import time

import colorazioni
import forme
from leggibile import leggibile
import sys
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

HOME = os.path.expanduser("~")
HERE = os.path.dirname(os.path.abspath(__file__))
CARTELLA = os.path.join(HOME, ".local/share/mochaglass-temi")
BOZZE = os.path.join(HOME, ".cache/mochaglass-accent/temi-bozze")       # foto e prove dell'editor
SUONI = ("vetro", "ceramica", "gocce", "legno", "onda", "carillon", "geometrico")
MISURA = "640x360"
LUNGO = 28                                                              # lettere del nome
VERSIONE = 1                                                            # si alza se cambia la resa delle foto
ID = re.compile(r"mio-[0-9a-f]{8}")
SCURA = .45                                                             # sotto questa luce media una foto e' gia' di notte
# foto: come si sposta la chiarezza (0..1). Di notte il chiaro scende molto; di giorno si aprono le ombre
NOTTE = [(0, .03), (.30, .15), (.60, .30), (.85, .46), (1, .60)]
GIORNO = [(0, .06), (.15, .30), (.35, .56), (.70, .86), (1, 1)]
VERA = {"Lago all alba": trad("Lago all'alba"), "Caffe e latte": trad("Caffè e latte")}


def nome_sfondo(n):
    return trad(VERA.get(n, n))


# ------------------------------------------------------------------ leggere e controllare
def controlla(d, cartella=""):
    """Un tema con solo valori che esistono, oppure ValueError. Le foto: nomi dentro `cartella`, o percorsi interi nelle bozze."""
    if not isinstance(d, dict):
        raise ValueError(trad("tema illeggibile"))
    nome = " ".join(str(d.get("nome", "")).split())[:LUNGO].strip()
    t = {"nome": nome, "colore": d.get("colore", "originale"), "forma": d.get("forma", "squircle"), "suoni": d.get("suoni", "vetro"),
         "fisso": str(d.get("fisso") or "").lower(), "sfondo": "", "foto": "", "altra": "", "momento": ""}
    for k, ammessi in (("colore", colorazioni.COLORI), ("forma", forme.FORME), ("suoni", SUONI)):
        if t[k] not in ammessi:
            raise ValueError(trad("%s sconosciuto: %s") % (k, t[k]))
    if t["fisso"] and not re.fullmatch(r"#[0-9a-f]{6}", t["fisso"]):
        raise ValueError(trad("colore sconosciuto: ") + t["fisso"])
    if d.get("foto"):
        for k in ("foto", "altra"):
            f = str(d.get(k) or "")
            if f and cartella:
                f = os.path.join(cartella, os.path.basename(f))
            if f and not os.path.isfile(f):
                raise ValueError(trad("la foto dello sfondo non c'è più"))
            t[k] = f
        t["momento"] = "notte" if d.get("momento") == "notte" else "giorno"
    else:
        t["sfondo"] = d.get("sfondo", "")
        if t["sfondo"] not in colorazioni.LUCI:
            raise ValueError(trad("sfondo sconosciuto: %s") % t["sfondo"])
    a = d.get("accento")
    ok = isinstance(a, list) and len(a) == 2 and all(isinstance(x, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", x) for x in a)
    t["accento"] = a if ok else ["#b4befe", "#b4befe"]
    return t


def _leggi(ident):
    d = os.path.join(CARTELLA, ident)
    with open(os.path.join(d, "tema.json")) as fh:
        j = json.load(fh)
    t = controlla(j, d)
    if not t["nome"]:
        raise ValueError(trad("tema senza nome"))
    t.update(id=ident, mio=True, creato=j.get("creato") if isinstance(j.get("creato"), (int, float)) else 0,
             frase=trad("Tuo, con una tua foto") if t["foto"] else trad("Tuo, con lo sfondo «%s»") % nome_sfondo(t["sfondo"]))
    return t


def tutti():
    """I tuoi temi, dal piu' recente. Uno rovinato si salta: gli altri devono funzionare."""
    out = []
    with contextlib.suppress(OSError):
        for n in os.listdir(CARTELLA):
            if ID.fullmatch(n):
                with contextlib.suppress(OSError, ValueError, TypeError):
                    out.append(_leggi(n))
    return sorted(out, key=lambda t: (-t["creato"], t["id"]))


def esiste(ident):
    return os.path.isfile(os.path.join(CARTELLA, ident, "tema.json"))


def revisione(t):
    """Cambia quando cambia lo sfondo: le immagini nuove non prendono il posto di quelle che il desktop sta usando."""
    return hashlib.sha1("|".join(str(t.get(k, "")) for k in ("sfondo", "colore", "foto", "altra", "momento")).encode()).hexdigest()[:8]


# ------------------------------------------------------------------ foto
def importa(f):
    """Copia pronta all'uso: diritta, in sRGB, non enorme, senza i dati nascosti (luogo, data). -> {file, momento, avviso}"""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtCore import QSize, Qt
    from PySide6.QtGui import QColorSpace, QImage, QImageReader
    QImageReader.setAllocationLimit(1500)
    r = QImageReader(f)
    r.setAutoTransform(True)
    img = r.read()
    if img.isNull():
        raise ValueError(trad("questa immagine non si apre: scegline una JPG, PNG, WebP o AVIF"))
    w, h = img.width(), img.height()
    if max(w, h) > 7680:
        img = img.scaled(QSize(7680, 7680), Qt.KeepAspectRatio, Qt.SmoothTransformation)
    if img.colorSpace().isValid():
        img = img.convertedToColorSpace(QColorSpace(QColorSpace.SRgb))
    if img.hasAlphaChannel():                             # un PNG trasparente: sotto ci va lo scuro di Mocha
        from PySide6.QtGui import QPainter
        fondo = QImage(img.size(), QImage.Format_RGB32)
        fondo.fill(0xff11111b)
        p = QPainter(fondo)
        p.drawImage(0, 0, img)
        p.end()
        img = fondo
    img = img.convertToFormat(QImage.Format_RGB888)
    for k in img.textKeys():
        img.setText(k, "")
    img.setColorSpace(QColorSpace())
    os.makedirs(BOZZE, exist_ok=True)
    _sfoltisci_bozze()
    dst = os.path.join(BOZZE, "foto-%s.jpg" % secrets.token_hex(6))
    if not img.save(dst, "JPG", 95):
        raise RuntimeError(trad("la foto non si salva: controlla lo spazio libero"))
    return {"file": dst, "momento": "notte" if luce_media(dst) < SCURA else "giorno",
            "avviso": trad("La foto è %d×%d: sullo schermo può apparire sgranata.") % (w, h) if w < 1600 or h < 900 else ""}


def _sfoltisci_bozze(giorni=2):
    for f in glob.glob(os.path.join(BOZZE, "*")):
        with contextlib.suppress(OSError):
            if time.time() - os.path.getmtime(f) > giorni * 86400:
                os.remove(f)


def luce_media(f):
    o = subprocess.run(["magick", f + "[0]", "-resize", "32x32!", "-depth", "8", "rgb:-"], capture_output=True, check=True).stdout
    v = [colorazioni.in_oklch(*(x / 255 for x in o[i:i + 3]))[0] for i in range(0, len(o) - 2, 3)]
    return sum(v) / len(v)


def trasforma(L, C, h, tinta=None, forza=1.0, verso="", dominante=0.0):
    """Un colore della foto nella tinta e nel momento nuovi. Niente salti fra colori vicini: in una foto si vedrebbero."""
    if tinta is not None:
        h = tinta + 40 * math.sin(math.radians(colorazioni.differenza(h, dominante)))
        C *= forza
    if verso:
        L = colorazioni._curva(L, NOTTE if verso == "notte" else GIORNO)
    if verso == "notte":                                  # meno colore, e un velo di blu come al chiaro di luna
        f = math.radians(h)
        a, b = .68 * C * math.cos(f), .68 * C * math.sin(f)
        if tinta is None:
            k = .030 * min(1.0, L / .25)
            a, b = a + k * math.cos(math.radians(270)), b + k * math.sin(math.radians(270))
        C, h = math.hypot(a, b), math.degrees(math.atan2(b, a))
    elif verso == "giorno":
        C *= 1.08
    return L, C, h % 360


def _tabella(dest, tinta, forza, verso, dominante, livello):
    n, dati = livello * livello, bytearray()
    for b in range(n):
        for g in range(n):
            for r in range(n):
                for c in colorazioni.in_rgb(*trasforma(*colorazioni.in_oklch(r / (n - 1), g / (n - 1), b / (n - 1)), tinta, forza, verso, dominante)):
                    dati += int(round(c * 65535)).to_bytes(2, "big")
    with open(dest, "wb") as fh:
        fh.write(b"P6\n%d %d\n65535\n" % (livello ** 3, livello ** 3) + dati)


def _segno(src):
    return "foto-" + hashlib.sha1(src.encode()).hexdigest()[:10]


def crea_foto(src, colore, verso, uscita, misura=None):
    """La foto nella colorazione e nel momento chiesti (verso «» = la sua luce). Sempre una copia: l'originale puo' sparire."""
    _, tinta, forza = colorazioni.COLORI[colore]
    st = os.stat(src)
    chiave = hashlib.sha1(repr((VERSIONE, st.st_mtime_ns, st.st_size, colorazioni.COLORI[colore], verso, misura)).encode()).hexdigest()[:8]
    dst = os.path.join(uscita, "%s-%s-%s.jpg" % (_segno(src), verso or "sua", chiave))
    if os.path.exists(dst):
        return dst
    os.makedirs(uscita, exist_ok=True)
    tab, tmp = dst + ".%d.ppm" % os.getpid(), dst + ".%d.tmp.jpg" % os.getpid()
    try:
        cmd = ["magick", src + "[0]"] + (["-resize", misura + "^", "-clamp", "-gravity", "center", "-extent", misura] if misura else [])
        if tinta is not None or verso:
            _tabella(tab, tinta, forza, verso, colorazioni.dominante(src) if tinta is not None else 0.0, 6 if misura else 8)
            cmd += [tab, "-hald-clut"]
        elif not misura:
            shutil.copyfile(src, tmp)
            cmd = None
        if cmd:
            subprocess.run(cmd + ["-sampling-factor", "4:4:4", "-quality", "94", tmp], check=True, capture_output=True)
        colorazioni.pubblica(tmp, dst)
    finally:
        for f in (tab, tmp):
            with contextlib.suppress(FileNotFoundError):
                os.remove(f)
    return dst


# ------------------------------------------------------------------ immagini di un tema, pronto o tuo
def crea(t, momento, formato="normale", uscita=None, misura=None):
    if not t.get("foto"):
        return colorazioni.crea(t["sfondo"], t["colore"], momento, formato, uscita=uscita or colorazioni.USCITA, misura=misura)
    if momento == t["momento"]:
        return crea_foto(t["foto"], t["colore"], "", uscita or BOZZE, misura)
    if t["altra"]:
        return crea_foto(t["altra"], t["colore"], "", uscita or BOZZE, misura)
    return crea_foto(t["foto"], t["colore"], momento, uscita or BOZZE, misura)


def formati(t, fs):
    """Una foto normale non si stira su due monitor: va intera su ognuno, a meno che sia gia' un panorama."""
    if t.get("foto") and "esteso" in fs.values():
        for f in filter(None, (t["foto"], t["altra"])):
            o = subprocess.run(["magick", "identify", "-ping", "-format", "%w %h", f + "[0]"], capture_output=True, text=True, check=True)
            w, h = map(int, o.stdout.split())
            if w < 2.2 * h:
                return {k: "normale" for k in fs}
    return fs


def accento(t, giorno, notte):
    """I due colori d'accento: quello scelto, o quelli che accent.sh ricavera' dagli sfondi."""
    if t["fisso"]:
        return [leggibile(t["fisso"])] * 2
    out = []
    for f in (giorno, notte):
        try:
            c = subprocess.run(["bash", os.path.join(HERE, "accent.sh"), "colore", f], capture_output=True, text=True, timeout=20).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            c = ""
        out.append(c if re.fullmatch(r"#[0-9a-fA-F]{6}", c) else "#b4befe")
    return out


# ------------------------------------------------------------------ salvare e togliere
def salva(d, altri, anteprime):
    """Scrive un tema nuovo, o lo stesso se `id` c'e' gia'. `altri`: i nomi gia' presi, {id: nome}. -> id"""
    ident = d.get("id") or ""
    if ident and not (ID.fullmatch(ident) and os.path.isdir(os.path.join(CARTELLA, ident))):
        raise ValueError(trad("questo tema non c'è più"))
    t = controlla(d)
    if not t["nome"]:
        raise ValueError(trad("dai un nome al tema"))
    if any(n.casefold() == t["nome"].casefold() for i, n in altri.items() if i != ident):
        raise ValueError(trad("c'è già un tema che si chiama «%s»") % t["nome"])
    nuovo, creato = not ident, time.time()
    if nuovo:
        ident = "mio-" + secrets.token_hex(4)
    else:
        with contextlib.suppress(OSError, ValueError, AttributeError):
            with open(os.path.join(CARTELLA, ident, "tema.json")) as fh:
                creato = json.load(fh).get("creato") or creato
    casa = os.path.join(CARTELLA, ident)
    t["accento"] = accento(t, *(crea(t, m, uscita=BOZZE if t["foto"] else anteprime, misura=MISURA) for m in ("giorno", "notte")))
    try:
        os.makedirs(casa, exist_ok=True)
        for k in ("foto", "altra"):
            if t[k]:
                if os.path.dirname(os.path.abspath(t[k])) != casa:
                    n = "foto-%s.jpg" % secrets.token_hex(4)
                    shutil.copyfile(t[k], os.path.join(casa, n))
                    t[k] = n
                t[k] = os.path.basename(t[k])
        tmp = os.path.join(casa, "tema.json.tmp")
        with open(tmp, "w") as fh:
            json.dump({**{k: v for k, v in t.items() if v != ""}, "creato": creato}, fh, ensure_ascii=False, indent=1)
        os.replace(tmp, os.path.join(casa, "tema.json"))
    except OSError:
        if nuovo:
            shutil.rmtree(casa, ignore_errors=True)
        raise
    for f in glob.glob(os.path.join(casa, "foto-*.jpg")):           # le foto di prima non servono piu'
        if os.path.basename(f) not in (t["foto"], t["altra"]):
            _dimentica(f, anteprime)
            os.remove(f)
    return ident


def _dimentica(foto, anteprime):
    for d in (anteprime, BOZZE):
        for f in glob.glob(os.path.join(d, _segno(foto) + "-*")):
            with contextlib.suppress(OSError):
                os.remove(f)


def elimina(ident, anteprime):
    if not ID.fullmatch(ident or "") or not os.path.isdir(os.path.join(CARTELLA, ident)):
        raise ValueError(trad("questo tema non c'è più"))
    casa = os.path.join(CARTELLA, ident)
    for f in glob.glob(os.path.join(casa, "foto-*.jpg")):
        _dimentica(f, anteprime)
    shutil.rmtree(casa)
