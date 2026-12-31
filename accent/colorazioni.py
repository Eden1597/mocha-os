#!/usr/bin/env python3
"""Mocha OS — gli sfondi originali in altre colorazioni, create sul PC quando servono.

La luce resta quella dell'immagine; cambia la tinta (spazio OKLCh, chiarezza percepita costante).
Le tinte lontane dalla dominante vengono avvicinate a quella nuova, cosi' la tavolozza resta unita
e l'accento ricavato dallo sfondo va nella stessa direzione.

Giorno e notte sono la STESSA immagine: stesse forme, cambiano solo luce e colori (`LUCI`), e dove
c'e' un cielo il sole diventa luna e compaiono le stelle. Cosi' il passaggio e' una dissolvenza di colori.

  colorazioni.py elenco                          sfondi e colorazioni disponibili
  colorazioni.py crea SFONDO COLORE [giorno|notte] [normale|esteso|verticale] [CARTELLA]   stampa il file creato
"""
import hashlib, math, os, re, subprocess, sys
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

HOME = os.path.expanduser("~")
ORIGINALI = os.path.join(HOME, ".local/share/mochaglass-sfondi")
USCITA = os.path.join(HOME, ".cache/mochaglass-accent/colorazioni")
VERSIONE = 5                      # si alza se cambia la resa: i file in cache si rifanno
FORMATI = ("normale", "esteso", "verticale")
# nome -> (etichetta, tinta OKLCh in gradi, forza del colore); None = colori originali
COLORI = {
    "originale": ("Originale", None, 1.0),
    "ambra":     ("Ambra", 72, 1.05),
    "ciliegia":  ("Ciliegia", 12, 1.0),
    "lilla":     ("Lilla", 305, 1.0),
    "oceano":    ("Oceano", 250, 1.0),
    "salvia":    ("Salvia", 155, 0.8),
}
STRETTA = 0.22                    # quanto restano distanti le tinte secondarie (1 = come nell'originale)
LIVELLO = 8                       # tabella 64x64x64

# Per ogni sfondo: il momento dell'originale e come si sposta la chiarezza (0..1) per avere l'altro.
# "astro": da questa chiarezza in su e' il sole, che di notte resta acceso; "cielo": di notte ci sono le stelle.
_NOTTE = [(0, .08), (.30, .15), (.60, .28), (.85, .45), (1, .62)]
_GIORNO = [(0, .60), (.15, .69), (.30, .80), (.50, .89), (.75, .96), (1, .99)]
LUCI = {
    "Archi moka":          ("giorno", _NOTTE, {}),
    "Colline al tramonto": ("giorno", [(0, .07), (.30, .14), (.60, .28), (.80, .38), (.93, .47)], {"astro": .955, "cielo": True}),
    "Crema":               ("giorno", [(0, .10), (.55, .18), (.75, .30), (.90, .44), (1, .62)], {}),
    "Fogli di crema":      ("giorno", [(0, .10), (.70, .18), (.80, .28), (.90, .38), (1, .54)], {}),
    "Geometrico chiaro":   ("giorno", [(0, .13), (.28, .17), (.40, .47), (.70, .63), (.80, .73), (.87, .60), (.92, .20), (1, .33)], {}),
    "Lago all alba":       ("giorno", [(0, .07), (.30, .14), (.60, .28), (.80, .38), (.93, .50)], {"astro": .965, "cielo": True}),
    "Caffe e latte":       ("notte", _GIORNO, {}),
    "Curva di luce":       ("notte", [(0, .80), (.18, .88), (.30, .92), (.60, .98), (1, 1)], {}),
    "Eclissi":             ("notte", [(0, .70), (.13, .80), (.18, .90), (.30, .93), (.60, .98), (1, 1)], {}),
    "Geometrico scuro":    ("notte", [(0, .90), (.22, .94), (.30, .88), (.47, .64), (.65, .71), (.80, .79), (1, .92)], {}),
    "Moka notturna":       ("notte", _GIORNO, {}),
    "Notte di luna":       ("notte", [(0, .40), (.12, .52), (.17, .78), (.26, .82), (.45, .87), (.80, .97), (1, 1)], {}),
}


# ------------------------------------------------------------------ colore
def _lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _gamma(c):
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def _cbrt(x):
    return math.copysign(abs(x) ** (1 / 3), x)


def in_oklch(r, g, b):
    r, g, b = _lin(r), _lin(g), _lin(b)
    l = _cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b)
    m = _cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b)
    s = _cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b)
    L = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s
    A = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s
    B = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s
    return L, math.hypot(A, B), math.degrees(math.atan2(B, A)) % 360


def _rgb_lin(L, C, h):
    a, b = C * math.cos(math.radians(h)), C * math.sin(math.radians(h))
    l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return (4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
            -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
            -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s)


