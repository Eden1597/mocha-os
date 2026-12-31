#!/usr/bin/env python3
"""Mocha OS — finestra video flottante.

  videowin.py --youtube ID [--start S] [--service MPRIS]
  videowin.py --file PERCORSO [--start S] [--service MPRIS]

Mette in pausa il lettore d'origine (--service), riparte dallo stesso secondo; alla chiusura
riporta il lettore d'origine al punto raggiunto e lo fa ripartire.
Doppio clic / F / F11: schermo intero. Esc: esce dallo schermo intero. Spazio: pausa (file).
Per le prove: --mute (niente audio) e --no-resume (alla chiusura non tocca il lettore d'origine)."""
import argparse
import json
import signal
import sys

from PySide6.QtCore import QEvent, Qt, QTimer, QUrl
from PySide6.QtGui import QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import QApplication, QHBoxLayout, QPushButton, QSlider, QVBoxLayout, QWidget
import os
sys.path.append(os.path.expanduser("~/.local/share/mochaglass-lingue"))
from lingua import trad  # noqa: E402

APP_ID = "mochaglass-video"


def mpris(service, method, *args):
    """Chiama il lettore d'origine; non fa niente se non c'e'."""
    if not service:
        return None
    try:
        import dbus
        obj = dbus.SessionBus().get_object(service, "/org/mpris/MediaPlayer2")
        if method == "Position":
            return int(dbus.Interface(obj, "org.freedesktop.DBus.Properties").Get("org.mpris.MediaPlayer2.Player", "Position"))
        return getattr(dbus.Interface(obj, "org.mpris.MediaPlayer2.Player"), method)(*args)
    except Exception:
        return None


def resume(service, seconds):
    """Riporta il lettore d'origine a `seconds` e lo fa ripartire."""
    import dbus
    cur = mpris(service, "Position")
    if cur is not None and seconds is not None:
        mpris(service, "Seek", dbus.Int64(int(seconds * 1e6) - cur))
    mpris(service, "Play")


YT_HTML = """<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;height:100%;background:#000;overflow:hidden} #p{position:fixed;inset:0;width:100%;height:100%}
</style></head><body><div id="p"></div>
<script>
var player=null, ready=false;
function now(){ return ready ? player.getCurrentTime() : -1 }
function onYouTubeIframeAPIReady(){
  player=new YT.Player('p',{width:'100%',height:'100%',videoId:'%ID%',
    playerVars:{autoplay:1,start:%START%,playsinline:1,rel:0,modestbranding:1,fs:0},
    events:{onReady:function(e){ ready=true; if(%MUTE%) e.target.mute(); e.target.playVideo(); }}});
}
</script><script src="https://www.youtube.com/iframe_api"></script></body></html>"""


