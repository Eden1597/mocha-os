"""Mocha OS — le forme delle icone, tutte descritte allo stesso modo.

Ogni forma e' un elenco di PUNTI raggi: quanto dista il bordo dal centro a ogni angolo (1 = meta' lato).
Con lo stesso numero di punti per tutte, passare da una forma all'altra e' una media fra due elenchi:
e' cosi' che il cambio si anima (`mezza`). Disegni originali, ispirati alle forme di Material.

`tessera` estende a tutte le app il metodo nato per Flow: il colore dell'icona diventa la tessera
e il disegno si fonde con lei, quindi nessun logo viene tagliato dalla forma.
"""
import math
import os
import sys
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

PUNTI = 360
# nome -> (etichetta, quanto spazio prende il disegno di un'icona gia' piena)
FORME = {
    "squircle":     (trad("Morbida"), 1.00),
    "quadrato":     (trad("Quadrato"), 1.00),
    "cerchio":      (trad("Cerchio"), 0.92),
    "biscotto":     (trad("Biscotto"), 0.90),
    "quadrifoglio": (trad("Quadrifoglio"), 0.90),
    "esagono":      (trad("Esagono"), 0.88),
    "foglia":       (trad("Foglia"), 0.94),
    "goccia":       (trad("Goccia"), 0.92),
    "arco":         (trad("Arco"), 0.92),
    "gemma":        (trad("Gemma"), 0.80),
}


def _super(t, n):
    return 1 / (abs(math.cos(t)) ** n + abs(math.sin(t)) ** n) ** (1 / n)


def _angoli(t, raggi):
    """Quadrato con un raggio per angolo (alto-destra, basso-destra, basso-sinistra, alto-sinistra; 0..1)."""
    c, s = math.cos(t), math.sin(t)
    r = raggi[(1 if s >= 0 else 0) if c >= 0 else (2 if s >= 0 else 3)]
    c, s = abs(c), abs(s)
    d = 1 / max(c, s)
    if d * c > 1 - r and d * s > 1 - r:                   # il raggio esce dove l'angolo e' curvo
        b = (1 - r) * (c + s)
        d = b + math.sqrt(max(0.0, b * b - 2 * (1 - r) ** 2 + r * r))
    return d


def _poligono(t, lati, morbido, giro=0.0):
    """Poligono regolare con angoli morbidi (media fra poligono e cerchio, senza spigoli)."""
    passo = 2 * math.pi / lati
    p = 0.0
    for k in range(lati):
        p += max(0.0, math.cos(t - giro - k * passo)) ** morbido
    return p ** (-1 / morbido)


def _raggio(nome, t, raggio):
    if nome == "squircle":
        return _super(t, 5.0)
    if nome == "quadrato":
        return _angoli(t, [2 * raggio / 100] * 4)
    if nome == "cerchio":
        return 1.0
    if nome == "biscotto":
        return 0.945 + 0.055 * math.cos(9 * t + math.pi / 2)
    if nome == "quadrifoglio":                            # quattro cerchi uniti, con le valli arrotondate
        c = 0.44
        k = max(abs(math.cos(t)) + abs(math.sin(t)), 1.0) * c
        d = k + math.sqrt(max(0.0, k * k - 2 * c * c + (1 - c) ** 2))
        valle = min(abs(math.cos(t)), abs(math.sin(t)))
        return d + 0.05 * math.exp(-(valle / 0.10) ** 2)
    if nome == "esagono":
        return _poligono(t, 6, 22)
    if nome == "foglia":
        return _angoli(t, [0.36, 1.0, 0.36, 1.0])
    if nome == "goccia":
        return _angoli(t, [1.0, 0.24, 1.0, 1.0])
    if nome == "arco":
        return _angoli(t, [1.0, 0.36, 0.36, 1.0])
    if nome == "gemma":
        return _super(t, 1.45)
    raise ValueError(trad("forma sconosciuta: %s") % nome)


