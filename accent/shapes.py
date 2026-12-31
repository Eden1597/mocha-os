#!/usr/bin/env python3
"""Icone delle app tutte nello stesso stile (Mocha Studio › Icone).

Per ogni app installata (.desktop) prende la sua icona e la ridisegna su una tessera con la forma
scelta: una di quelle di forme.py (dieci) o originale.
  - icone che riempiono già tutto il quadrato (la maggior parte delle app moderne): ritagliate nella forma;
  - icone "staccate" (un simbolo senza fondo, tipiche dei programmi senza un'icona adatta a Mocha OS):
    il simbolo va al centro di una tessera colorata (scura, nel colore d'accento, chiara o dal colore dell'icona).
Con «adatta: tutte» il colore di ogni icona riempie la tessera (metodo di forme.py), anche per gli strumenti
di Mocha OS. Quando la forma cambia, FORMA dice al dock da quale forma a quale passare e a che ora:
il dock anima il passaggio con le tessere intere in PIENE, e sotto le icone vengono sostituite.
Le tessere finiscono nel tema MochaAccent (apps/<misura>), quindi valgono in menu, dock, Hover e finestre.

Con «adatta: mancanti» (predefinito) si toccano solo le app senza un'icona fatta apposta: quelle senza icona,
quelle con un simbolo staccato o un logo largo (es. Flow). Steam, lo Store e le icone del tema restano come sono.

  shapes.py [#accento]     rigenera con le scelte di ~/.config/mochaglass/icone.json
  shapes.py scalda FORMA RAGGIO   prepara le tessere di tutte le app, senza cambiare niente (temi.py, prima del cambio)
  shapes.py prova NOME     disegna una sola icona in /tmp (per controllare l'aspetto)
"""
import contextlib
import fcntl
import functools
import glob
import hashlib
import json
import os
import re
import shutil
import sys
import time
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import forme  # noqa: E402

HOME = os.path.expanduser("~")
CONF = os.path.join(HOME, ".config/mochaglass/icone.json")
THEME = os.path.join(HOME, ".local/share/icons/MochaAccent")
CACHE = os.path.join(HOME, ".cache/mochaglass-accent")
FORMA = os.path.join(CACHE, "forma.json")
PIENE = os.path.join(CACHE, "piene")
TESSERE = os.path.join(CACHE, "tessere")       # tessere gia' disegnate: dipendono da icona e forma, non dall'accento
SEGNO = os.path.join(CACHE, "icone.segno")    # con che cosa sono state fatte quelle in uso
VERSIONE = 2                    # da alzare se cambia il disegno in forme.tessera
ANTICIPO = 1.7                  # secondi: il dock legge FORMA ogni secondo, poi tutti partono insieme
TILE_DIR = "apps/mocha"     # tessere 256 px dentro SVG: KDE sceglie gli SVG prima dei PNG di qualsiasi tema
DEFAULTS = {"forma": "squircle", "raggio": 24, "adatta": "mancanti"}
APP_DIRS = ["/usr/share/applications", os.path.join(HOME, ".local/share/applications"),
            "/var/lib/flatpak/exports/share/applications", os.path.join(HOME, ".local/share/flatpak/exports/share/applications")]


def conf():
    try:
        with open(CONF) as f:
            c = json.load(f)
    except (OSError, ValueError):
        c = {}
    return dict(DEFAULTS, **c)


def accent():
    for n in ("live", "current"):
        try:
            v = open(os.path.join(HOME, ".local/share/mochaglass-accent", n)).read().strip()
            if re.match(r"^#[0-9a-fA-F]{6}$", v):
                return v
        except OSError:
            pass
    return "#b4befe"


@functools.lru_cache(maxsize=None)
def _voce(p):
    """Il gruppo [Desktop Entry] di un file .desktop (configparser ci metteva dieci volte tanto). None se manca."""
    e = None
    try:
        with open(p, encoding="utf-8") as f:
            for riga in f:
                riga = riga.strip()
                if riga.startswith("["):
                    if e is not None:
                        break
                    if riga == "[Desktop Entry]":
                        e = {}
                elif e is not None and "=" in riga and riga[0] not in "#;":
                    k, v = riga.split("=", 1)
                    e[k.rstrip()] = v.lstrip()
    except (OSError, UnicodeDecodeError):
        return None
    return e


