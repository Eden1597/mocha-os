"""Oggetto QML `sic` per la sezione «Sicurezza e rete» di Mocha Studio (logica in sicurezza.py)."""
import threading

from PySide6.QtCore import QObject, Property, QProcess, QTimer, Signal, Slot
from PySide6.QtGui import QGuiApplication

import sicurezza as S
import os
import sys
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import trad  # noqa: E402

NOMI = {"adblock": trad("Blocco pubblicità"), "consentiti": trad("Siti consentiti"), "firewall": trad("Firewall"), "telefono": trad("Telefono"),
        "airplay": "AirPlay", "ssh": trad("Accesso remoto"), "aggiornamenti": trad("Aggiornamenti automatici")}


class SicBackend(QObject):
    changed = Signal()
    _ready = Signal(str, "QVariant")

    def __init__(self):
        super().__init__()
        self._stato = {}
        self._busy = ""
        self._msg = ""
        self._ready.connect(self._set)
        QTimer.singleShot(0, self.refresh)

    def _bg(self, key, fn):
        threading.Thread(target=lambda: self._ready.emit(key, fn()), daemon=True).start()

    def _set(self, key, val):
        if key == "stato":
            self._stato = val
        elif key == "fatto":
            ok, msg, nome = val
            self._busy = ""
            self._msg = (nome + trad(": fatto.")) if ok else (nome + ": " + msg)
            self.refresh()
        self.changed.emit()

    @Property("QVariantMap", notify=changed)
    def stato(self):
        return self._stato

    @Property(str, notify=changed)
    def busy(self):
        return self._busy

    @Property(str, notify=changed)
    def msg(self):
        return self._msg

    @Property(bool, constant=True)
    def amministra(self):
        """Questo utente può usare la password di sistema? (gruppo wheel)"""
        import grp
        import os
        try:
            return grp.getgrnam("wheel").gr_gid in os.getgroups()
        except KeyError:
            return True

    @Property(str, constant=True)
    def setupCmd(self):
        return S.SETUP_CMD

    @Slot()
    def refresh(self):
        self._bg("stato", S.stato)

    def _cambia(self, args):
        if self._busy:
            return
        self._busy = args[0]
        self._msg = trad("Un momento… (la finestra della password potrebbe comparire)")
        self.changed.emit()
        nome = NOMI.get(args[0], args[0])
        self._bg("fatto", lambda: list(S.cambia(args)) + [nome])

    @Slot(str, str)
    def imposta(self, cosa, valore):
        self._cambia([cosa, valore])

    @Slot(str, result=str)
    def consenti(self, testo):
        """Salva l'elenco dei siti consentiti; restituisce quelli scartati (non validi), da mostrare."""
        ok, bad = S.pulisci_domini(testo)
        self._cambia(["consentiti"] + ok)
        return ", ".join(bad)

    @Slot()
    def apriBackup(self):
        QProcess.startDetached("deja-dup", [])

    @Slot()
    def backupOra(self):
        QProcess.startDetached("deja-dup", ["--backup"])
        self._msg = trad("Backup avviato: Déjà Dup mostra l'avanzamento.")
        self.changed.emit()

    @Slot(str)
    def copy(self, text):
        QGuiApplication.clipboard().setText(text)
        self._msg = trad("Comando copiato: incollalo nel terminale (ti chiederà la password).")
        self.changed.emit()