class Win(QWidget):
    def __init__(self, a):
        super().__init__()
        self.a, self.closing = a, False
        self.setWindowTitle(trad("Video"))
        self.setWindowIcon(QIcon.fromTheme("video-x-generic"))
        self.resize(854, 480)
        self.setMinimumSize(320, 180)
        self.setStyleSheet("background:#000")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        if a.youtube:
            self.view = self._web()
        else:
            self.view = self._file(lay)
        lay.insertWidget(0, self.view, 1)
        self.view.installEventFilter(self)
        for key in ("F", "F11"):
            QShortcut(QKeySequence(key), self, self.toggle_full)
        QShortcut(QKeySequence("Escape"), self, lambda: self.isFullScreen() and self.showNormal())

    # --- YouTube: lettore ufficiale incorporato
    def _web(self):
        from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile, QWebEngineSettings
        from PySide6.QtWebEngineWidgets import QWebEngineView
        self.profile = QWebEngineProfile(self)          # senza nome: niente cookie o cronologia su disco
        page = QWebEnginePage(self.profile, self)
        s = page.settings()
        s.setAttribute(QWebEngineSettings.WebAttribute.PlaybackRequiresUserGesture, False)
        s.setAttribute(QWebEngineSettings.WebAttribute.FullScreenSupportEnabled, True)
        page.fullScreenRequested.connect(lambda r: (r.accept(), self.set_full(r.toggleOn())))
        v = QWebEngineView(self)
        v.setPage(page)
        html = (YT_HTML.replace("%ID%", self.a.youtube).replace("%START%", str(int(self.a.start)))
                .replace("%MUTE%", "true" if self.a.mute else "false"))
        v.setHtml(html, QUrl("https://mochaglass.localhost/"))
        return v

    # --- file sul PC: lettore integrato con una barra minima
    def _file(self, lay):
        from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
        from PySide6.QtMultimediaWidgets import QVideoWidget
        self.player, self.audio = QMediaPlayer(self), QAudioOutput(self)
        self.audio.setMuted(self.a.mute)
        self.player.setAudioOutput(self.audio)
        v = QVideoWidget(self)
        self.player.setVideoOutput(v)
        self.player.setSource(QUrl.fromLocalFile(self.a.file))
        bar = QWidget(self)
        bar.setStyleSheet("background:#11111b; color:white")
        h = QHBoxLayout(bar)
        h.setContentsMargins(8, 4, 8, 4)
        self.play = QPushButton(QIcon.fromTheme("media-playback-pause"), "", bar)
        self.play.setFlat(True)
        self.play.clicked.connect(self.toggle_play)
        self.seek = QSlider(Qt.Orientation.Horizontal, bar)
        self.seek.sliderMoved.connect(self.player.setPosition)
        self.player.durationChanged.connect(lambda d: self.seek.setRange(0, d))
        self.player.positionChanged.connect(lambda p: self.seek.isSliderDown() or self.seek.setValue(p))
        full = QPushButton(QIcon.fromTheme("view-fullscreen"), "", bar)
        full.setFlat(True)
        full.clicked.connect(self.toggle_full)
        for w in (self.play, self.seek, full):
            h.addWidget(w, 1 if w is self.seek else 0)
        lay.addWidget(bar)
        self.bar = bar
        QShortcut(QKeySequence("Space"), self, self.toggle_play)
        started = [False]

        def go(status):
            if not started[0] and status == QMediaPlayer.MediaStatus.LoadedMedia:
                started[0] = True
                self.player.setPosition(int(self.a.start * 1000))
                self.player.play()
        self.player.mediaStatusChanged.connect(go)
        return v

    def toggle_play(self):
        from PySide6.QtMultimedia import QMediaPlayer
        playing = self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState
        (self.player.pause if playing else self.player.play)()
        self.play.setIcon(QIcon.fromTheme("media-playback-start" if playing else "media-playback-pause"))

    def set_full(self, on):
        if hasattr(self, "bar"):
            self.bar.setVisible(not on)
        self.showFullScreen() if on else self.showNormal()

    def toggle_full(self):
        self.set_full(not self.isFullScreen())

    def eventFilter(self, obj, ev):
        if ev.type() == QEvent.Type.MouseButtonDblClick:
            self.toggle_full()
            return True
        return False

    # --- chiusura: il lettore d'origine riparte da dove si e' arrivati
    def closeEvent(self, ev):
        if self.closing:
            return ev.accept()
        ev.ignore()
        self.closing = True

        def done(t):
            t = t if isinstance(t, (int, float)) and t >= 0 else None
            print(json.dumps({"closed_at": t}), flush=True)
            if not self.a.no_resume:
                resume(self.a.service, t)
            QApplication.quit()
        if self.a.youtube:
            self.view.page().runJavaScript("now()", 0, done)
            QTimer.singleShot(1500, lambda: done(None))     # se la pagina non risponde
        else:
            done(self.player.position() / 1000)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--youtube")
    ap.add_argument("--file")
    ap.add_argument("--start", type=float, default=0)
    ap.add_argument("--service", default="")
    ap.add_argument("--mute", action="store_true")
    ap.add_argument("--no-resume", action="store_true")
    a = ap.parse_args(argv)
    if not (a.youtube or a.file):
        ap.error("serve --youtube o --file")
    app = QApplication(sys.argv[:1])
    app.setApplicationName(trad("Video"))
    app.setDesktopFileName(APP_ID)
    mpris(a.service, "Pause")
    w = Win(a)
    w.show()
    signal.signal(signal.SIGTERM, lambda *_: QTimer.singleShot(0, w.close))
    tick = QTimer()
    tick.start(300)
    tick.timeout.connect(lambda: None)                 # lascia a Python il tempo di gestire i segnali
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
