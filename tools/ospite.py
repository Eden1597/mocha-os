"""La finestra «Strumenti»: una sola per tutti, con la colonna per passare dall'uno all'altro (qml/Strumenti.qml).

Ogni strumento resta com'era: `mt.py NOME` chiama il suo main(), che prepara `api` e chiama core.run("Nome", api).
Se il file QML è in PAGINE, core.run lo monta qui dentro invece di aprire una finestra.
Una finestra sola: il secondo `mt.py NOME` passa la richiesta a quella già aperta ed esce.
"""
import importlib
import json
import os
import socket
import sys
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

# file QML -> comando di mt.py
PAGINE = {"Today": "oggi", "Salute": "salute", "Telefono": "telefono", "Cattura": "cattura", "Appunti": "appunti", "Notes": "note",
          "Cleanup": "pulizia", "Slow": "lento", "Custodia": "custodia", "Driver": "driver", "Ripristina": "ripristina",
          "Windows": "windows", "Benessere": "benessere", "Week": "tempo"}
# comando, nome, icona, altre parole per trovarlo
VOCI = [("oggi", trad("Giornata"), "oggi", trad("oggi impegni calendario musica riprendi")),
        ("salute", trad("Salute"), "salute", trad("controllo stato problemi pc")),
        ("telefono", trad("Telefono"), "ponte", trad("iphone android messaggi file webcam schermo")),
        ("cattura", trad("Cattura"), "cattura", trad("schermata foto video testo colore schermo")),
        ("appunti", trad("Appunti"), "appunti", trad("copia incolla frasi")),
        ("note", trad("Note"), "note", trad("promemoria cose da fare elenco")),
        ("pulizia", trad("Pulizia"), "pulizia", trad("spazio disco cestino cache mappa")),
        ("lento", trad("Perché è lento?"), "lento", trad("velocità processore memoria rete")),
        ("custodia", trad("Custodia"), "custodia", trad("copie backup versioni disco")),
        ("driver", trad("Driver"), "driver", trad("dispositivi stampante controller wifi")),
        ("ripristina", trad("Ripristina"), "ripristina", trad("ripara torna indietro salva mocha")),
        ("windows", trad("Programmi Windows"), "windows", "exe msi wine"),
        ("benessere", trad("Acqua e pause"), "benessere", trad("bicchiere riposo")),
        ("tempo", trad("Tempo d'uso"), "tempo", trad("settimana app usate"))]
RESTANO = {"telefono"}               # col servizio e il nome sul bus: si montano una volta sola


def presa():
    return os.path.join(os.environ.get("XDG_RUNTIME_DIR") or "/nessuna", "mocha-strumenti.sock")


def passa(comando, args, percorso=None):
    """True se la finestra già aperta ha preso la richiesta."""
    m = {"cmd": comando, "args": [os.path.abspath(a) if os.path.exists(a) else a for a in args],
         "gettone": os.environ.get("XDG_ACTIVATION_TOKEN", "")}
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
            s.settimeout(2)
            s.connect(percorso or presa())
            s.sendall(json.dumps(m).encode() + b"\n")
            return s.recv(8).startswith(b"si")
    except OSError:
        return False


