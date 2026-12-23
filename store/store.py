#!/usr/bin/python3
"""Mocha Store — avvio dell'applicazione."""
import os
import sys
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from PySide6.QtCore import QTimer, QUrl  # noqa: E402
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
    QQuickStyle.setStyle("org.kde.desktop")
    backend = Backend()
    engine = QQmlApplicationEngine()
    engine.addImportPath(os.path.join(os.path.dirname(HERE), "mochaglass-tools", "qml"))   # colori comuni
    engine.rootContext().setContextProperty("store", backend)
    sys.path.append(os.path.join(os.path.dirname(HERE), "mochaglass-tools"))
    from PySide6.QtQuick import QQuickWindow
    from sfocato import Vetri
    vetri = Vetri(app)                              # sfondo sfocato da KWin, come kitty
    engine.rootContext().setContextProperty("vetri", vetri)
    QQuickWindow.setDefaultAlphaBuffer(True)
    engine.load(QUrl.fromLocalFile(os.path.join(HERE, "qml", "Main.qml")))
    if not engine.rootObjects():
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
