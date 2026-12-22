#!/usr/bin/env python3
"""Icone delle app tutte nello stesso stile (Mocha Studio › Icone).

Per ogni app installata (.desktop) prende la sua icona e la ridisegna su una tessera con la forma
scelta: squircle, cerchio, quadrato arrotondato (raggio a piacere) o originale.
  - icone che riempiono già tutto il quadrato (la maggior parte delle app moderne): ritagliate nella forma;
  - icone "staccate" (un simbolo senza fondo, tipiche dei programmi senza un'icona adatta a Mocha OS):
    il simbolo va al centro di una tessera colorata (scura, nel colore d'accento, chiara o dal colore dell'icona).
Le tessere finiscono nel tema MochaAccent (apps/<misura>), quindi valgono in menu, dock, Hover e finestre.

Con «adatta: mancanti» (predefinito) si toccano solo le app senza un'icona fatta apposta: quelle senza icona,
quelle con un simbolo staccato o un logo largo (es. Flow). Steam, lo Store e le icone del tema restano come sono.

  shapes.py [#accento]     rigenera con le scelte di ~/.config/mochaglass/icone.json
  shapes.py prova NOME     disegna una sola icona in /tmp (per controllare l'aspetto)
"""
import configparser
import glob
import json
import os
import re
import shutil
import sys

HOME = os.path.expanduser("~")
CONF = os.path.join(HOME, ".config/mochaglass/icone.json")
THEME = os.path.join(HOME, ".local/share/icons/MochaAccent")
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


def app_icons():
    """Nomi delle icone delle app visibili nel menu."""
    names = {}
    for d in APP_DIRS:
        for p in glob.glob(os.path.join(d, "**/*.desktop"), recursive=True):
            cp = configparser.ConfigParser(interpolation=None, strict=False)
            try:
                cp.read(p, encoding="utf-8")
                e = cp["Desktop Entry"]
            except (configparser.Error, KeyError, UnicodeDecodeError):
                continue
            if e.get("NoDisplay", "false").lower() == "true" or e.get("Hidden", "false").lower() == "true":
                continue
            icon = e.get("Icon", "").strip()
            if icon and "/" not in icon and re.match(r"^[\w.+-]+$", icon):
                names.setdefault(icon, e.get("Name", icon))
    return dict(sorted(names.items()))


def base_theme():
    try:
        return open(os.path.join(HOME, ".local/share/mochaglass-accent/icon-base")).read().strip() or "Colloid-Dark"
    except OSError:
        return "Colloid-Dark"


def themed(name, base):
    """L'icona e' gia' disegnata dal tema base (stile coerente)?"""
    for root in (os.path.join(HOME, ".local/share/icons", base), os.path.join("/usr/share/icons", base)):
        # in qualsiasi cartella del tema (anche azioni/stato: "audio-volume-high" non va mai ridisegnata)
        if glob.glob(os.path.join(root, "*", "*", name + ".svg")) or glob.glob(os.path.join(root, "*", "*", name + ".png")) \
                or glob.glob(os.path.join(root, "*", "*", "*", name + ".svg")):
            return True
    return False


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


def biggest_raster(name):
    """Il PNG piu' grande dell'icona (hicolor, pixmaps, flatpak): Qt a volte prende quello da 128 e lo sgrana."""
    best, bw = None, 0
    roots = ["/usr/share/icons/hicolor", os.path.join(HOME, ".local/share/icons/hicolor"),
             "/var/lib/flatpak/exports/share/icons/hicolor", os.path.join(HOME, ".local/share/flatpak/exports/share/icons/hicolor")]
    files = [f for r in roots for f in glob.glob(os.path.join(r, "*", "apps", name + ".png"))]
    files += glob.glob("/usr/share/pixmaps/" + name + ".png")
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