def raggi(nome, raggio=24):
    """PUNTI raggi della forma, scalati perche' tocchi sempre il bordo del quadrato senza uscirne."""
    v = [_raggio(nome, 2 * math.pi * i / PUNTI, raggio) for i in range(PUNTI)]
    lim = max(r * max(abs(math.cos(2 * math.pi * i / PUNTI)), abs(math.sin(2 * math.pi * i / PUNTI))) for i, r in enumerate(v))
    return [r / lim for r in v]


def mezza(a, b, x):
    """Forma intermedia: x = 0 e' a, x = 1 e' b (oltre 1 per un rimbalzo leggero)."""
    return [p + (q - p) * x for p, q in zip(a, b)]


def punti(v, lato, margine=0.04):
    c, k = lato / 2, lato * (0.5 - margine)
    return [(c + k * r * math.cos(2 * math.pi * i / PUNTI), c + k * r * math.sin(2 * math.pi * i / PUNTI))
            for i, r in enumerate(v)]


def svg(nome, lato=100, raggio=24, margine=0.0):
    return "M" + "L".join("%.2f %.2f" % p for p in punti(raggi(nome, raggio), lato, margine)) + "Z"


# ------------------------------------------------------------------ tessere
def percorso(nome, lato, raggio=24, margine=0.04):
    from PySide6.QtCore import QPointF
    from PySide6.QtGui import QPainterPath, QPolygonF
    p = QPainterPath()
    p.addPolygon(QPolygonF([QPointF(x, y) for x, y in punti(raggi(nome, raggio), lato, margine)]))
    p.closeSubpath()
    return p


def _riquadro(img):
    """Parte davvero disegnata (senza ombre leggere): x, y, larghezza, altezza."""
    w, h = img.width(), img.height()
    xs, ys = [], []
    for y in range(0, h, 2):
        for x in range(0, w, 2):
            if (img.pixel(x, y) >> 24) & 0xFF > 150:
                xs.append(x); ys.append(y)
    if not xs:
        return 0, 0, 0, 0
    return min(xs), min(ys), max(xs) - min(xs) + 2, max(ys) - min(ys) + 2