def app_icons(ids=None):
    """Nomi delle icone delle app visibili nel menu. In `ids` (se dato) mette icona -> nomi dei file .desktop."""
    names = {}
    for d in APP_DIRS:
        for p in glob.glob(os.path.join(d, "**/*.desktop"), recursive=True):
            e = _voce(p)
            if e is None or e.get("NoDisplay", "false").lower() == "true" or e.get("Hidden", "false").lower() == "true":
                continue
            icon = e.get("Icon", "").strip()
            if icon and "/" not in icon and re.match(r"^[\w.+-]+$", icon):
                names.setdefault(icon, e.get("Name", icon))
                if ids is not None:
                    ids.setdefault(icon, set()).add(os.path.relpath(p, d).replace("/", "-")[:-8])
    return dict(sorted(names.items()))


def base_theme():
    try:
        return open(os.path.join(HOME, ".local/share/mochaglass-accent/icon-base")).read().strip() or "Colloid-Dark"
    except OSError:
        return "Colloid-Dark"


@functools.lru_cache(maxsize=4)
def _nomi_tema(base):
    """Nomi di tutte le icone del tema base, in una sola lettura (prima si rileggeva tutto per ogni app)."""
    nomi = set()

    def guarda(d, livello):                               # icone nelle cartelle di secondo e terzo livello
        try:
            voci = list(os.scandir(d))
        except OSError:
            return
        for v in voci:
            if v.name.endswith((".svg", ".png")):
                if livello == 2 or livello == 3 and v.name.endswith(".svg"):
                    nomi.add(v.name[:-4])
            elif livello < 3 and not v.name.startswith(".") and v.is_dir():
                guarda(v.path, livello + 1)
    for root in (os.path.join(HOME, ".local/share/icons", base), os.path.join("/usr/share/icons", base)):
        guarda(root, 0)
    return frozenset(nomi)


def themed(name, base):
    """L'icona e' gia' disegnata dal tema base (stile coerente)?
    In qualsiasi cartella del tema (anche azioni/stato: "audio-volume-high" non va mai ridisegnata)."""
    return name in _nomi_tema(base)


# ------------------------------------------------------------------ disegno (Qt, senza finestre)
def qt():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtGui import QGuiApplication, QIcon
    app = QGuiApplication.instance() or QGuiApplication(["shapes"])
    # si cerca nel tema base (non in MochaAccent: si leggerebbero le tessere fatte la volta prima)
    paths = QIcon.themeSearchPaths()
    for extra in (os.path.join(HOME, ".local/share/icons"), "/usr/share/icons", "/usr/share/pixmaps",
                  os.path.join(HOME, ".local/share/flatpak/exports/share/icons"), "/var/lib/flatpak/exports/share/icons"):
        if extra not in paths:
            paths.append(extra)
    QIcon.setThemeSearchPaths(paths)
    QIcon.setFallbackSearchPaths(["/usr/share/pixmaps"])
    QIcon.setThemeName(base_theme())
    QIcon.setFallbackThemeName("hicolor")
    return app


def shape_path(size, c):
    from PySide6.QtGui import QPainterPath
    from PySide6.QtCore import QRectF
    import math
    p = QPainterPath()
    m = size * 0.04                     # margine: le tessere non toccano il bordo
    r = QRectF(m, m, size - 2 * m, size - 2 * m)
    f = c["forma"]
    if f in forme.FORME and f not in ("squircle", "quadrato", "cerchio"):
        return forme.percorso(f, size, float(c["raggio"]))
    if f == "cerchio":
        p.addEllipse(r)
    elif f == "squircle":               # superellisse (n=5): la forma "morbida" dei telefoni
        cx, cy, a = r.center().x(), r.center().y(), r.width() / 2
        n = 5.0
        for i in range(0, 361):
            t = math.radians(i)
            ct, st = math.cos(t), math.sin(t)
            x = cx + a * (abs(ct) ** (2 / n)) * (1 if ct >= 0 else -1)
            y = cy + a * (abs(st) ** (2 / n)) * (1 if st >= 0 else -1)
            p.moveTo(x, y) if i == 0 else p.lineTo(x, y)
        p.closeSubpath()
    else:                               # quadrato con angoli arrotondati (raggio in % del lato)
        rad = r.width() * max(0, min(50, float(c["raggio"]))) / 100
        p.addRoundedRect(r, rad, rad)
    return p


