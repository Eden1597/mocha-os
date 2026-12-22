"""Sfondo a tutto schermo per le prove: un'immagine o un colore. Uso: sfondo.py FILE|#rrggbb"""
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter, QRasterWindow

app = QGuiApplication([])
v = sys.argv[1]


class S(QRasterWindow):
    def paintEvent(self, _):
        p = QPainter(self)
        if v.startswith("#"):
            p.fillRect(0, 0, self.width(), self.height(), QColor(v))
        else:
            im = QImage(v).scaled(self.width(), self.height(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
            p.drawImage(0, 0, im)
        p.end()


s = S()
s.setTitle("sfondo di prova")
s.showFullScreen()
app.exec()
