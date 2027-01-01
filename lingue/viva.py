"""La lingua che cambia con le finestre aperte: la usano gli strumenti e l'isola (tools/core.py).

Chi cambia la lingua chiama lingua.annota(); ogni programma aperto se ne accorge da qui, rifà le sue costanti
(lingua.aggiorna) e riscrive i testi del QML: basta Qt.uiLanguage, che Lingua.t() legge a ogni frase.
"""
import os
import re

import lingua
from PySide6.QtCore import QFileSystemWatcher, QObject


def codice():
    """La lingua di adesso come la vuole Lingua.js («de_DE»), o "" se è ancora quella dell'accesso."""
    c = os.environ.get("LANG", "").split(".")[0].split("@")[0]
    return c if lingua.CAMBIATA and re.fullmatch(r"[a-z]{2,3}_[A-Z]{2}", c) else ""


class Viva(QObject):
    def __init__(self, motore, dopo=None):
        """dopo: che cosa rileggere quando i testi scritti in Python sono già nella lingua nuova."""
        super().__init__(motore)
        self.motore, self.dopo = motore, dopo
        if codice():
            motore.setUiLanguage(codice())
        segno = lingua.segno()
        self.guardia = QFileSystemWatcher(self)
        if segno:
            try:
                os.makedirs(os.path.dirname(segno), exist_ok=True)
                self.guardia.addPath(os.path.dirname(segno))
            except OSError:
                pass
        self.guardia.directoryChanged.connect(self.guarda)

    def guarda(self, *_):
        if not lingua.aggiorna():
            return
        if codice():
            self.motore.setUiLanguage(codice())                 # i testi del QML
        if self.dopo:
            self.dopo()                                         # quelli che arrivano da Python
