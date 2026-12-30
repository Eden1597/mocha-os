#!/usr/bin/python3
"""Mocha Store — avvio dell'applicazione."""
import os
import subprocess
import sys
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from PySide6.QtCore import QSize, QTimer, QUrl  # noqa: E402
from PySide6.QtGui import QGuiApplication, QIcon  # noqa: E402
from PySide6.QtQml import QQmlApplicationEngine  # noqa: E402
from PySide6.QtQuickControls2 import QQuickStyle  # noqa: E402

from mochastore.backend import Backend  # noqa: E402


def main():
    app = QGuiApplication(sys.argv)
    app.setApplicationName("Mocha Store")
    app.setDesktopFileName("mochaglass-store")
    from mochastore import single
    if not os.environ.get("MOCHASTORE_SHOT") and single.already_running("mocha-store"):
        return 0  # e' gia' aperto: l'altra finestra viene in primo piano (prima se ne apriva un'altra da ~500 MB)
    app.setWindowIcon(QIcon.fromTheme("mochaglass-store", QIcon(str(Path(__file__).resolve().parent / "icons" / "mochaglass-store.svg"))))
    stile = os.path.join(os.path.dirname(HERE), "mochaglass-tools", "qml", "MochaStile")
    nostro = os.path.isdir(stile) and "--stile-kde" not in sys.argv
    QQuickStyle.setStyle("MochaStile" if nostro else "org.kde.desktop")     # i controlli di Mocha OS, non quelli di KDE
    backend = Backend()
    engine = QQmlApplicationEngine()
    engine.addImportPath(os.path.join(os.path.dirname(HERE), "mochaglass-tools", "qml"))   # colori comuni
    engine.rootContext().setContextProperty("store", backend)
    try:                                                  # «Lentezza animazioni», come in Studio: 1,25 è il valore di serie, 0 = spente
        r = subprocess.run(["kreadconfig6", "--file", "kdeglobals", "--group", "KDE", "--key", "AnimationDurationFactor", "--default", "1.25"],
                           capture_output=True, text=True, timeout=3)
        lento = max(0.0, min(4.0, float(r.stdout))) / 1.25
    except (ValueError, OSError, subprocess.SubprocessError):
        lento = 1.0
    engine.rootContext().setContextProperty("animFactor", lento)
    sys.path.append(os.path.join(os.path.dirname(HERE), "mochaglass-tools"))
    from PySide6.QtQuick import QQuickImageProvider, QQuickWindow

    class Icone(QQuickImageProvider):                     # le icone dei componenti Mocha (menu del tasto destro)
        def __init__(self):
            super().__init__(QQuickImageProvider.Pixmap)

        def requestPixmap(self, nome, _size, chiesta):
            return QIcon.fromTheme(nome).pixmap(chiesta if chiesta.width() > 0 else QSize(48, 48))

    engine.addImageProvider("icon", Icone())
    from sfocato import Vetri
    vetri = Vetri(app)                              # sfondo sfocato da KWin, come kitty
    engine.rootContext().setContextProperty("vetri", vetri)
    engine.rootContext().setContextProperty("iconeSubito", True)      # vedi Ico.qml
    QQuickWindow.setDefaultAlphaBuffer(True)
    engine.load(QUrl.fromLocalFile(os.path.join(HERE, "qml", "Main.qml")))
    if not engine.rootObjects():
        if nostro:                                       # un aggiornamento di Qt ha rotto un controllo: meglio quelli di KDE che niente
            os.execv(sys.executable, [sys.executable, os.path.abspath(__file__), "--stile-kde"] + sys.argv[1:])
        return 1
    def front(_msg):
        w = engine.rootObjects()[0]
        w.show(); w.raise_(); w.requestActivate()
    app._single = single.serve("mocha-store", front, app)
    shot = os.environ.get("MOCHASTORE_SHOT")
    if shot:
        win = engine.rootObjects()[0]

        def grab():
            win.grabWindow().save(shot)
            app.exit(0)
        QTimer.singleShot(int(os.environ.get("MOCHASTORE_SHOT_MS", "2500")), grab)
    r = app.exec()
    # prima la finestra, poi i dati che usa: al contrario riempiva il registro di errori a ogni chiusura
    import shiboken6
    shiboken6.delete(engine)
    return r


if __name__ == "__main__":
    sys.exit(main())