def in_rgb(L, C, h):
    """OKLCh -> sRGB 0..1; se il colore non esiste sullo schermo cala la saturazione, non la luce."""
    v = _rgb_lin(L, C, h)
    if min(v) < -0.0005 or max(v) > 1.0005:
        lo, hi = 0.0, C
        for _ in range(9):
            mid = (lo + hi) / 2
            v = _rgb_lin(L, mid, h)
            if min(v) < -0.0005 or max(v) > 1.0005:
                hi = mid
            else:
                lo = mid
        v = _rgb_lin(L, lo, h)
    return tuple(min(1.0, max(0.0, _gamma(max(0.0, x)))) for x in v)


def differenza(h, base):
    return (h - base + 180) % 360 - 180


def _curva(L, punti):
    for (x0, y0), (x1, y1) in zip(punti, punti[1:]):
        if L <= x1:
            return y0 + (y1 - y0) * (L - x0) / (x1 - x0)
    return punti[-1][1]


def trasforma(L, C, h, dominante, tinta, forza=1.0, curva=None, astro=None, notte=False):
    """Un colore nella tinta e nella luce nuove. curva=None: la luce resta quella dell'originale."""
    if tinta is not None:
        h = (tinta + STRETTA * differenza(h, dominante)) % 360
        C *= forza
    if curva:
        prima = L
        L = _curva(L, curva)
        if notte:
            C *= 0.90 + 0.80 * prima ** 3                 # scuri sobri, luci che non diventano grigie
            if tinta is None and 180 < h < 340:           # i colori freddi vanno verso il blu notte, i bruni restano caldi
                h += 0.40 * differenza(280, h)
            elif tinta is None and 55 < h < 150:          # le creme scurite sembrerebbero verde oliva: vanno verso il caffe'
                h -= 0.6 * (h - 55) if h < 95 else 24 * (150 - h) / 55
        else:
            C *= 1.20
        if astro:                                         # il sole resta acceso: diventa luna
            x = min(1.0, max(0.0, (prima - astro + .02) / .02))
            x = x * x * (3 - 2 * x)
            L, C = L + (0.95 - L) * x, C * (1 - 0.6 * x)
    return L, C, h


# ------------------------------------------------------------------ immagini
def dominante(img):
    """Tinta media pesata sulla saturazione (0-360)."""
    out = subprocess.run(["magick", img + "[0]", "-resize", "48x48!", "-depth", "8", "rgb:-"],
                         capture_output=True, check=True).stdout
    x = y = 0.0
    for i in range(0, len(out) - 2, 3):
        _, C, h = in_oklch(out[i] / 255, out[i + 1] / 255, out[i + 2] / 255)
        x += C * math.cos(math.radians(h)); y += C * math.sin(math.radians(h))
    return math.degrees(math.atan2(y, x)) % 360


def tabella(dest, dom, tinta, forza, curva=None, astro=None, notte=False):
    """Tabella di colori (HALD) a 16 bit, applicata da ImageMagick all'immagine intera."""
    n = LIVELLO * LIVELLO
    dati = bytearray()
    for b in range(n):
        for g in range(n):
            for r in range(n):
                v = in_rgb(*trasforma(*in_oklch(r / (n - 1), g / (n - 1), b / (n - 1)), dom, tinta, forza, curva, astro, notte))
                for c in v:
                    dati += int(round(c * 65535)).to_bytes(2, "big")
    lato = LIVELLO ** 3
    with open(dest, "wb") as fh:
        fh.write(b"P6\n%d %d\n65535\n" % (lato, lato) + dati)


def sorgente(nome, formato="normale", cartella=ORIGINALI):
    coda = "" if formato == "normale" else " (%s)" % formato
    for est in (".png", ".jpg"):
        p = os.path.join(cartella, "Mocha OS - %s%s%s" % (nome, coda, est))
        if os.path.isfile(p):
            return p
    return ""


def sfondi(cartella=ORIGINALI):
    """Nomi degli sfondi che hanno tutti e tre i formati."""
    nomi = set()
    for f in os.listdir(cartella):
        m = re.fullmatch(r"Mocha OS - ([^()]+?)\.(?:png|jpg)", f)
        if m and all(sorgente(m.group(1), x, cartella) for x in FORMATI):
            nomi.add(m.group(1))
    return sorted(nomi)


def momento_originale(nome):
    return LUCI[nome][0] if nome in LUCI else ""


def _cielo(src, larghezza=480):
    """Per ogni colonna, dove finisce il cielo (0..1): la prima dentellatura netta scendendo dall'alto."""
    w = larghezza
    h = int(subprocess.run(["magick", src + "[0]", "-resize", "%dx" % w, "-format", "%h", "info:"],
                           capture_output=True, text=True, check=True).stdout)
    px = subprocess.run(["magick", src + "[0]", "-resize", "%dx%d!" % (w, h), "-blur", "0x1.2", "-depth", "8", "rgb:-"],
                        capture_output=True, check=True).stdout
    fine = []
    for x in range(w):
        y = 6
        while y < h * .6:
            i, j = 3 * (y * w + x), 3 * ((y - 3) * w + x)
            if max(abs(px[i + k] - px[j + k]) for k in range(3)) > 9:
                break
            y += 1
        fine.append(y / h)
    return [min(fine[max(0, i - 3):i + 4]) for i in range(w)]


