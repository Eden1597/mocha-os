#!/usr/bin/env python3
"""Mocha OS — sfondi fatti apposta (3840×2160), ognuno con e senza logo.
Uso: python3 sfondi_mocha.py [cartella]   (predefinita: ~/.local/share/mochaglass-sfondi)"""
import math, os, random, sys
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QBrush, QColor, QFont, QGuiApplication, QImage, QLinearGradient, QPainter, QPainterPath,
                           QPen, QRadialGradient)

W, H = 3840, 2160
HERE = os.path.dirname(os.path.abspath(__file__))
LOGO = os.path.join(HERE, "mocha-os-logo.png")
C = dict(crust="#11111b", mantle="#181825", base="#1e1e2e", s0="#313244", s1="#45475a", text="#cdd6f4",
         lav="#b4befe", mauve="#cba6f7", blue="#89b4fa", sapph="#74c7ec", teal="#94e2d5", green="#a6e3a1",
         peach="#fab387", pink="#f5c2e7", flam="#f2cdcd", rose="#f5e0dc", mint="#90dfc9")


def col(h, a=1.0):
    c = QColor(h); c.setAlphaF(a); return c


def soft(draw, k=10, base=C["crust"]):
    """Disegna su un'immagine piccola e la ingrandisce: viene sfocata in modo morbido, senza bande."""
    small = QImage(W // k, H // k, QImage.Format_ARGB32_Premultiplied); small.fill(QColor(base))
    p = QPainter(small); p.setRenderHint(QPainter.Antialiasing); p.scale(1 / k, 1 / k); draw(p); p.end()
    return small.scaled(W, H, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)


def blob(p, x, y, r, c, a):
    g = QRadialGradient(QPointF(x, y), r)
    g.setColorAt(0, col(c, a)); g.setColorAt(0.55, col(c, a * 0.45)); g.setColorAt(1, col(c, 0))
    p.setPen(Qt.NoPen); p.setBrush(QBrush(g)); p.drawEllipse(QPointF(x, y), r, r)


def grain(img, amount=0.045, seed=7):
    rnd = random.Random(seed)
    t = QImage(256, 256, QImage.Format_ARGB32_Premultiplied)
    for y in range(256):
        for x in range(256):
            v = rnd.randint(0, 255); a = int(255 * amount)
            t.setPixelColor(x, y, QColor(v, v, v, a))
    p = QPainter(img); p.setCompositionMode(QPainter.CompositionMode_Overlay)
    p.fillRect(img.rect(), QBrush(t)); p.end()


def vignette(img, a=0.55):
    p = QPainter(img)
    g = QRadialGradient(QPointF(W / 2, H / 2), W * 0.62)
    g.setColorAt(0.55, col("#000000", 0)); g.setColorAt(1, col("#000000", a))
    p.fillRect(img.rect(), QBrush(g)); p.end()


# ------------------------------------------------------------------ stili
def aurora():
    def d(p):
        blob(p, W * 0.20, H * 0.28, W * 0.40, C["mauve"], 0.80)
        blob(p, W * 0.80, H * 0.22, W * 0.36, C["blue"], 0.70)
        blob(p, W * 0.58, H * 0.88, W * 0.42, C["mint"], 0.65)
        blob(p, W * 0.02, H * 0.98, W * 0.28, C["pink"], 0.50)
        blob(p, W * 0.50, H * 0.45, W * 0.18, C["crust"], 0.9)
    img = soft(d, 12); vignette(img, 0.45); grain(img); return img


def vetro():
    def d(p):
        blob(p, W * 0.30, H * 0.40, W * 0.36, C["lav"], 0.55)
        blob(p, W * 0.72, H * 0.62, W * 0.34, C["teal"], 0.50)
        blob(p, W * 0.88, H * 0.12, W * 0.22, C["peach"], 0.35)
    img = soft(d, 12)
    p = QPainter(img); p.setRenderHint(QPainter.Antialiasing)
    panes = [(0.16, 0.20, 0.34, 0.46, -6), (0.46, 0.36, 0.30, 0.40, 4), (0.62, 0.14, 0.22, 0.26, 9)]
    for x, y, w, h, rot in panes:
        p.save(); p.translate(W * (x + w / 2), H * (y + h / 2)); p.rotate(rot)
        r = QRectF(-W * w / 2, -H * h / 2, W * w, H * h)
        path = QPainterPath(); path.addRoundedRect(r, 90, 90)
        g = QLinearGradient(r.topLeft(), r.bottomRight())
        g.setColorAt(0, col("#ffffff", 0.13)); g.setColorAt(1, col("#ffffff", 0.03))
        p.fillPath(path, QBrush(g))
        p.setPen(QPen(col("#ffffff", 0.22), 3)); p.drawPath(path)
        hl = QPainterPath(); hl.addRoundedRect(r.adjusted(14, 14, -14, -r.height() * 0.72), 76, 76)
        g2 = QLinearGradient(r.topLeft(), QPointF(r.left(), r.top() + r.height() * 0.3))
        g2.setColorAt(0, col("#ffffff", 0.10)); g2.setColorAt(1, col("#ffffff", 0)); p.fillPath(hl, QBrush(g2))
        p.restore()
    p.end(); vignette(img, 0.4); grain(img); return img


def onde():
    img = QImage(W, H, QImage.Format_ARGB32_Premultiplied)
    p = QPainter(img); p.setRenderHint(QPainter.Antialiasing)
    bg = QLinearGradient(0, 0, 0, H); bg.setColorAt(0, QColor(C["crust"])); bg.setColorAt(1, QColor(C["base"]))
    p.fillRect(img.rect(), QBrush(bg))
    layers = [(0.50, C["s0"], 0.9), (0.58, C["lav"], 0.22), (0.66, C["mauve"], 0.30), (0.74, C["blue"], 0.30),
              (0.82, C["mint"], 0.28), (0.90, C["mantle"], 0.95)]
    for i, (yy, c, a) in enumerate(layers):
        path = QPainterPath(); path.moveTo(0, H)
        ph, amp, fr = i * 1.3, H * (0.05 + 0.01 * i), 1.4 + 0.25 * i
        for x in range(0, W + 41, 40):
            t = x / W
            path.lineTo(x, H * yy + amp * math.sin(t * math.pi * fr + ph) + amp * 0.4 * math.sin(t * math.pi * 3.7 + ph * 2))
        path.lineTo(W, H); path.closeSubpath()
        g = QLinearGradient(0, H * (yy - 0.08), 0, H); g.setColorAt(0, col(c, a)); g.setColorAt(1, col(C["crust"], a))
        p.fillPath(path, QBrush(g))
        p.setPen(QPen(col("#ffffff", 0.06), 2)); p.drawPath(path)
    p.end(); grain(img, 0.035); return img


def mocha():
    def d(p):
        blob(p, W * 0.30, H * 0.35, W * 0.50, "#6b4a3a", 0.85)
        blob(p, W * 0.70, H * 0.70, W * 0.45, "#a0714f", 0.55)
        blob(p, W * 0.85, H * 0.15, W * 0.25, C["peach"], 0.25)
    img = soft(d, 12, base="#1a1210")
    p = QPainter(img); p.setRenderHint(QPainter.Antialiasing)
    cx, cy = W * 0.62, H * 0.52          # spirale "latte art"
    for k in range(9):
        path = QPainterPath()
        for i in range(0, 721, 4):
            a = math.radians(i) + k * 0.7
            r = 60 + i * 1.25 + k * 22
            x, y = cx + r * math.cos(a) * 1.25, cy + r * math.sin(a) * 0.82
            path.moveTo(x, y) if i == 0 else path.lineTo(x, y)
        p.setPen(QPen(col(C["rose"], 0.05 + 0.012 * (9 - k)), 5 + (9 - k) * 0.8, Qt.SolidLine, Qt.RoundCap))
        p.setBrush(Qt.NoBrush); p.drawPath(path)
    p.end(); vignette(img, 0.6); grain(img, 0.05); return img


def notte():
    img = QImage(W, H, QImage.Format_ARGB32_Premultiplied)
    p = QPainter(img); p.setRenderHint(QPainter.Antialiasing)
    bg = QLinearGradient(0, 0, 0, H); bg.setColorAt(0, QColor("#0b0b12")); bg.setColorAt(1, QColor(C["crust"]))
    p.fillRect(img.rect(), QBrush(bg))
    rnd = random.Random(3)
    for _ in range(900):
        x, y = rnd.random() * W, rnd.random() ** 1.6 * H * 0.8
        r = rnd.choice([1.2, 1.6, 2.2, 3.2]); p.setPen(Qt.NoPen); p.setBrush(col("#ffffff", rnd.uniform(0.15, 0.8)))
        p.drawEllipse(QPointF(x, y), r, r)
    # orizzonte: un arco di luce
    for i in range(60, 0, -1):
        p.setPen(QPen(col(C["mint"], 0.006 * (60 - i) / 6 + 0.002), i * 6)); p.setBrush(Qt.NoBrush)
        p.drawArc(QRectF(-W * 0.9, H * 0.80, W * 2.8, H * 2.2), 0, 180 * 16)
    p.setPen(QPen(col(C["mint"], 0.85), 4)); p.drawArc(QRectF(-W * 0.9, H * 0.80, W * 2.8, H * 2.2), 0, 180 * 16)
    p.setPen(Qt.NoPen); p.setBrush(QColor("#08080d"))
    p.drawEllipse(QRectF(-W * 0.9, H * 0.80 + 3, W * 2.8, H * 2.2))
    p.end(); grain(img, 0.03); return img


def linee():
    img = QImage(W, H, QImage.Format_ARGB32_Premultiplied)
    p = QPainter(img); p.setRenderHint(QPainter.Antialiasing)
    bg = QRadialGradient(QPointF(W * 0.3, H * 0.3), W); bg.setColorAt(0, QColor(C["base"])); bg.setColorAt(1, QColor(C["crust"]))
    p.fillRect(img.rect(), QBrush(bg))
    centers = [(W * 0.28, H * 0.42, 0.0), (W * 0.76, H * 0.68, 1.7)]
    for cx, cy, ph in centers:
        for k in range(1, 46):
            path = QPainterPath(); r0 = k * 44
            for i in range(0, 361, 3):
                a = math.radians(i)
                r = r0 * (1 + 0.10 * math.sin(3 * a + ph + k * 0.15) + 0.05 * math.sin(5 * a - ph))
                x, y = cx + r * math.cos(a), cy + r * math.sin(a) * 0.86
                path.moveTo(x, y) if i == 0 else path.lineTo(x, y)
            path.closeSubpath()
            c = C["lav"] if k % 6 else C["mint"]
            p.setPen(QPen(col(c, 0.10 if k % 6 else 0.28), 2.2)); p.setBrush(Qt.NoBrush); p.drawPath(path)
    p.end(); vignette(img, 0.5); grain(img, 0.03); return img


STILI = [("Aurora", aurora), ("Vetro", vetro), ("Onde", onde), ("Mocha", mocha), ("Notte", notte), ("Linee", linee)]


def con_logo(img, nome):
    out = img.copy()
    p = QPainter(out); p.setRenderHint(QPainter.Antialiasing); p.setRenderHint(QPainter.SmoothPixmapTransform)
    s = 300
    x, y = (W - s) / 2, H * 0.40 - s / 2
    # vetro dietro il logo
    glass = QPainterPath(); glass.addRoundedRect(QRectF(x - 70, y - 70, s + 140, s + 140), 120, 120)
    p.fillPath(glass, col("#ffffff", 0.05)); p.setPen(QPen(col("#ffffff", 0.12), 2)); p.drawPath(glass)
    p.drawImage(QRectF(x, y, s, s), QImage(LOGO))
    f = QFont("Inter Display"); f.setPixelSize(96); f.setWeight(QFont.Weight.Light); f.setLetterSpacing(QFont.PercentageSpacing, 104)
    p.setFont(f); p.setPen(col(C["text"], 0.92))
    p.drawText(QRectF(0, y + s + 110, W, 140), Qt.AlignHCenter | Qt.AlignTop, "Mocha OS")
    p.end()
    return out


def main(dest):
    os.makedirs(dest, exist_ok=True)
    for nome, fn in STILI:
        img = fn().convertToFormat(QImage.Format_RGB32)
        img.save(os.path.join(dest, "Mocha OS - %s.jpg" % nome), "JPG", 93)
        con_logo(img, nome).save(os.path.join(dest, "Mocha OS - %s (logo).jpg" % nome), "JPG", 93)
        print("fatto:", nome)


if __name__ == "__main__":
    app = QGuiApplication(sys.argv[:1])
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/.local/share/mochaglass-sfondi"))
