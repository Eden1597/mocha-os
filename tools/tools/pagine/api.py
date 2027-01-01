"""Il ponte fra le pagine e il QML: legge in un thread, esegue un'azione alla volta, poi rilegge.

`Pagine` è una parte dell'Api delle Impostazioni: usa il suo QObject.
"""
import json
import os
import signal
import subprocess
import sys
import threading

from PySide6.QtCore import Property, QObject, Signal, Slot

from . import PAGINE, Costruttore, Errore
sys.path.append(os.path.abspath(__file__ + "/../../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402


class Pagine(QObject):
    paginaCambiata = Signal()
    lavoroCambiato = Signal()
    avviso = Signal(str, bool)                  # testo, è andata bene
    chiediRitorno = Signal(int)                 # secondi: «Va bene così?»
    vaiPagina = Signal(str)
    _letta = Signal(int, object, object)
    _fatta = Signal(object, object)

    def __init__(self):
        super().__init__()
        self._id, self._cerca, self._giro, self._az = "", "", 0, {}
        self._dati, self._lavoro, self._ritorno = {}, "", None
        self._leggendo, self._tasti = False, None
        self._letta.connect(self._arriva)
        self._fatta.connect(self._finita)

    @Property(str, constant=True)
    def pagineMocha(self):
        return json.dumps(sorted(PAGINE))

    @Property(str, notify=paginaCambiata)
    def pagina(self):
        return json.dumps(self._dati, ensure_ascii=False)

    @Property(str, notify=lavoroCambiato)
    def lavoro(self):
        """La riga su cui si sta lavorando: il QML la mostra in attesa."""
        return self._lavoro

    @Slot(str)
    def apriPagina(self, ident):
        p = PAGINE.get(ident)
        self._id, self._cerca, self._az = ident if p else "", "", {}
        self._dati = {k: p[k] for k in ("id", "titolo", "sotto", "ogni", "cerca", "completa")} if p else {}
        self._giro += 1
        self._leggendo = False
        self.paginaCambiata.emit()
        if p:
            self.leggiPagina()

    def riscrivi(self):
        """La pagina aperta, riletta dopo un cambio di lingua: resta quella, con la stessa ricerca."""
        p = PAGINE.get(self._id)
        if p:
            self._dati = dict(self._dati, **{k: p[k] for k in ("titolo", "sotto", "cerca")})
            self._leggendo = False
            self.paginaCambiata.emit()
            self.leggiPagina()

    @Slot(str)
    def cercaPagina(self, q):
        if q != self._cerca:
            self._cerca = q
            self._leggendo = False
            self.leggiPagina()

    @Slot()
    def leggiPagina(self):
        if not self._id or self._leggendo:
            return
        self._giro += 1
        self._leggendo = True
        giro, p, b = self._giro, PAGINE[self._id], Costruttore(self._cerca)

        def lavora():
            try:
                p["f"](b)
            except Exception as e:              # una pagina che non si legge lo dice, non resta vuota
                print("pagina", p["id"], repr(e), file=sys.stderr)
                b.sezioni, b.az = [{"titolo": "", "nota": trad("Non riesco a leggere queste impostazioni. Riprova fra poco."), "righe": []}], {}
            self._letta.emit(giro, b.sezioni, b.az)
        threading.Thread(target=lavora, daemon=True).start()

    def _arriva(self, giro, sezioni, az):
        if giro != self._giro:
            return                              # nel frattempo si è cambiata pagina o ricerca
        self._leggendo = False
        self._az = az
        if self._dati.get("sezioni") != sezioni:
            self._dati = dict(self._dati, sezioni=sezioni)
            self.paginaCambiata.emit()

    @Slot(str, str)
    def fai(self, ident, valore):
        """valore: JSON (vero/falso, numero, testo…). Un'azione alla volta."""
        f = self._az.get(ident)
        if not f or self._lavoro:
            return
        self._lavoro = ident
        self.lavoroCambiato.emit()

        def lavora():
            try:
                r = f(json.loads(valore))
                self._fatta.emit(r, None)
            except Errore as e:
                self._fatta.emit(None, str(e))
            except Exception as e:
                print("azione", ident.split("/")[-1], repr(e), file=sys.stderr)
                self._fatta.emit(None, trad("Non ci sono riuscito. Riprova fra poco."))
        threading.Thread(target=lavora, daemon=True).start()

    def _finita(self, r, errore):
        self._lavoro = ""
        self.lavoroCambiato.emit()
        if errore:
            self.avviso.emit(errore, False)
            self.paginaCambiata.emit()          # i comandi tornano al valore vero
        elif not r:                             # riuscito, niente da dire: comprese le risposte vuote dei comandi
            pass
        elif isinstance(r, str):
            self.avviso.emit(r, True)
        elif isinstance(r, tuple) and r[0] == "kde":
            self.open("kde-pagina", r[1])
        elif isinstance(r, tuple) and r[0] == "mocha":
            self.open("cmd", r[1])
        elif isinstance(r, tuple) and r[0] == "pagina":
            self.vaiPagina.emit(r[1])
            return
        elif isinstance(r, tuple) and r[0] == "copia":
            self._copia(r[1])
            self.avviso.emit(r[2], True)
        elif isinstance(r, tuple) and r[0] == "ritorno":
            self._prepara_ritorno(r[1], r[2])
        self._leggendo = False                  # una lettura partita prima dell'azione sarebbe vecchia
        self.leggiPagina()

    # ---- schermi: senza un «Va bene» si torna com'era. Lo fa un processo a parte, che resta anche se la finestra si chiude
    def _prepara_ritorno(self, comandi, secondi):
        if self._ritorno:                       # due prove di fila: vale il punto di partenza della prima
            comandi = self._ritorno[1]
            self._ferma(self._ritorno[0])
        p = subprocess.Popen(["sh", "-c", "sleep %d; exec kscreen-doctor \"$@\"" % secondi, "ritorno"] + comandi, start_new_session=True,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self._ritorno = (p, comandi)
        self.chiediRitorno.emit(secondi)

    @staticmethod
    def _ferma(p):
        try:
            os.killpg(p.pid, signal.SIGTERM)    # anche lo «sleep»
        except OSError:
            pass

    @Slot(bool)
    def rispondiRitorno(self, bene):
        if not self._ritorno:
            return
        p, comandi = self._ritorno
        self._ritorno = None
        self._ferma(p)
        if not bene:
            subprocess.Popen(["kscreen-doctor"] + comandi, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    @Slot()
    def ritornoScaduto(self):
        self._ritorno = None                    # ci ha pensato il processo a parte

    @Slot(bool)
    def ascoltaTasti(self, on):
        """Mentre si registra una scorciatoia, quelle di sistema tacciono. Un processo a parte le riaccende comunque
        dopo 12 secondi: se la finestra si chiude male, la tastiera non resta senza scorciatoie."""
        riaccendi = ["busctl", "--user", "call", "org.kde.kglobalaccel", "/kglobalaccel", "org.kde.KGlobalAccel", "blockGlobalShortcuts", "b"]
        if self._tasti:
            self._ferma(self._tasti)            # quello di prima riaccenderebbe a metà della registrazione nuova
            self._tasti = None
        if on:
            self._tasti = subprocess.Popen(["sh", "-c", 'sleep 12; exec "$@"', "tasti"] + riaccendi + ["false"], start_new_session=True,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(riaccendi + ["true" if on else "false"], capture_output=True, timeout=3)

    def _copia(self, testo):
        from PySide6.QtGui import QGuiApplication
        QGuiApplication.clipboard().setText(testo)

    @Slot(str)
    def copia(self, testo):
        self._copia(testo)
        self.avviso.emit(trad("Copiato."), True)