def render(icon, size, c, acc):
    from PySide6.QtGui import QImage, QPainter, QColor, QPen, QLinearGradient
    from PySide6.QtCore import Qt, QRectF
    src = icon.pixmap(size, size).toImage().convertToFormat(QImage.Format_ARGB32)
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


def save_tile(img, name):
    """Salva la tessera come SVG con l'immagine dentro (in base64)."""
    import base64
    from PySide6.QtCore import QBuffer, QByteArray, QIODevice
    ba = QByteArray()
    buf = QBuffer(ba)
    buf.open(QIODevice.WriteOnly)
    img.save(buf, "PNG")
    d = os.path.join(THEME, TILE_DIR)
    os.makedirs(d, exist_ok=True)
    n = img.width()
    with open(os.path.join(d, name + ".svg"), "w") as f:
        f.write('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                'width="%d" height="%d" viewBox="0 0 %d %d"><image width="%d" height="%d" xlink:href="data:image/png;base64,%s"/></svg>'
                % (n, n, n, n, n, n, base64.b64encode(bytes(ba)).decode()))


def generate(acc=None):
    c = conf()
    acc = acc or accent()
    base = base_theme()
    # via le tessere della volta prima
    for old in glob.glob(os.path.join(THEME, "apps", "mocha*")):
        shutil.rmtree(old, ignore_errors=True)
    if not os.path.isdir(THEME):
        return 0
    app = qt()  # noqa: F841
    from PySide6.QtGui import QIcon, QImage
    made = 0
    for name, label in app_icons().items():
        if QIcon.fromTheme(name).isNull() and not any(os.path.exists("/usr/share/pixmaps/" + name + e) for e in (".png", ".svg", ".xpm")):
            # nessuna icona da nessuna parte: l'iniziale del nome (anche con la forma "originale")
            save_tile(letter(label, 256, c, acc), name)
            made += 1
            continue
        own = name.startswith("mochaglass") or themed(name, base)   # icone del tema e di Mocha: gia' nello stile
        if c["adatta"] != "tutte" and own:
            continue
        icon = QIcon.fromTheme(name)
        if icon.isNull():
            for ext in (".png", ".svg", ".xpm"):
                if os.path.exists("/usr/share/pixmaps/" + name + ext):
                    icon = QIcon("/usr/share/pixmaps/" + name + ext)
                    break
        if icon.isNull():
            continue
        big, bw_ = biggest_raster(name)
        if big and bw_ > 128 and not glob.glob("/usr/share/icons/hicolor/scalable/apps/" + name + ".svg"):
            icon = QIcon(big)
        src = icon.pixmap(256, 256).toImage().convertToFormat(QImage.Format_ARGB32)
        ok = fits(src)
        if ok and (c["adatta"] != "tutte" or c["forma"] == "originale"):
            continue                    # icona dedicata (Steam, Store...): resta com'e'
        # da adattare: se la forma scelta e' "originale" le icone che non stanno nello stile vanno comunque su squircle
        cc = dict(c, forma="squircle") if c["forma"] == "originale" else c
        img = render(icon, 256, cc, acc)
        if img is not None:
            save_tile(img, name)
            made += 1
            print("  adattata:", name, "(%s)" % label)
    write_index(made > 0)
    print("icone ridisegnate:", made)
    return made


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


def refresh():
    import subprocess
    subprocess.run(["dbus-send", "--session", "--type=signal", "/KIconLoader", "org.kde.KIconLoader.iconChanged", "int32:0"],
                   capture_output=True)
    subprocess.run(["kbuildsycoca6"], capture_output=True)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "prova" and len(a) > 1:
        qt()
        from PySide6.QtGui import QIcon
        img = render(QIcon.fromTheme(a[1]), 256, conf(), accent())
        if img is None:
            sys.exit("icona non trovata: " + a[1])
        img.save("/tmp/mocha-icona-%s.png" % a[1])
        print("/tmp/mocha-icona-%s.png" % a[1])
    else:
        generate(a[0] if a and a[0].startswith("#") else None)
        refresh()