def stelle(file, src):
    """Stelle piccole nel cielo, sempre le stesse a parita' di sfondo, piu' rade verso l'orizzonte."""
    import random
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtCore import QPointF, Qt
    from PySide6.QtGui import QColor, QImage, QPainter
    img, fine, caso = QImage(file), _cielo(src), random.Random(os.path.basename(src))
    w, h = img.width(), img.height()
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    lato = min(w, h) / 2160
    for _ in range(int(260 * w / h)):
        x, y = caso.random(), caso.random() * .55
        limite = fine[min(len(fine) - 1, int(x * len(fine)))] - .03
        r, luce = caso.choice((1.3, 1.6, 2.0, 2.8)), caso.uniform(.25, .85)
        if y < limite and caso.random() > y / .62:
            p.setBrush(QColor(255, 255, 255, int(255 * luce * (1 - y / .75))))
            p.drawEllipse(QPointF(x * w, y * h), max(.6, r * lato), max(.6, r * lato))
    p.end()
    if not img.save(file, "JPG", 94):
        raise OSError(trad("non riesco a scrivere ") + file)


def pubblica(tmp, dst):
    """Mette `tmp` al suo posto, ma se intanto l'ha fatto un altro resta il suo: due preparazioni insieme (temi.py applica
    e scorta) devono vedere lo stesso file, perche' dalla sua data dipende il nome dei pezzi per i monitor (walls.py)."""
    try:
        os.link(tmp, dst)
    except FileExistsError:
        pass
    except OSError:                                       # un disco senza collegamenti
        os.replace(tmp, dst)


def crea(nome, colore="originale", momento="", formato="normale", cartella=ORIGINALI, uscita=USCITA, misura=None):
    """File dello sfondo nella colorazione e nel momento chiesti ("" = quello dell'originale).
    Quando coincide con l'originale non si copia niente: si usa il file com'e'."""
    if colore not in COLORI or formato not in FORMATI or momento not in ("", "giorno", "notte"):
        raise ValueError(trad("colorazione, momento o formato sconosciuto: %s, %s, %s") % (colore, momento, formato))
    src = sorgente(nome, formato, cartella)
    if not src:
        raise FileNotFoundError(trad("sfondo non trovato: %s (%s)") % (nome, formato))
    _, tinta, forza = COLORI[colore]
    suo, curva, extra = LUCI.get(nome, ("", None, {}))
    cambia = bool(momento and suo and momento != suo)
    if tinta is None and not cambia and not misura:
        return src
    st = os.stat(src)
    chiave = hashlib.sha1(("%d|%s|%d|%d|%s|%s" % (VERSIONE, src, st.st_mtime_ns, st.st_size, misura, COLORI[colore] + LUCI.get(nome, ())))
                          .encode()).hexdigest()[:8]
    dst = os.path.join(uscita, "%s - %s%s%s %s.jpg" % (nome, colore, " " + momento if cambia else "",
                                                       "" if formato == "normale" else " (%s)" % formato, chiave))
    if os.path.exists(dst):
        return dst
    os.makedirs(uscita, exist_ok=True)
    tab, tmp = dst + ".%d.ppm" % os.getpid(), dst + ".%d.tmp.jpg" % os.getpid()
    try:
        cmd = ["magick", src + "[0]"] + (["-resize", misura] if misura else [])
        if tinta is not None or cambia:
            # la dominante si legge sempre dal formato normale: i tre formati devono uscire uguali
            tabella(tab, dominante(sorgente(nome, "normale", cartella)), tinta, forza,
                    curva if cambia else None, extra.get("astro") if cambia else None, momento == "notte")
            cmd += [tab, "-hald-clut"]
        subprocess.run(cmd + ["-sampling-factor", "4:4:4", "-quality", "94", tmp], check=True, capture_output=True)
        if cambia and extra.get("cielo") and momento == "notte":
            stelle(tmp, src)
        pubblica(tmp, dst)
    finally:
        for f in (tab, tmp):
            if os.path.exists(f):
                os.remove(f)
    return dst


def main(a):
    if a[:1] == ["elenco"]:
        print(trad("Sfondi: ") + ", ".join(sfondi()))
        print(trad("Colorazioni: ") + ", ".join(COLORI))
        return 0
    if a[:1] == ["crea"] and len(a) >= 3:
        formato = next((x for x in a[3:] if x in FORMATI), "normale")
        try:
            print(crea(a[1], a[2], next((x for x in a[3:] if x in ("giorno", "notte")), ""), formato,
                       uscita=next((x for x in a[3:] if x.startswith("/")), USCITA)))
        except (ValueError, OSError, subprocess.CalledProcessError) as e:
            print(trad("Non riesco a creare lo sfondo: %s") % e, file=sys.stderr)
            return 1
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
