"""Cattura lunga: la pagina scorre da sola e diventa una sola immagine (o un PDF).

  mt.py cattura-lunga          tre secondi per mettere il puntatore sulla pagina, poi fa da sé

Fotografa la finestra attiva, gira la rotella, rifotografa, e trova di quanto è scesa confrontando le righe. Quello che
non scorre (barre in alto e in basso, colonne ai lati) si riconosce e non si ripete.
"""
import os
import re
import shutil
import statistics
import subprocess
import threading
import time

import core
import sys
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

COL = 40                     # colonne della copia piccola su cui si fanno i confronti
ALTA = 25000                 # altezza massima dell'immagine finita
SIMILE = 5.0                 # differenza media (0-255) sotto la quale due righe sono la stessa


# ---------------------------------------------------------------- confronti (senza finestre: si provano da soli)
def righe(img, x0=0, x1=None):
    """Una riga di COL grigi per ogni riga dell'immagine."""
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QImage
    x1 = img.width() if x1 is None else x1
    p = img.copy(x0, 0, x1 - x0, img.height()).convertToFormat(QImage.Format_Grayscale8).scaled(COL, img.height(), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    p = p.convertToFormat(QImage.Format_Grayscale8)
    b, n = bytes(p.constBits()), p.bytesPerLine()
    return [b[i * n:i * n + COL] for i in range(p.height())]


def diff(a, b):
    return sum(map(abs, map(int.__sub__, a, b))) / len(a)


def zona(a, b):
    """(prima riga, ultima riga) che cambiano fra due foto. None se sono uguali."""
    # le differenze piccole contano (un testo leggero), i bordi arrotondati no: servono almeno 3 righe cambiate vicine
    c = [diff(x, y) > 0.8 for x, y in zip(a, b)]
    vive = [i for i in range(len(c)) if c[i] and sum(c[max(0, i - 4):i + 5]) >= 3]
    return (vive[0], vive[-1] + 1) if vive and vive[-1] - vive[0] > 60 else None


def colonne(a, b, w):
    """Quale fetta in larghezza scorre: tutta la finestra, o solo il pannello in mezzo."""
    vive = [k for k in range(COL) if sum(abs(x[k] - y[k]) > 6 for x, y in zip(a, b)) > len(a) * 0.01]
    if not vive:
        return 0, w
    # i margini vuoti fanno parte della pagina (più giù può esserci una foto larga): si esclude solo una colonna ferma con dentro qualcosa
    def piena(k):
        c = [x[k] for x in a]
        return sum(abs(p - q) > 6 for p, q in zip(c, c[1:])) >= 4
    s, d = vive[0], vive[-1]
    while s > 0 and not piena(s - 1):
        s -= 1
    while d < COL - 1 and not piena(d + 1):
        d += 1
    x0, x1 = s * w // COL, (d + 1) * w // COL
    return (0, w) if x1 - x0 > w * 0.92 else (x0, x1)


def spostamento(a, b, atteso=0, meta=False):
    """Di quante righe b è più in basso di a (0 = ferma, None = non si capisce). Bastano due righe uguali su cinque: così regge video e pubblicità che si muovono.
    Con meta=True (mezza larghezza) torna anche quanto è sicura: (differenza, righe)."""
    n = len(a)
    mosse = [i for i in range(1, n) if diff(b[i], b[i - 1]) > 1.5]                    # righe con qualcosa dentro
    if len(mosse) < 8:
        return None if meta else 0 if statistics.median(map(diff, a, b)) < 1 else None

    def costo(d, quante):
        r = [i for i in mosse if i + d < n]
        if len(r) < 8:
            return 999
        r = r[::max(1, len(r) // quante)]
        return sorted(diff(b[i], a[i + d]) for i in r)[len(r) * 2 // 5]
    if costo(0, 60) < 0.8:
        return (0, 0) if meta else 0
    primi = sorted((costo(d, 14), d) for d in range(1, min(n - 40, int(atteso * 1.5) + 20) if atteso else n - 40))[:25]
    buoni = sorted((costo(d, 70), d) for _c, d in primi)
    meglio = buoni[0][0]
    if meglio > SIMILE:
        return None
    pari = [d for c, d in buoni if c <= meglio + 0.4]                                # tabelle a righe uguali: vince il passo atteso
    d = min(pari, key=lambda d: abs(d - atteso)) if atteso else pari[0]
    return (meglio, d) if meta else d


class Cucito:
    """Mette insieme le foto. aggiungi(img) -> pixel nuovi (0 = la pagina è ferma, None = non si capisce)."""
    def __init__(self, prima):
        self.pezzi, self.ultima, self.taglio, self.passo = [], prima, None, 0
        self.r = righe(prima)
        self.alta = prima.height()

    def aggiungi(self, img, atteso=0):
        if img.size() != self.ultima.size():
            return None
        r = righe(img)
        if self.taglio is None:
            z = zona(self.r, r)
            if z is None:
                return 0
            x = colonne(self.r[z[0]:z[1]], r[z[0]:z[1]], img.width())
            z = (z[0], min(z[1], img.height() - 18))                                     # gli angoli tondi della finestra non entrano nelle giunte
            self.taglio = (x[0], x[1], z[0], z[1])
            self.r = righe(self.ultima, *x)
            self.pezzi.append(self.ultima.copy(x[0], 0, x[1] - x[0], z[1]))              # testata compresa
            self.alta = z[1]
        x0, x1, y0, y1 = self.taglio
        r = righe(img, x0, x1)
        a, b = self.r[y0:y1], r[y0:y1]
        d = spostamento(a, b, atteso or self.passo)
        if d is None:                                     # un video da un lato confonde: si guarda una metà alla volta
            h = COL // 2
            v = [spostamento([x[k] for x in a], [x[k] for x in b], atteso or self.passo, True) for k in (slice(0, h), slice(h, COL))]
            d = min((x for x in v if x), default=None)[1] if any(v) else None
        if not d:
            return d
        self.pezzi.append(img.copy(x0, y1 - d, x1 - x0, d))
        self.r, self.ultima, self.passo = r, img, d
        self.alta += d
        return d

    def fine(self):
        from PySide6.QtGui import QImage, QPainter
        if not self.pezzi:
            return self.ultima
        x0, x1, _y0, y1 = self.taglio
        pezzi = self.pezzi + ([self.ultima.copy(x0, y1, x1 - x0, self.ultima.height() - y1)] if y1 < self.ultima.height() else [])
        out = QImage(x1 - x0, sum(p.height() for p in pezzi), QImage.Format_RGB32)
        out.fill(self.ultima.pixelColor(x0 + 3, self.ultima.height() // 2))               # dietro gli angoli tondi: il colore della pagina
        q, y = QPainter(out), 0
        for p in pezzi:
            q.drawImage(0, y, p)
            y += p.height()
        q.end()
        return out


def pagine(r, alta):
    """Dove tagliare per il PDF: alla riga più vuota nell'ultimo quarto di ogni pagina."""
    out, y = [], 0
    while len(r) - y > alta:
        v = range(y + alta * 3 // 4, y + alta)
        t = min(v, key=lambda i: (max(r[i]) - min(r[i]) > 6, -i))
        out.append((y, t))
        y = t
    out.append((y, len(r)))
    return out


def pdf(img, dest):
    from PySide6.QtCore import QMarginsF, QRectF
    from PySide6.QtGui import QPainter, QPageSize, QPdfWriter
    w = QPdfWriter(dest)
    w.setPageSize(QPageSize(QPageSize.A4))
    w.setPageMargins(QMarginsF(8, 8, 8, 8))
    w.setResolution(300)
    q = QPainter(w)
    k = w.width() / img.width()
    for i, (a, b) in enumerate(pagine(righe(img), int(w.height() / k))):
        if i:
            w.newPage()
        q.drawImage(QRectF(0, 0, w.width(), (b - a) * k), img.copy(0, a, img.width(), b - a))
    q.end()


# ---------------------------------------------------------------- finestra vera
def foto(dest):
    from PySide6.QtGui import QImage
    subprocess.run(["spectacle", "-a", "-b", "-n", "-e", "-S", "-o", dest], capture_output=True, timeout=12)
    i = QImage(dest)
    if os.path.exists(dest):
        os.remove(dest)
    return i


def rotella(scatti):
    env = dict(os.environ, YDOTOOL_SOCKET=os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), ".ydotool_socket"))
    return subprocess.run(["ydotool", "mousemove", "-w", "-x", "0", "-y", str(-scatti)], env=env, capture_output=True, timeout=5).returncode == 0


def scorri(scatta, gira, avanza=lambda px: None, fermo=lambda: False, attesa=0.45):
    """Il giro completo. -> (immagine, nota)"""
    a = scatta()
    if a.isNull():
        raise OSError(trad("Non riesco a fotografare la finestra"))
    c, scatti, ferme, perse, nota, uno = Cucito(a), 3, 0, 0, "", 0                 # uno = pixel per scatto
    while not fermo() and c.alta < ALTA:
        if not gira(scatti):
            raise OSError(trad("Non riesco a far scorrere la pagina"))
        time.sleep(attesa)
        img = scatta()
        if img.isNull() or img.size() != a.size():
            nota = trad("La finestra è cambiata: mi sono fermato lì")
            break
        d = c.aggiungi(img, int(uno * scatti))
        if d is None:                                     # sceso troppo o pagina che si muove: un'altra foto, poi basta
            perse += 1
            if perse == 1:
                time.sleep(attesa)
                d = c.aggiungi(scatta(), int(uno * scatti))
            if not d:
                nota = trad("Da un certo punto non riuscivo più a seguire la pagina")
                break
        if d == 0:
            ferme += 1
            if ferme == 2:
                break
            continue
        ferme = perse = 0
        avanza(c.alta)
        # circa mezza pagina per volta, mai più: serve un bel pezzo in comune fra due foto
        z = c.taglio[3] - c.taglio[2]
        uno = max(uno, d / scatti)
        scatti = max(1, min(12, int(z * 0.45 / max(1, uno))))
    if not c.pezzi:
        raise OSError(trad("La pagina non scorre: metti il puntatore sopra e riprova"))
    if c.alta >= ALTA:
        nota = trad("Pagina molto lunga: mi sono fermato a 25.000 punti")
    return c.fine(), nota


def cartella():
    r = subprocess.run(["xdg-user-dir", "PICTURES"], capture_output=True, text=True).stdout.strip() or os.path.join(core.HOME, "Immagini")
    for n in ("Schermate", "Screenshots"):
        if os.path.isdir(os.path.join(r, n)):
            return os.path.join(r, n)
    return os.path.join(r, "Schermate")


def main(cmd, args):
    from PySide6.QtCore import QObject, Signal, Slot
    from PySide6.QtGui import QGuiApplication
    run = os.environ.get("XDG_RUNTIME_DIR", "/tmp")

    class Api(QObject):
        avanza = Signal(int)
        finito = Signal("QVariantMap")
        detto = Signal(str)
        pronta = Signal()

        def __init__(self):
            super().__init__()
            self.stop, self.img, self.dest = False, None, ""

        @Slot(result=bool)
        def puo(self):
            return bool(os.environ.get("MT_SHOT")) or bool(shutil.which("ydotool") and os.path.exists(os.path.join(run, ".ydotool_socket")))

        @Slot()
        def parti(self):
            def lavora():
                try:
                    self.img, nota = scorri(lambda: foto(os.path.join(run, "mocha-lunga.png")), rotella, self.avanza.emit, lambda: self.stop)
                    d = cartella()
                    os.makedirs(d, exist_ok=True)
                    self.dest = os.path.join(d, time.strftime("Cattura lunga %Y-%m-%d %H.%M.%S.png"))
                    if not self.img.save(self.dest):
                        raise OSError(trad("Non riesco a salvare l'immagine"))
                    self.finito.emit({"ok": True, "file": self.dest, "w": self.img.width(), "h": self.img.height(), "nota": nota})
                except (OSError, subprocess.SubprocessError) as e:
                    self.finito.emit({"ok": False, "nota": str(e) if not isinstance(e, subprocess.SubprocessError) else trad("La cattura non risponde")})
            threading.Thread(target=lavora, daemon=True).start()

        @Slot()
        def ferma(self):
            self.stop = True

        @Slot(str)
        def fai(self, cosa):
            if cosa == "copia":
                QGuiApplication.clipboard().setImage(self.img)
                self.detto.emit(trad("Copiata"))
            elif cosa == "pdf":
                def lavora():
                    p = re.sub(r"\.png$", ".pdf", self.dest)
                    pdf(self.img, p)
                    self.detto.emit(trad("PDF salvato accanto all'immagine"))
                threading.Thread(target=lavora, daemon=True).start()
            elif cosa == "cartella":
                subprocess.Popen(["dolphin", "--select", self.dest], start_new_session=True)
            else:
                subprocess.Popen(["xdg-open", self.dest], start_new_session=True)

    return core.run("Lunga", Api(), layer=True, props={"demoFile": args[0] if args[:1] and os.environ.get("MT_SHOT") else ""})
