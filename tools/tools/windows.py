"""Programmi Windows: elenco, Apri, Disinstalla, Apri cartella, un exe trascinato, cartelle permesse, attivazione di Wine.

  mt.py windows [FILE]          la finestra; con un file, chiede se aprirlo
  mt.py windows --togli ID      la finestra, già sulla domanda per disinstallare

Tutto il lavoro lo fa mochaglass-windows/win.py.
"""
import importlib.util
import json
import os
import re
import subprocess
import sys
import threading

import core
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

WIN = os.path.join(core.HOME, ".local/share/mochaglass-windows/win.py")


def motore():
    s = importlib.util.spec_from_file_location("mocha_win", WIN)
    m = importlib.util.module_from_spec(s)
    prima, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    s.loader.exec_module(m)
    sys.dont_write_bytecode = prima
    return m


def umano(n):
    return ("%.1f GB" % (n / 1e9)).replace(".", ",") if n >= 1e9 else "%d MB" % round(n / 1e6) if n >= 1e6 else "%d KB" % max(1, round(n / 1e3)) if n else ""


def avanzamento(riga):
    """Dalle righe di dnf («[ 12/345] nome…») a (12, 345)."""
    m = re.match(r"\s*\[\s*(\d+)/\s*(\d+)\]", riga)
    return (int(m.group(1)), int(m.group(2))) if m and int(m.group(2)) else None