def crea(app, eng):
    from PySide6.QtCore import Property, QObject, Qt, QTimer, QUrl, Signal, Slot
    from PySide6.QtNetwork import QLocalServer
    from PySide6.QtQml import QQmlComponent, QQmlContext, QJSValue
    import core

    class Ospite(QObject):
        cambiata = Signal()
        nomiCambiati = Signal()                             # la lingua è cambiata

        def __init__(self):
            super().__init__(app)
            self.pagine, self.ora, self.win, self.fini, self.server, self.usati = {}, "", None, [], None, []
            self.restano = []                               # le chiusure di chi resta montato
            self.sotto = None                               # finestra chiusa con un lavoro a metà: finisce nascosta, poi si esce

        # ---- per il QML
        @Property("QVariantList", notify=nomiCambiati)
        def voci(self):
            return [{"id": i, "title": n, "icon": "mochaglass-" + ic, "parole": p} for i, n, ic, p in VOCI]

        @Property(str, notify=cambiata)
        def corrente(self):
            return self.ora

        @Property(str, notify=cambiata)
        def titolo(self):
            p = self.pagine.get(self.ora)
            return p["item"].property("title") if p else trad("Strumenti")

        @Slot(str, result=bool)
        def vai(self, comando):
            """Passa a uno strumento: quello che era rimasto a metà si ritrova, gli altri ripartono con dati freschi."""
            if comando == self.ora and not self._sul_file(comando):
                return True
            if comando in self.pagine and not self._sul_file(comando):
                self._scambia(comando)
                return True
            return self._avvia(comando, [])

        def lingua_cambiata(self):
            """I nomi nella colonna subito; lo strumento aperto si rilegge nella stessa finestra, se non sta lavorando o scrivendo."""
            self.nomiCambiati.emit()
            i = self.pagine[self.ora]["item"] if self.ora in self.pagine else None
            if i and self.ora not in RESTANO and not i.property("occupato") and not i.property("suUnFile"):
                self._avvia(self.ora, [])
            self.cambiata.emit()

        def _sul_file(self, comando):
            i = self.pagine[comando]["item"] if comando in self.pagine else None
            return bool(i and i.property("suUnFile") and not i.property("occupato"))

        @Slot(str)
        def davanti(self, titolo):
            """Uno strumento chiede di mostrarsi: anche se intanto se ne guarda un altro."""
            for k, p in self.pagine.items():
                if p["item"].property("title") == titolo and k != self.ora:
                    self._scambia(k)
                    break
            self.mostra()

        @Slot(result=bool)
        def puoiChiudere(self):
            if self.win.isVisible():
                for k, p in self.pagine.items():
                    f = p["item"].property("puoiChiudere")
                    if isinstance(f, QJSValue) and f.isCallable() and f.call().toBool() is False:
                        self._scambia(k)
                        return False
            al_lavoro = self._al_lavoro()
            if not al_lavoro:
                return True
            if self.sotto is None:                          # prima erano finestre separate: chiuderne una non ferma le altre
                self._sotto(al_lavoro)
            return False

        def _al_lavoro(self):
            return [p["item"].property("title") for p in self.pagine.values() if p["item"].property("occupato") and not p["item"].property("attendeTe")]

        def _sotto(self, chi):
            app.setQuitOnLastWindowClosed(False)
            self.win.setVisible(False)
            for f in self.fini[:]:                          # chi chiude per incollare o disegnare lo fa adesso
                if f not in self.restano:
                    self.fini.remove(f)
                    f(0)
            core.notify(trad("%s continua") % trad(" e ").join(chi), trad("Finisce anche a finestra chiusa."))
            self.sotto = QTimer(self)
            self.sotto.setInterval(400)

            def guarda():
                if not self._al_lavoro():
                    self.sotto.stop()
                    core.notify(trad("%s: ho finito") % trad(" e ").join(chi), trad("Apri lo strumento per vedere com'è andata."))
                    app.quit()
            self.sotto.timeout.connect(guarda)
            self.sotto.start()

        def _risali(self):
            if self.sotto is not None:
                self.sotto.stop()
                self.sotto = None
                app.setQuitOnLastWindowClosed(True)

        # ---- per core.run
        def _avvia(self, comando, args):
            import mt
            try:
                importlib.import_module("tools." + mt.TOOLS[comando]).main(comando, list(args))
            except (Exception, SystemExit) as e:           # uno strumento che non parte non porta giù gli altri
                print("strumenti:", comando, repr(e), file=sys.stderr)
            return self.ora == comando

        def monta(self, qml, api, props, fine):
            comando = PAGINE[qml]
            comp = QQmlComponent(eng, QUrl.fromLocalFile(os.path.join(core.HERE, "qml", qml + ".qml")))
            if comp.isError():
                print("\n".join(e.toString() for e in comp.errors()), file=sys.stderr)
                return False
            ctx = QQmlContext(eng.rootContext())
            if api is not None:
                api.setParent(app)
                ctx.setContextProperty("api", api)
            for k, v in (props or {}).items():
                ctx.setContextProperty(k, v)
            posto = self.win.property("posto")
            it = comp.beginCreate(ctx)
            if it is None:
                print("\n".join(e.toString() for e in comp.errors()), file=sys.stderr)
                return False
            it.setParentItem(posto)
            it.setSize(posto.size())
            posto.widthChanged.connect(lambda i=it: self._misura(i))
            posto.heightChanged.connect(lambda i=it: self._misura(i))
            vecchia = self.pagine.pop(comando, None)
            self.pagine[comando] = {"item": it, "ctx": ctx, "comp": comp, "api": api, "fine": fine}
            if vecchia:
                self._smonta(vecchia)
            self._scambia(comando)
            comp.completeCreate()
            self.cambiata.emit()                            # ora il titolo c'è
            if fine:
                if comando in RESTANO:
                    self.restano.append(fine)
                    self.fini.append(fine)
                else:
                    self.fini.insert(0, fine)
            return True

        def _misura(self, i):
            import shiboken6
            if shiboken6.isValid(i):
                i.setSize(self.win.property("posto").size())

        def _scambia(self, comando):
            prima = self.pagine.get(self.ora) if self.ora != comando else None
            if prima:
                if self.ora in RESTANO or prima["item"].property("occupato"):
                    prima["item"].setVisible(False)
                else:
                    self.pagine.pop(self.ora)
                    self._smonta(prima)
            self.ora = comando
            self.pagine[comando]["item"].setVisible(True)
            self.pagine[comando]["item"].forceActiveFocus()
            self.cambiata.emit()

        def _smonta(self, p):
            if hasattr(p["api"], "smetti"):
                p["api"].smetti()
            self.usati.append(p["api"])                     # un filo può ancora scrivergli: resta vivo, ma non lo ascolta più nessuno
            p["item"].setVisible(False)
            p["item"].setParentItem(None)
            p["item"].deleteLater()
            p["ctx"].deleteLater()

        def mostra(self):
            self._risali()
            w = self.win
            if w.windowStates() & Qt.WindowState.WindowMinimized:
                w.setWindowStates(w.windowStates() & ~Qt.WindowState.WindowMinimized)
            if not w.isVisible():
                w.show()
            w.raise_()
            w.requestActivate()

        def mostra_se_vuole(self):
            if self.pagine[self.ora]["item"].property("mostrata"):
                self.mostra()

        # ---- una finestra sola
        def ascolta(self):
            self.server = QLocalServer(self)
            self.server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
            self.server.newConnection.connect(self._arrivo)
            if not self.server.listen(presa()):
                # il file di una finestra finita male: qui non risponde nessuno, si toglie. Se invece risponde, resta sua
                try:
                    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
                        s.settimeout(0.5)
                        s.connect(presa())
                        return
                except OSError:
                    QLocalServer.removeServer(presa())
                    self.server.listen(presa())

        def _arrivo(self):
            c = self.server.nextPendingConnection()

            def leggi():
                if not c.canReadLine():
                    return
                try:
                    m = json.loads(bytes(c.readLine().data()))
                    ok = self._richiesta(m)
                except (ValueError, KeyError, TypeError):
                    ok = False
                c.write(b"si\n" if ok else b"no\n")
                c.flush()
                c.disconnectFromServer()
            c.readyRead.connect(leggi)
            c.disconnected.connect(c.deleteLater)
            leggi()

        def _richiesta(self, m):
            comando, args = m["cmd"], [str(a) for a in m["args"]]
            if comando not in PAGINE.values() or not (self.win.isVisible() or self.sotto):       # nascosta da uno strumento che sta finendo: non è più una finestra
                return False
            p = self.pagine.get(comando)
            if args and p and p["item"].property("occupato"):
                return False                                                     # il file nuovo merita la sua finestra
            if m.get("gettone"):
                os.environ["XDG_ACTIVATION_TOKEN"] = m["gettone"]

            def fai():
                if args and comando not in RESTANO or not p or self._sul_file(comando) \
                        or self.sotto and comando not in RESTANO and not p["item"].property("occupato"):      # la sua chiusura è già stata fatta: riparte da capo
                    self._avvia(comando, args)
                else:
                    self._scambia(comando)
                self.mostra()
            QTimer.singleShot(0, fai)
            return True

    return Ospite()
