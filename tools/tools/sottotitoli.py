"""Sottotitoli dal vivo: scrive in basso quello che si sente dal PC (video, chiamate, dirette).

  mt.py sottotitoli            accende o spegne

Tutto sul PC, con lo stesso motore della dettatura. Audio e testo non si salvano: restano in memoria e spariscono
quando si chiude. Il microfono non si ascolta mai, solo quello che esce dalle casse.
"""
import array
import math
import os
import re
import signal
import subprocess
import sys
import threading
import time

import core
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
import frasi  # noqa: E402
from lingua import trad  # noqa: E402

RATE = 16000
PASSO = 0.25                 # secondi letti alla volta
ZITTO = 0.55                 # silenzio che chiude una frase
LUNGA = 9.0                  # oltre, la frase si chiude comunque
MINIMO = 0.9                 # sotto, whisper inventa
FORTE = 90.0                 # volume (rms) sotto il quale è silenzio
PID = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "mocha-sottotitoli.pid")
# frasi che whisper scrive quando c'è solo musica o rumore
INVENTATE = re.compile(r"^\W*(sottotitoli (e revisione|a cura|creati|di).*|grazie( per (la visione|aver guardato).*)?|thanks for watching.*|thank you\.?|"
                       r"iscrivetevi.*|you|\[.*\]|\(.*\)|♪.*|\*.*\*)\W*$", re.I)


def pulito(t):
    t = " ".join(t.split())
    if INVENTATE.match(t):
        return ""
    # un giro a vuoto: la stessa parola ripetuta molte volte
    p = t.lower().split()
    if len(p) >= 8 and len(set(p)) <= 2:
        return ""
    return t


def rms(a):
    b = a[::4]
    return math.sqrt(sum(x * x for x in b) / max(1, len(b)))


class Frasi:
    """Taglia il suono in frasi. dai(pezzo) -> None, "prova" (testo provvisorio) o "fine" (frase chiusa)."""
    def __init__(self, ogni=1.6):
        self.ogni = ogni
        self.azzera()

    def azzera(self):
        self.pcm, self.zitto, self.parla, self.ultima = array.array("h"), 0.0, False, 0.0

    @property
    def lunga(self):
        return len(self.pcm) / RATE

    def dai(self, pezzo):
        dur = len(pezzo) / RATE
        if rms(pezzo) < FORTE:
            self.zitto += dur
        else:
            self.zitto, self.parla = 0.0, True
        if not self.parla:
            self.pcm = pezzo                             # si tiene solo l'attimo prima della voce
            return None
        self.pcm.extend(pezzo)
        if self.zitto >= ZITTO or self.lunga >= LUNGA:
            if self.lunga - self.zitto >= MINIMO:
                return "fine"
            self.azzera()
            return None
        if self.lunga - self.ultima >= self.ogni and self.lunga >= 1.5:
            self.ultima = self.lunga
            return "prova"
        return None