def main(cmd, args):
    from PySide6.QtCore import QObject, Signal, Slot
    from PySide6.QtGui import QGuiApplication
    win = motore()
    togli = args[args.index("--togli") + 1] if "--togli" in args[:-1] else ""
    file = "" if togli else next((os.path.abspath(a) for a in args if not a.startswith("--")), "")

    class Api(QObject):
        stato = Signal("QVariantMap")
        scheda = Signal("QVariantMap")
        passo = Signal(str, float)              # cosa sto facendo, quanto manca (−1: non si sa)
        aperto = Signal("QVariantMap")          # un file ha finito: {nuovi} o {errore}
        tolto = Signal("QVariantMap")
        attivato = Signal(bool, str)
        esito = Signal(str, bool)

        def _via(self, f, *a, fallito=None):
            """In un altro filo. «fallito» dice come finisce un lavoro che la finestra sta aspettando."""
            def no(t):
                fallito(t) if fallito else self.esito.emit(t, False)

            def lavora():
                try:
                    f(*a)
                except win.Errore as e:
                    no(str(e))
                except Exception as e:
                    print("Programmi Windows:", repr(e), file=sys.stderr)
                    no(trad("Qualcosa non ha funzionato. Chiudi la finestra e riprova."))
            threading.Thread(target=lavora, daemon=True).start()

        def _stato(self, sinc=False, cambiate=False):
            wine = win.c_e_wine()
            pp = (win.sincronizza() if sinc and wine else win.programmi()) if win.pronto() or win.carica(win.F_STATO, {}).get("portatili") else []
            for p in pp:
                d = [x for x in (p["versione"], p["editore"], umano(p["peso"])) if x]
                p["dettaglio"] = trad("Il file non c'è più: era in %s") % os.path.dirname(p["avvio"]) if p.get("manca") else " · ".join(d) or (
                    trad("Portatile, senza installazione") if p["tipo"] == "portatile" else trad("Programma Windows"))
            self.stato.emit({"wine": wine, "programmi": pp, "cartelle": win.cartelle(), "aperti": len(win.aperti()), "cambiate": cambiate})

        @Slot(result=str)
        def fileIniziale(self):
            return file

        @Slot(result=str)
        def daTogliere(self):
            return togli

        @Slot()
        def carica(self):
            self._via(self._stato, True)

        @Slot(str)
        def guarda(self, u):
            from PySide6.QtCore import QUrl
            p = QUrl(u).toLocalFile() if u.startswith("file:") else u

            self._via(self._scheda, p)

        def _scheda(self, p):
            s = win.scheda(p)
            s["pesoTesto"] = umano(s["peso"])
            s["aperti"] = len(win.aperti())
            self.scheda.emit(s)

        @Slot()
        def scegli(self):
            from PySide6.QtWidgets import QFileDialog
            p, _ = QFileDialog.getOpenFileName(None, trad("Scegli un programma Windows"), next((x["percorso"] for x in win.cartelle() if x["id"] == "DOWNLOAD"), core.HOME),
                                               trad("Programmi Windows (*.exe *.EXE *.msi *.MSI *.zip *.lnk)"))
            if p:
                self.guarda(p)

        def _figlio(self, *a):
            """Una riga JSON alla volta dal processo che lavora. -> l'ultima"""
            p = subprocess.Popen([sys.executable, WIN] + list(a), stdout=subprocess.PIPE, stdin=subprocess.DEVNULL, text=True, start_new_session=True)
            ult = {}
            for r in p.stdout:
                try:
                    ult = json.loads(r)
                except ValueError:
                    continue
                if "passo" in ult:
                    self.passo.emit(ult["passo"], -1)
            p.wait()
            return ult if "passo" not in ult and ult else {"errore": trad("Qualcosa si è interrotto. Riprova.")}

        @Slot(str)
        def apri(self, p):
            def f():
                win.fidati(p)
                r = self._figlio("_apri", p)
                self._stato()
                self.aperto.emit(r)
            self._via(f, fallito=lambda t: self.aperto.emit({"errore": t}))

        @Slot(str, result=bool)
        def avviaEChiudi(self, p):
            """Un programma da usare così com'è: parte e questa finestra non serve più."""
            if not win.pronto():            # la prima volta ci pensa la finestra, che dice cosa succede
                return False
            win.fidati(p)
            subprocess.Popen([sys.executable, WIN, "run", p], start_new_session=True, stdin=subprocess.DEVNULL)
            return True

        @Slot(str)
        def tieni(self, p):
            def f():
                x = win.aggiungi_portatile(p)
                self._stato()
                self.esito.emit(trad("«%s» è nell'elenco e nel menu.") % x["nome"], True)
            self._via(f)

        @Slot(str)
        def avvia(self, ident):
            def f():
                p = win.trova(ident)
                if p:
                    self.esito.emit(trad("Apro «%s»…") % p["nome"], True)
                    win.avvia_programma(p)
                    self._stato()
            self._via(f)

        @Slot(str)
        def cartella(self, p):
            subprocess.Popen(["xdg-open", p], start_new_session=True)

        @Slot()
        def tutte(self):
            os.makedirs(win.VISTA, exist_ok=True)
            subprocess.Popen(["xdg-open", win.VISTA], start_new_session=True)

        @Slot(str)
        def disinstalla(self, ident):
            def f():
                r = self._figlio("_togli", ident)
                if r.get("resti"):
                    r["pesoTesto"] = umano(win.peso(r["resti"]))
                self._stato()
                self.tolto.emit(r)
            self._via(f, fallito=lambda t: self.tolto.emit({"errore": t}))

        @Slot(str)
        def cestina(self, p):
            def f():
                win.cestina(p)
                self.esito.emit(trad("Spostata nel Cestino."), True)
            self._via(f)

        # ---- cartelle
        def _cartelle(self, f, *a):
            def g():
                f(*a)
                self._stato(cambiate=True)
            self._via(g)

        @Slot(str, bool)
        def cambia(self, ident, on):
            self._cartelle(win.cambia_cartella, ident, on)

        @Slot(str)
        def dimentica(self, ident):
            self._cartelle(win.togli_cartella, ident)

        @Slot(str)
        def permetti(self, p):
            """La cartella di questo file, poi di nuovo la sua scheda."""
            def f():
                win.aggiungi_cartella(os.path.dirname(p))
                win.chiudi_tutto()          # il recinto nasce con le sue cartelle: per vederne una nuova va riaperto
                self._stato()
                self._scheda(p)
            self._via(f)

        @Slot()
        def scegliCartella(self):
            from PySide6.QtWidgets import QFileDialog
            p = QFileDialog.getExistingDirectory(None, trad("Scegli una cartella da mostrare ai programmi Windows"), core.HOME)
            if p:
                self._cartelle(win.aggiungi_cartella, p)

        @Slot()
        def chiudiTutto(self):
            def f():
                win.chiudi_tutto()
                self._stato()
                self.esito.emit(trad("Programmi Windows chiusi. Alla prossima apertura valgono le nuove scelte."), True)
            self._via(f)

        @Slot()
        def configura(self):
            subprocess.Popen([sys.executable, WIN, "configura"], start_new_session=True, stdin=subprocess.DEVNULL)

        @Slot()
        def store(self):
            subprocess.Popen(["python3", os.path.join(core.HOME, ".local/share/mochaglass-store/store.py")], start_new_session=True)

        # ---- Wine
        @Slot()
        def attiva(self):
            QGuiApplication.setQuitOnLastWindowClosed(False)      # chiusa la finestra, l'installazione va avanti e poi si esce
            def f():
                self.passo.emit(trad("Aspetto la tua password…"), -1)
                try:
                    p = subprocess.Popen(["pkexec", "/bin/bash", "-c", win.ATTIVA], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                except OSError:
                    return self.attivato.emit(False, trad("Non trovo il programma che chiede la password. Aggiorna il PC e riprova."))
                righe = []
                for r in p.stdout:
                    righe = (righe + [r.strip()])[-40:]
                    a = avanzamento(r)
                    self.passo.emit(trad("Scarico e installo…"), a[0] / a[1] if a else -1)
                c = p.wait()
                if c in (126, 127):
                    return self.attivato.emit(False, trad("Serve la tua password per continuare. Premi di nuovo «Attiva»."))
                if c or not win.c_e_wine():
                    print("\n".join(righe), file=sys.stderr)
                    rete = re.search(r"resolve|curl|mirror|connect|timed out|risolvere", " ".join(righe), re.I)
                    return self.attivato.emit(False, trad("Il PC non riesce a scaricare. Controlla la rete e riprova.") if rete else trad("L'installazione si è fermata. Aggiorna il PC da Mocha Store e riprova."))
                win.dopo_attivazione()
                self.passo.emit(trad("Preparo l'ambiente Windows…"), -1)
                try:
                    win.prepara()
                    win.sincronizza()
                except win.Errore as e:
                    return self.attivato.emit(False, str(e))
                self._stato()
                self.attivato.emit(True, "")
            self._via(f, fallito=lambda t: self.attivato.emit(False, t))

        @Slot(bool, str)
        def finito(self, *_):
            QGuiApplication.setQuitOnLastWindowClosed(True)

    api = Api()
    api.attivato.connect(api.finito)
    return core.run("Windows", api)
