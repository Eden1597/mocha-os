"""Prove della cattura lunga su pagine disegnate: barra fissa, colonna laterale, rumore, righe tutte uguali."""
import os
import random
import sys
import tempfile
import unittest

os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QPainter  # noqa: E402
from tools import lunga as L  # noqa: E402

app = QGuiApplication.instance() or QGuiApplication([])
W, H, ALTO, BASSO, LATO = 1000, 800, 70, 40, 220


def pagina(alta, uguali=False):
    random.seed(4)
    p = QImage(W, alta, QImage.Format_RGB32)
    p.fill(QColor("#fbfaf7"))
    q = QPainter(p)
    q.setFont(QFont("Inter", 12))
    y = 30
    while y < alta - 20:
        q.setPen(QColor("#222"))
        q.drawText(20, y, "Riga uguale a tutte" if uguali else " ".join(random.choice(["mocha", "vetro", "caffè", "schermo", "rete", "foto"]) for _ in range(9)))
        if not uguali and random.random() < 0.1:
            q.fillRect(20, y + 8, 300, 90, QColor(random.randrange(255), 120, 160))
            y += 100
        y += 26
    q.end()
    return p


class Finestra:
    """Una finestra che scorre: barra sopra, barra sotto, colonna a lato (facoltativa), un riquadro che si muove da solo."""
    def __init__(self, pag, lato=0, vivo=False):
        self.p, self.y, self.lato, self.vivo, self.n = pag, 0, lato, vivo, 0
        self.vista = H - ALTO - BASSO

    def gira(self, scatti):
        self.y = min(self.p.height() - self.vista, self.y + scatti * 113)
        return True

    def scatta(self):
        self.n += 1
        i = QImage(W, H, QImage.Format_RGB32)
        i.fill(QColor("#334"))
        q = QPainter(i)
        q.drawImage(self.lato, ALTO, self.p, 0, self.y, W - self.lato, self.vista)
        for k in range(8 if self.lato else 0):
            q.fillRect(20, ALTO + 20 + k * 60, 150, 30, QColor("#889"))
        if self.vivo:
            q.fillRect(600, 300, 300, 150, QColor(self.n * 37 % 255, self.n * 91 % 255, 90))
        q.end()
        return i


class Prove(unittest.TestCase):
    def giro(self, f):
        return L.scorri(f.scatta, f.gira, attesa=0)

    def uguale(self, img, pag, lato=0):
        """La parte cucita è identica alla pagina vera."""
        a = img.copy(img.width() - 700, ALTO, 600, pag.height())
        b = pag.copy(W - lato - 700, 0, 600, pag.height())
        return a == b.convertToFormat(a.format())

    def test_intera(self):
        p = pagina(5200)
        img, nota = self.giro(Finestra(p))
        self.assertEqual((img.width(), img.height(), nota), (W, 5200 + ALTO + BASSO, ""))
        self.assertTrue(self.uguale(img, p))

    def test_colonna_a_lato(self):
        p = pagina(3000)
        img, _n = self.giro(Finestra(p, LATO))
        self.assertLess(img.width(), W)
        self.assertGreaterEqual(img.width(), W - LATO - 30)
        self.assertEqual(img.height(), 3000 + ALTO + BASSO)

    def test_riquadro_che_si_muove(self):
        p = pagina(3000)
        img, _n = self.giro(Finestra(p, vivo=True))
        self.assertEqual(img.height(), 3000 + ALTO + BASSO)

    def test_non_scorre(self):
        self.assertRaises(OSError, self.giro, Finestra(pagina(H - ALTO - BASSO)))

    def test_pdf(self):
        img, _n = self.giro(Finestra(pagina(5200)))
        with tempfile.TemporaryDirectory() as t:
            L.pdf(img, t + "/a.pdf")
            self.assertTrue(open(t + "/a.pdf", "rb").read(5) == b"%PDF-")
        r = L.righe(img)
        pp = L.pagine(r, 1400)
        self.assertEqual((pp[0][0], pp[-1][1]), (0, img.height()))
        self.assertTrue(all(max(r[b]) - min(r[b]) <= 6 for _a, b in pp[:-1]))         # tagliate fra una riga e l'altra


if __name__ == "__main__":
    unittest.main()