def ascolta(motore, scrivi, fermo, fonte):
    """fonte.read(n) -> byte s16 mono 16 kHz. scrivi(testo, chiusa). Se il motore resta indietro si salta il provvisorio, mai la frase."""
    coda, cond = [], threading.Condition()

    def leggi():
        n = int(RATE * PASSO) * 2
        while not fermo():
            b = fonte.read(n)
            with cond:
                coda.append(b)
                cond.notify()
            if not b:
                return
    threading.Thread(target=leggi, daemon=True).start()
    f, lingua, sentite = Frasi(), "auto", []
    motore.lingua("auto")
    while not fermo():
        with cond:
            while not coda and not fermo():
                cond.wait(0.5)
            if not coda:
                continue
            b = coda.pop(0)
            indietro = len(coda)
        if not b:
            if f.parla and f.lunga >= MINIMO:
                scrivi(pulito(motore.scrivi(f.pcm)[0]), True)
            return
        cosa = f.dai(array.array("h", b[:len(b) // 2 * 2]))
        if cosa == "prova" and indietro <= 4 and (lingua != "auto" or f.lunga >= 2.4):       # con due parole sbaglia lingua
            t = pulito(motore.scrivi(f.pcm)[0])
            if t:
                scrivi(t, False)
        elif cosa == "fine":
            t, l = motore.scrivi(f.pcm)
            f.azzera()
            scrivi(pulito(t), True)
            # tre frasi di fila nella stessa lingua: si tiene quella (più veloce e più stabile), e ogni tanto si ricontrolla
            sentite = (sentite + [l])[-3:]
            nuova = l if lingua == "auto" and len(sentite) == 3 and len(set(sentite)) == 1 else lingua
            if lingua != "auto":
                ascolta.conta += 1
                if ascolta.conta >= 12:
                    nuova, sentite = "auto", []
            if nuova != lingua:
                lingua, ascolta.conta = nuova, 0
                motore.lingua(lingua)


ascolta.conta = 0


def registra():
    """Il suono che esce dalle casse, qualunque esse siano (segue l'uscita scelta)."""
    return subprocess.Popen(["pw-record", "-P", '{ stream.capture.sink=true node.name="mocha-sottotitoli" }', "--rate", str(RATE),
                             "--channels", "1", "--format", "s16", "--raw", "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)


def acceso():
    try:
        pid = int(open(PID).read())
        return pid if b"sottotitoli" in open("/proc/%d/cmdline" % pid, "rb").read() else 0
    except (OSError, ValueError):
        return 0


def main(cmd, args):
    p = acceso()
    if p and not os.environ.get("MT_SHOT"):
        os.kill(p, signal.SIGTERM)
        return 0
    from PySide6.QtCore import QObject, Signal, Slot
    sys.path.insert(0, os.path.join(core.HOME, ".local/share/mochaglass-ai"))
    import voce

    class Api(QObject):
        testo = Signal(str, bool)
        stato = Signal(str)

        def __init__(self):
            super().__init__()
            self.stop, self.rec = False, None

        @Slot()
        def parti(self):
            if os.environ.get("MT_SHOT"):
                self.testo.emit(trad("Buonasera e benvenuti."), True)
                self.testo.emit(trad("Oggi parliamo del tempo in Italia: domani sole al nord e pioggia"), False)
                return
            threading.Thread(target=self._gira, daemon=True).start()

        def _gira(self):
            s = voce.status()
            if not s["pronta"]:
                self.stato.emit("manca")
                return
            if not voce.gpu_ok():
                self.stato.emit("lento")
            try:
                m = voce.Motore("auto")
                if not m.gpu:
                    self.stato.emit("lento")
                self.stato.emit("ascolto")
                while not self.stop:
                    self.rec = registra()
                    ascolta(m, self.testo.emit, lambda: self.stop, self.rec.stdout)
                    self.rec.terminate()
                    time.sleep(1)                       # uscita audio cambiata: si riaggancia
            except Exception as e:
                print("sottotitoli:", e, file=sys.stderr)
                self.stato.emit("errore")

        @Slot()
        def ferma(self):
            self.stop = True
            if self.rec:
                self.rec.terminate()
            try:
                os.remove(PID)
            except OSError:
                pass

        @Slot()
        def installa(self):
            subprocess.Popen([sys.executable, os.path.join(core.HOME, ".local/share/mochaglass-tools/mt.py"), "impostazioni", "ai"],
                             start_new_session=True)

    api = Api()
    if not os.environ.get("MT_SHOT"):
        with open(PID, "w") as fh:
            fh.write(str(os.getpid()))
        # SIGTERM = spento da fuori (secondo colpo, Isola)
        signal.signal(signal.SIGTERM, lambda *a: (api.ferma(), os._exit(0)))
    try:
        return core.run("Sottotitoli", api, layer=True)
    finally:
        api.ferma()
