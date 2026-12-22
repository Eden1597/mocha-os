"""Oggetto QML `places`: suggerimenti di citta' per il meteo (mochaglass-widgets/code/weather.py search)."""
import json
import os
import subprocess
import threading

from PySide6.QtCore import QObject, Property, Signal, Slot

WEATHER = os.path.expanduser("~/.local/share/mochaglass-widgets/code/weather.py")


def search(text, run=subprocess.run):
    if len(text.strip()) < 2:
        return []
    try:
        r = run(["python3", WEATHER, "search", text.strip()], capture_output=True, text=True, timeout=20)
        return json.loads(r.stdout or "[]")
    except (OSError, ValueError, subprocess.SubprocessError):
        return []


class PlaceBackend(QObject):
    changed = Signal()
    _done = Signal(str, "QVariantList")

    def __init__(self):
        super().__init__()
        self._q, self._res, self._busy = "", [], False
        self._done.connect(self._set)

    def _set(self, q, res):
        if q == self._q:
            self._res, self._busy = res, False
            self.changed.emit()

    @Property("QVariantList", notify=changed)
    def results(self):
        return self._res

    @Property(bool, notify=changed)
    def busy(self):
        return self._busy

    @Slot(str)
    def search(self, text):
        self._q, self._busy = text, True
        self.changed.emit()
        threading.Thread(target=lambda: self._done.emit(text, search(text)), daemon=True).start()