def coverage(img):
    """Quanto l'icona riempie il suo quadrato (0..1), guardando l'opacita'."""
    w, h = img.width(), img.height()
    step = max(1, w // 32)
    tot = full = 0
    for y in range(0, h, step):
        for x in range(0, w, step):
            tot += 1
            if (img.pixel(x, y) >> 24) & 0xFF > 200:
                full += 1
    return full / max(1, tot)


def opaque_rect(img):
    from PySide6.QtCore import QRect
    w, h = img.width(), img.height()
    x0, y0, x1, y1 = w, h, -1, -1
    for y in range(h):
        for x in range(0, w, 2):
            if (img.pixel(x, y) >> 24) & 0xFF > 24:
                x0, x1, y0, y1 = min(x0, x), max(x1, x), min(y0, y), max(y1, y)
    return QRect(0, 0, w, h) if x1 < 0 else QRect(x0, y0, x1 - x0 + 2, y1 - y0 + 1)


def fits(img):
    """Un'icona "fatta apposta": riempie un quadrato (tessera, cerchio o squircle) senza essere un simbolo staccato
    o un rettangolo largo (come il logo di Flow)."""
    w, h = img.width(), img.height()
    step = max(1, w // 64)
    xs, ys = [], []
    for y in range(0, h, step):
        for x in range(0, w, step):
            if (img.pixel(x, y) >> 24) & 0xFF > 60:
                xs.append(x); ys.append(y)
    if not xs:
        return False
    bw, bh = max(xs) - min(xs) + step, max(ys) - min(ys) + step
    square = 0.85 <= bw / max(1, bh) <= 1.18
    big = min(bw, bh) >= 0.78 * w
    return square and big and coverage(img) >= 0.55


def opaque_count(img):
    step = max(1, img.width() // 64)
    return sum(1 for y in range(0, img.height(), step) for x in range(0, img.width(), step)
               if (img.pixel(x, y) >> 24) & 0xFF >= 220)


@functools.lru_cache(maxsize=1)
def _png_hicolor():
    """nome -> PNG di hicolor e pixmaps, in una sola lettura."""
    out = {}
    roots = ["/usr/share/icons/hicolor", os.path.join(HOME, ".local/share/icons/hicolor"),
             "/var/lib/flatpak/exports/share/icons/hicolor", os.path.join(HOME, ".local/share/flatpak/exports/share/icons/hicolor")]
    for f in [f for r in roots for f in glob.glob(os.path.join(r, "*", "apps", "*.png"))] + glob.glob("/usr/share/pixmaps/*.png"):
        out.setdefault(os.path.basename(f)[:-4], []).append(f)
    return out


def biggest_raster(name):
    """Il PNG piu' grande dell'icona (hicolor, pixmaps, flatpak): Qt a volte prende quello da 128 e lo sgrana."""
    best, bw = None, 0
    files = _png_hicolor().get(name, [])
    for f in files:
        try:
            from PySide6.QtGui import QImageReader
            w = QImageReader(f).size().width()
        except Exception:
            continue
        if w > bw:
            best, bw = f, w
    return best, bw


def body_color(img):
    """Il colore che occupa piu' spazio nell'icona (il suo "corpo") e quanta parte occupa (0..1)."""
    from PySide6.QtGui import QColor
    buckets, opaque = {}, 0
    step = max(1, img.width() // 64)
    for y in range(0, img.height(), step):
        for x in range(0, img.width(), step):
            c = QColor.fromRgba(img.pixel(x, y))
            if c.alpha() < 220:
                continue
            opaque += 1
            k = (c.red() // 24, c.green() // 24, c.blue() // 24)
            b = buckets.setdefault(k, [0, 0, 0, 0])
            b[0] += 1; b[1] += c.red(); b[2] += c.green(); b[3] += c.blue()
    if not buckets:
        return QColor("#45475a"), 0.0
    n, r, g, bl = max(buckets.values(), key=lambda v: v[0])
    return QColor(r // n, g // n, bl // n), n / max(1, opaque)


def dominant(img):
    """Colore medio delle parti opache e sature (per lo sfondo «colore dell'icona»)."""
    from PySide6.QtGui import QColor
    r = g = b = n = 0
    step = max(1, img.width() // 24)
    for y in range(0, img.height(), step):
        for x in range(0, img.width(), step):
            c = QColor.fromRgba(img.pixel(x, y))
            if c.alpha() > 180 and c.hsvSaturation() > 60:
                r += c.red(); g += c.green(); b += c.blue(); n += 1
    return QColor(r // n, g // n, b // n) if n else QColor("#45475a")


def letter(name, size, c, acc):
    """Tessera con l'iniziale, per le app che non hanno nessuna icona."""
    from PySide6.QtGui import QImage, QPainter, QColor, QFont, QPen
    from PySide6.QtCore import Qt, QRectF
    out = QImage(size, size, QImage.Format_ARGB32_Premultiplied)
    out.fill(Qt.transparent)
    p = QPainter(out)
    p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
    path = shape_path(size, dict(c, forma="squircle") if c["forma"] == "originale" else c)
    p.fillPath(path, QColor(acc))       # tessera piena nel colore d'accento, iniziale scura
    f = QFont("Inter Display"); f.setPixelSize(int(size * 0.5)); f.setWeight(QFont.Bold)
    p.setFont(f)
    p.setPen(QColor("#11111b"))
    ch = next((x for x in name if x.isalnum()), "?").upper()
    p.drawText(QRectF(0, 0, size, size), Qt.AlignCenter, ch)
    p.end()
    return out


def render(src, size, c, acc):
    from PySide6.QtGui import QImage, QPainter, QColor, QPen, QLinearGradient
    from PySide6.QtCore import Qt, QRectF
    out = QImage(size, size, QImage.Format_ARGB32_Premultiplied)
    out.fill(Qt.transparent)
    p = QPainter(out)
    p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
    path = shape_path(size, c)
    cov = coverage(src)
    if cov < 0.02:                      # icona vuota a questa misura: niente tessera
        p.end()
        return None
    full = cov > 0.72
    p.setClipPath(path)
    if full:                            # icona gia' "a tessera": si ritaglia nella forma
        z = size * 0.06                 # un filo di zoom: gli angoli dell'icona originale restano fuori dalla forma
        p.drawImage(QRectF(-z, -z, size + 2 * z, size + 2 * z), src)
    else:
        body, share = body_color(src)
        box = opaque_rect(src)          # solo la parte disegnata: un logo largo (Flow) non resta minuscolo
        bw, bh = box.width(), box.height()
        filled = share * opaque_count(src) / max(1.0, (bw / 1.0) * bh / (max(1, src.width() // 64) ** 2))
        if share >= 0.30 and filled >= 0.6:     # un corpo vero (non un simbolo tutto di un colore, come la «A» di ArtCraft)
            # l'icona ha un "corpo" di un colore (il rettangolo rosso di Flow): quel colore diventa la tessera,
            # e il disegno si allarga finche' il corpo si fonde con lei
            p.fillPath(path, body)
            k = size * 0.98 / max(bw, bh)
        else:
            # simbolo senza corpo (stella di Gemini): tessera chiara, come le icone delle app sui telefoni
            p.fillPath(path, QColor("#f4f4f7"))
            k = size * 0.64 / max(bw, bh)
        tw, th = bw * k, bh * k
        p.drawImage(QRectF((size - tw) / 2, (size - th) / 2, tw, th), src, QRectF(box))
    p.setClipping(False)
    p.end()
    return out


def save_tile(img, name, dest=None):
    """Salva la tessera come SVG con l'immagine dentro (in base64)."""
    import base64
    from PySide6.QtCore import QBuffer, QByteArray, QIODevice
    ba = QByteArray()
    buf = QBuffer(ba)
    buf.open(QIODevice.WriteOnly)
    img.save(buf, "PNG")
    d = dest or os.path.join(THEME, TILE_DIR)
    os.makedirs(d, exist_ok=True)
    n = img.width()
    with open(os.path.join(d, name + ".svg"), "w") as f:
        f.write('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                'width="%d" height="%d" viewBox="0 0 %d %d"><image width="%d" height="%d" xlink:href="data:image/png;base64,%s"/></svg>'
                % (n, n, n, n, n, n, base64.b64encode(bytes(ba)).decode()))


def cambio(prima, c, ora=None):
    """Cosa scrivere in FORMA: {} se la forma non cambia, altrimenti da/a (120 raggi) e l'ora di partenza."""
    a = dict(forma=c["forma"], raggio=c["raggio"], tutte=c["adatta"] == "tutte" and c["forma"] != "originale")
    if not prima or {k: prima.get(k) for k in a} == a:
        return dict(a, avvio=0)                           # prima volta o forma uguale: niente animazione
    if not a["tutte"] and not prima.get("tutte"):
        return dict(a, avvio=0)                           # cambia solo qualche tessera isolata
    v = lambda f, r: [round(x, 4) for x in forme.raggi(f if f in forme.FORME else "squircle", float(r))[::3]]
    return dict(a, avvio=(ora or time.time()) + ANTICIPO, da=v(prima["forma"], prima["raggio"]), verso=v(c["forma"], c["raggio"]),
                primaTutte=bool(prima.get("tutte")))


def scrivi_forma(d):
    os.makedirs(CACHE, exist_ok=True)
    with open(FORMA + ".tmp", "w") as f:
        json.dump(d, f)
    os.replace(FORMA + ".tmp", FORMA)


def leggi_forma():
    try:
        with open(FORMA) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def immagine(name, base):
    """L'icona originale dell'app a 256 px, dalla versione piu' grande che c'e'. None se manca."""
    from PySide6.QtGui import QIcon, QImage
    icon = QIcon.fromTheme(name)
    if icon.isNull():
        for ext in (".png", ".svg", ".xpm"):
            if os.path.exists("/usr/share/pixmaps/" + name + ext):
                icon = QIcon("/usr/share/pixmaps/" + name + ext)
                break
    if icon.isNull():
        return None
    big, bw_ = biggest_raster(name)
    if big and bw_ > 128 and not themed(name, base) and not glob.glob("/usr/share/icons/hicolor/scalable/apps/" + name + ".svg"):
        icon = QIcon(big)
    return icon.pixmap(256, 256).toImage().convertToFormat(QImage.Format_ARGB32)


def tessere(src, forma, raggio):
    """(tessera ritagliata a 256, tessera piena a 160) di un'icona. Ognuna si disegna una volta sola e resta in cache."""
    from PySide6.QtGui import QImage
    img = src.convertToFormat(QImage.Format_ARGB32)
    k = hashlib.sha1(bytes(img.constBits()) + repr((VERSIONE, img.width(), forma, raggio if forma == "quadrato" else 0)).encode()).hexdigest()
    f = [os.path.join(TESSERE, k + "-%s.png" % n) for n in ("256", "160")]
    pronte = [QImage(p) for p in f]
    if not any(p.isNull() for p in pronte):
        for p in f:
            os.utime(p)                                   # in uso: non va buttata
        return pronte
    pronte = [forme.tessera(src, forma, 256, raggio), forme.tessera(src, forma, 160, raggio, False)]
    if pronte[0] is None or pronte[1] is None:
        return None, None
    os.makedirs(TESSERE, exist_ok=True)
    for p, im in zip(f, pronte):
        t = p + ".%d.tmp" % os.getpid()
        if im.save(t, "PNG", 80):
            os.replace(t, p)
    return pronte


def scalda(forma, raggio):
    """Riempie la cache per una forma: poi il cambio vero dura un attimo."""
    if forma not in forme.FORME:
        return
    app = qt()  # noqa: F841
    base = base_theme()
    for name in app_icons():
        src = immagine(name, base)
        if src is not None:
            tessere(src, forma, raggio)
    vecchie = time.time() - 60 * 86400                    # quelle di app disinstallate o di forme non piu' usate
    for f in glob.glob(os.path.join(TESSERE, "*")):
        with contextlib.suppress(OSError):
            if os.path.getmtime(f) < vecchie:
                os.remove(f)


def segno(acc):
    """Tutto quello da cui dipendono le tessere: se non cambia, rifarle sarebbe solo uno scatto per il desktop."""
    d = {}
    app_icons(d)
    cartelle = [os.path.getmtime(x) if os.path.isdir(x) else 0 for x in APP_DIRS]
    return json.dumps([VERSIONE, conf(), acc, base_theme(), cartelle, sorted((k, sorted(v)) for k, v in d.items())])


def salva_piena(img, ids):
    """Tessera non ritagliata, una copia per ogni nome di programma con cui il dock puo' cercarla."""
    if img is None or not ids:
        return
    from PySide6.QtCore import Qt
    d = PIENE + ".nuove"
    os.makedirs(d, exist_ok=True)
    # org.telegram.desktop.desktop: Plasma toglie «.desktop» due volte, e per il dock l'app e' org.telegram
    primo, *altri = sorted(set(ids) | {i[:-8] for i in ids if i.endswith(".desktop")})
    img.scaled(160, 160, Qt.IgnoreAspectRatio, Qt.SmoothTransformation).save(os.path.join(d, primo + ".png"), "PNG", 80)
    for i in altri:
        shutil.copy(os.path.join(d, primo + ".png"), os.path.join(d, i + ".png"))


def mocha_piena(svg):
    from PySide6.QtCore import QByteArray, Qt
    from PySide6.QtGui import QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer
    out = QImage(160, 160, QImage.Format_ARGB32_Premultiplied)
    out.fill(Qt.transparent)
    p = QPainter(out)
    QSvgRenderer(QByteArray(svg.encode())).render(p)
    p.end()
    return out


def generate(acc=None):
    """Rifa' le tessere. Restituisce l'ora in cui il dock fa partire il passaggio (0 = nessuno)."""
    acc = acc or accent()
    fatte_con = segno(acc)                                # letto all'inizio: se intanto cambia qualcosa, il prossimo giro le rifa'
    c = conf()
    base = base_theme()
    if not os.path.isdir(THEME):
        return 0
    app = qt()  # noqa: F841
    import icons
    tutte = c["adatta"] == "tutte" and c["forma"] != "originale"
    raggio = float(c["raggio"])
    nuove, made, ids = os.path.join(THEME, "apps", "mocha.nuove"), 0, {}
    for d in (nuove, PIENE + ".nuove"):
        shutil.rmtree(d, ignore_errors=True)
    nostre = icons.app_icons(acc, c["forma"] if tutte else "", raggio)      # gli strumenti di Mocha OS: vettoriali
    for name, label in app_icons(ids).items():
        if name in nostre:
            if tutte:
                salva_piena(mocha_piena(forme.mocha_svg(nostre[name], acc, c["forma"], raggio, piena=True)), ids.get(name))
            continue
        src = immagine(name, base)
        if src is None:
            # nessuna icona da nessuna parte: l'iniziale del nome (anche con la forma "originale")
            img = letter(label, 256, c, acc)
            if tutte:
                salva_piena(forme.tessera(img, c["forma"], 256, raggio, False), ids.get(name))
            save_tile(img, name, nuove)
            made += 1
            continue
        if tutte:
            img, piena = tessere(src, c["forma"], raggio)
            if img is None:
                continue
            salva_piena(piena, ids.get(name))
        else:
            if name.startswith("mochaglass") or themed(name, base) or fits(src):
                continue                # icone del tema, di Mocha e dedicate (Steam, Store…): restano come sono
            # se la forma scelta e' "originale" le icone che non stanno nello stile vanno comunque su squircle
            img = render(src, 256, dict(c, forma="squircle") if c["forma"] == "originale" else c, acc)
            if img is None:
                continue
        save_tile(img, name, nuove)
        made += 1
    # tutto pronto: si sostituisce in un colpo, cosi' nessuno trova la cartella a meta'
    for old in glob.glob(os.path.join(THEME, "apps", "mocha*")):
        if old != nuove:
            shutil.rmtree(old, ignore_errors=True)
    if made:
        os.rename(nuove, os.path.join(THEME, TILE_DIR))
    write_index(made > 0)
    simboliche(base)
    d = cambio(leggi_forma(), c)
    if os.environ.get("MOCHA_SCENA"):                     # cambia tutto dietro la copertina di temi.py: niente passaggio nel dock
        d = dict(forma=d["forma"], raggio=d["raggio"], tutte=d["tutte"], avvio=0)
    if d["avvio"]:
        shutil.rmtree(PIENE + ".prima", ignore_errors=True)
        if os.path.isdir(PIENE):
            os.rename(PIENE, PIENE + ".prima")
    shutil.rmtree(PIENE, ignore_errors=True)
    if tutte and os.path.isdir(PIENE + ".nuove"):
        os.rename(PIENE + ".nuove", PIENE)
    if d["avvio"]:
        d["avvio"] = time.time() + ANTICIPO
    scrivi_forma(d)
    with open(SEGNO, "w") as f:
        f.write(fatte_con)
    print("icone ridisegnate:", made)
    return d["avvio"]


def _nomi(cartella):
    return {os.path.splitext(f)[0]: os.path.join(d, f) for d, _, ff in os.walk(cartella) for f in ff if f.endswith((".svg", ".png"))}


def simboliche(base, tema=None, radici=(os.path.join(HOME, ".local/share/icons"), "/usr/share/icons")):
    """KDE, prima di passare al tema di base, accorcia il nome dentro il nostro: «preferences-system-power-symbolic» diventa
    «preferences-system», cioè una tessera piena, e nelle sagome si vede un quadratino. Qui si mettono i collegamenti
    alle sagome vere che le tessere coprirebbero."""
    tema = tema or THEME
    dest = os.path.join(tema, "apps", "symbolic")
    if not os.path.isdir(dest):                             # non è nell'index.theme: KDE non ci guarderebbe
        return 0
    nostri, fatte = _nomi(tema), 0
    for radice in radici:
        for nome, file in sorted(_nomi(os.path.join(radice, base)).items()):
            if not nome.endswith("-symbolic") or nome in nostri:
                continue
            corto = nome
            while "-" in corto and corto not in nostri:
                corto = corto.rsplit("-", 1)[0]
            if corto in nostri:
                os.symlink(file, os.path.join(dest, nome + os.path.splitext(file)[1]))
                nostri[nome] = file
                fatte += 1
    return fatte


def write_index(on):
    """Aggiunge (o toglie) la cartella delle tessere nell'index.theme di MochaAccent, prima delle altre."""
    path = os.path.join(THEME, "index.theme")
    try:
        text = open(path).read()
    except OSError:
        return
    text = re.sub(r"\n\[apps/mocha\d*\]\n(?:[^\[\n][^\n]*\n)*", "\n", text)
    m = re.search(r"^Directories=(.*)$", text, re.M)
    if not m:
        return
    dirs = [d for d in m.group(1).split(",") if d and not d.startswith("apps/mocha")]
    if on:
        dirs = [TILE_DIR] + dirs
    text = text[:m.start(1)] + ",".join(dirs) + text[m.end(1):]
    if on:
        text = text.rstrip("\n") + "\n\n[%s]\nSize=256\nMinSize=8\nMaxSize=1024\nContext=Applications\nType=Scalable\n" % TILE_DIR
    with open(path + ".tmp", "w") as f:
        f.write(text if text.endswith("\n") else text + "\n")
    os.replace(path + ".tmp", path)


@contextlib.contextmanager
def un_solo_giro():
    """Cambio d'accento e cambio di forma possono arrivare insieme: uno alla volta."""
    os.makedirs(CACHE, exist_ok=True)
    with open(os.path.join(CACHE, "icone.lock"), "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield


def refresh():
    import subprocess
    subprocess.run(["dbus-send", "--session", "--type=signal", "/KIconLoader", "org.kde.KIconLoader.iconChanged", "int32:0"],
                   capture_output=True)
    subprocess.run(["kbuildsycoca6"], capture_output=True)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "prova" and len(a) > 1:
        qt()
        c, src = conf(), immagine(a[1], base_theme())
        img = None if src is None else forme.tessera(src, c["forma"], 256, float(c["raggio"])) \
            if c["adatta"] == "tutte" and c["forma"] in forme.FORME else render(src, 256, c, accent())
        if img is None:
            sys.exit(trad("icona non trovata: ") + a[1])
        img.save("/tmp/mocha-icona-%s.png" % a[1])
        print("/tmp/mocha-icona-%s.png" % a[1])
    elif a and a[0] == "scalda" and len(a) > 2:
        scalda(a[1], float(a[2]))
    else:
        foglio = os.path.join(HOME, ".local/share/mochaglass-lockscreen/forma.py")
        if os.path.isfile(foglio):    # le icone degli utenti nel blocco schermo hanno la stessa forma
            import subprocess
            subprocess.run([sys.executable, foglio])
        with un_solo_giro():
            acc = a[0] if a and a[0].startswith("#") else accent()
            try:                                # gia' fatte (temi.py e Studio scrivono icone.json, e l'avviso arriva dopo)
                with open(SEGNO) as f:
                    prima, ora = json.load(f), json.loads(segno(acc))
                    if not a:                   # nessun accento chiesto: quello in uso va bene (puo' essere diverso da «live»)
                        prima[2] = ora[2]
                    if prima == ora and os.path.isdir(os.path.join(THEME, TILE_DIR)):
                        sys.exit(0)
            except (OSError, ValueError, IndexError):
                pass
            avvio = generate(acc)
            if avvio:                       # le icone si sostituiscono mentre il dock le copre con il passaggio
                time.sleep(max(0, avvio + 0.25 - time.time()))
            refresh()
