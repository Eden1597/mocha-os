"""Oggetto QML `chk` per la pagina Check-up di Mocha Studio (logica in checkup_bridge.py)."""
import threading

from PySide6.QtCore import QObject, Property, Signal, Slot

import checkup_bridge as B
import os
import sys
sys.path.append(os.path.abspath(__file__ + "/../../mochaglass-lingue"))
from lingua import trad  # noqa: E402


class CheckBackend(QObject):
    changed = Signal()
    _done = Signal("QVariant")

    def __init__(self):
        super().__init__()
        self._r = {"summary": {}, "items": [], "changes": []}
        self._busy = False
        self._done.connect(self._set)

    def _set(self, r):
        self._r, self._busy = r, False
        self.changed.emit()

    def _bg(self, fn):
        if self._busy:
            return
        self._busy = True
        self.changed.emit()
        threading.Thread(target=lambda: self._done.emit(fn()), daemon=True).start()

    @Property("QVariantMap", notify=changed)
    def report(self):
        return self._r

    @Property(bool, notify=changed)
    def busy(self):
        return self._busy

    @Property(str, notify=changed)
    def headline(self):
        return trad("Controllo in corso…") if self._busy and not self._r["items"] else B.headline(self._r.get("summary", {}))

    @Slot()
    def refresh(self):
        self._bg(B.report)

    @Property(bool, notify=changed)
    def notify(self):
        return bool(self._r.get("notify", True))

    @Slot(bool)
    def setNotify(self, on):
        B.set_notify(on)
        self._r = {**self._r, "notify": on}
        self.changed.emit()

    @Slot()
    def repair(self):
        self._bg(lambda: (B.repair(), B.report())[1])
