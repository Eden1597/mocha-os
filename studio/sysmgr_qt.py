"""Oggetto QML `sysm` per la sezione "Store e avvio" di Mocha Studio (logica in sysmgr.py)."""
import os
import threading

from PySide6.QtCore import QObject, Property, QProcess, QTimer, Signal, Slot
from PySide6.QtGui import QGuiApplication

import sysmgr as M
import sys
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import trad  # noqa: E402


class SysBackend(QObject):
    changed = Signal()
    _ready = Signal(str, "QVariant")      # (chiave, valore) dai thread

    def __init__(self):
        super().__init__()
        self._counts = dict(rpm=0, flatpak=0, offline=0, error="")
        self._checking = False
        self._snaps_ready, self._snaps = False, []
        self._boot = dict(installed=False, accent="", current="", stale=False)
        self._widget = False
        self._busy = ""
        self._status = ""
        self._ready.connect(self._set)
        QTimer.singleShot(0, self.refresh)

    # ---- thread -> interfaccia
    def _bg(self, key, fn):
        threading.Thread(target=lambda: self._ready.emit(key, fn()), daemon=True).start()

    def _set(self, key, val):
        if key == "counts":
            self._counts, self._checking = val, False
        elif key == "snaps":
            self._snaps_ready, self._snaps = val
        elif key == "boot":
            self._boot = val
        elif key == "widget":
            self._widget = val
        elif key == "status":
            self._busy, self._status = "", val
            self.refresh()
        self.changed.emit()

    def _say(self, text):
        self._status = text
        self.changed.emit()

    # ---- proprieta'
    @Property("QVariantMap", notify=changed)
    def counts(self):
        return self._counts

    @Property(bool, notify=changed)
    def checking(self):
        return self._checking

    @Property(bool, notify=changed)
    def snapsReady(self):
        return self._snaps_ready

    @Property("QVariantList", notify=changed)
    def snaps(self):
        return self._snaps

    @Property("QVariantMap", notify=changed)
    def boot(self):
        return self._boot

    @Property(bool, notify=changed)
    def widgetOn(self):
        return self._widget

    @Property(str, notify=changed)
    def busy(self):
        return self._busy

    @Property(str, notify=changed)
    def status(self):
        return self._status

    @Property(str, constant=True)
    def bootCmd(self):
        return M.BOOT_SETUP_CMD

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
    def snapCmd(self):
        return M.SNAP_SETUP_CMD

    # ---- azioni
    @Slot()
    def refresh(self):
        self._bg("snaps", M.snapshots)
        self._bg("boot", M.boot_state)
        self._bg("widget", M.widget_present)
        self.checkUpdates()

    @Slot()
    def checkUpdates(self):
        if self._checking:
            return
        self._checking = True
        self.changed.emit()
        self._bg("counts", M.update_counts)

    @Slot()
    def openStore(self):
        env = dict(os.environ, MOCHASTORE_PAGE="updates")
        p = QProcess(self)
        p.setProcessEnvironment(_env(env))
        p.setProgram("python3")
        p.setArguments([os.path.join(M.STORE_DIR, "store.py")])
        p.startDetached()

    @Slot(bool)
    def setWidget(self, on):
        self._widget = on
        self.changed.emit()
        self._bg("widget", lambda: (M.set_widget(on), M.widget_present())[1])

    @Slot()
    def snapshotNow(self):
        self._busy = "snapshot"
        self._say(trad("Creo la snapshot…"))
        self._bg("status", lambda: trad("Snapshot creata.") if M.snapshot_now() else trad("Snapshot non riuscita."))

    @Slot()
    def openSnapshots(self):
        QProcess.startDetached("btrfs-assistant-launcher", [])

    @Slot()
    def regenerateBoot(self):
        self._busy = "boot"
        self._say(trad("Ridisegno il tema di avvio con l'accento attuale…"))
        self._bg("status", lambda: (trad("Tema rigenerato: per installarlo copia il comando e lancialo nel terminale.")
                                    if M.regenerate_boot() else trad("Rigenerazione non riuscita.")))

    @Slot(str)
    def copy(self, text):
        QGuiApplication.clipboard().setText(text)
        self._say(trad("Comando copiato: incollalo nel terminale (ti chiederà la password)."))


def _env(d):
    from PySide6.QtCore import QProcessEnvironment
    e = QProcessEnvironment()
    for k, v in d.items():
        e.insert(k, v)
    return e