def _bordo(img, box, n=9):
    """Colori del bordo dell'icona dall'alto in basso (media di sinistra e destra), per prolungarla fuori da se'."""
    from PySide6.QtGui import QColor
    x0, y0, w, h = box
    out = []
    for i in range(n):
        y = int(y0 + h * (0.06 + 0.88 * i / (n - 1)))
        tot = [0, 0, 0, 0]
        for giro in (1, -1):
            x = x0 if giro > 0 else x0 + w - 1
            while x0 <= x < x0 + w and (img.pixel(x, y) >> 24) & 0xFF < 250:
                x += giro
            x += giro * int(w * 0.035)                    # oltre il filo di bordo e la sfumatura
            for k in range(4):
                px = min(max(int(x + giro * k), 0), img.width() - 1)
                c = QColor.fromRgba(img.pixel(px, y))
                if c.alpha() > 250:
                    tot = [tot[0] + c.red(), tot[1] + c.green(), tot[2] + c.blue(), tot[3] + 1]
        if tot[3]:
            out.append((i / (n - 1), QColor(tot[0] // tot[3], tot[1] // tot[3], tot[2] // tot[3])))
    # un disegno che tocca il bordo (il braccio di Steam, le orecchie di kitty) non e' il colore della tessera
    if out:
        medio = sorted((c for _, c in out), key=lambda c: c.lightness())[len(out) // 2]
        puliti = []
        for i, (q, c) in enumerate(out):
            vicini = [out[j][1] for j in (i - 1, i + 1) if 0 <= j < len(out)]
            stacco = max(_distanza(c, v) for v in vicini) if vicini else 0
            puliti.append((q, medio if _distanza(c, medio) > 40 and stacco > 40 else c))
        out = puliti
    return out


def _distanza(a, b):
    return max(abs(a.red() - b.red()), abs(a.green() - b.green()), abs(a.blue() - b.blue()))


def tessera(src, nome, lato=256, raggio=24, ritaglia=True):
    """L'icona sulla forma scelta. ritaglia=False da' la tessera piena (serve durante l'animazione)."""
    from PySide6.QtCore import QRectF, Qt
    from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter
    img = src.convertToFormat(QImage.Format_ARGB32)
    box = _riquadro(img)
    if box[2] < 8:
        return None
    x0, y0, w, h = box
    dentro = tot = 0
    for y in range(y0, y0 + h, 4):
        for x in range(x0, x0 + w, 4):
            tot += 1
            dentro += (img.pixel(min(x, img.width() - 1), min(y, img.height() - 1)) >> 24) & 0xFF > 200
    piena = dentro / max(1, tot) > 0.76 and 0.8 < w / h < 1.25
    larga = dentro / max(1, tot) > 0.76 and not piena
    out = QImage(lato, lato, QImage.Format_ARGB32_Premultiplied)
    out.fill(Qt.transparent)
    p = QPainter(out)
    p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
    if ritaglia:
        forma = percorso(nome, lato, raggio)
        p.setClipPath(forma)
    bordo = _bordo(img, box) if piena or larga else []
    if len(bordo) >= 4:
        g = QLinearGradient(0, lato * 0.06, 0, lato * 0.94)
        for q, c in bordo:
            g.setColorAt(q, c)
        p.fillRect(out.rect(), g)
        k = lato * 0.92 * FORME[nome][1] / max(w, h)
    else:                                                 # simbolo staccato: tessera chiara, o scura se il simbolo e' chiaro
        luce = n = 0
        for y in range(y0, y0 + h, 4):
            for x in range(x0, x0 + w, 4):
                c = QColor.fromRgba(img.pixel(min(x, img.width() - 1), min(y, img.height() - 1)))
                if c.alpha() > 200:
                    luce += c.lightness(); n += 1
        p.fillRect(out.rect(), QColor("#1e1e2e") if n and luce / n > 185 else QColor("#f4f4f7"))
        k = lato * 0.62 * FORME[nome][1] / max(w, h)
    p.drawImage(QRectF((lato - w * k) / 2, (lato - h * k) / 2, w * k, h * k), img, QRectF(x0, y0, w, h))
    p.end()
    if not ritaglia:
        return out
    # il ritaglio di Qt ha bordi seghettati: la forma si ripassa come maschera morbida
    morbida = QImage(lato, lato, QImage.Format_ARGB32_Premultiplied)
    morbida.fill(Qt.transparent)
    p = QPainter(morbida)
    p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
    p.fillPath(forma, QColor("#000"))
    p.setCompositionMode(QPainter.CompositionMode_SourceIn)
    p.drawImage(0, 0, tessera(src, nome, lato, raggio, False))
    p.end()
    return morbida


# ------------------------------------------------------------------ icone di Mocha OS (vettoriali)
def mocha_svg(simbolo, accento, nome="squircle", raggio=24, piena=False):
    """Tessera degli strumenti di Mocha OS nella forma scelta; `simbolo` e' su una griglia 64x64.
    piena=True: senza forma ne' bordo, li disegna il dock durante il passaggio."""
    a = "#" + accento.lstrip("#")
    d = svg(nome, 58, raggio)
    k = 0.96 * FORME[nome][1]
    # «bevel»: sono centinaia di segmentini, con «round» Qt lascia due granelli sul bordo
    fondo = ('<path d="M0 0H64V64H0Z" fill="#1e1e2e"/><path d="M0 0H64V64H0Z" fill="%s" fill-opacity="0.18"/>' % a if piena else
             '<g transform="translate(3 3)"><path d="%s" fill="#1e1e2e"/><path d="%s" fill="%s" fill-opacity="0.18" stroke="%s" '
             'stroke-width="2.5" stroke-linejoin="bevel"/></g>' % (d, d, a, a))
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">%s<g transform="translate(32 32) scale(%.3f) '
            'translate(-32 -32)">%s</g></svg>' % (fondo, k, simbolo.replace('"A"', '"%s"' % a)))
