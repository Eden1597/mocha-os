"""Cattura lo schermo del KWin sul bus corrente. Uso: cattura.py FILE.png [N INTERVALLO_MS]
Con N > 1 salva FILE-0000.png, FILE-0060.png… (i numeri sono i millisecondi reali)."""
import os
import sys
import threading
import time

import gi
gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib  # noqa: E402
from PySide6.QtGui import QImage  # noqa: E402


def scatta(bus):
    r, w = os.pipe()
    pezzi = []

    def leggi():
        while True:
            b = os.read(r, 1 << 20)
            if not b:
                break
            pezzi.append(b)
    t = threading.Thread(target=leggi, daemon=True)
    t.start()
    fds = Gio.UnixFDList.new()
    i = fds.append(w)
    os.close(w)
    ris, _ = bus.call_with_unix_fd_list_sync(
        "org.kde.KWin", "/org/kde/KWin/ScreenShot2", "org.kde.KWin.ScreenShot2", "CaptureWorkspace",
        GLib.Variant("(a{sv}h)", ({"native-resolution": GLib.Variant("b", True)}, i)),
        None, Gio.DBusCallFlags.NONE, 4000, fds, None)
    del fds
    d = ris.unpack()[0]
    t.join(4)
    return QImage(b"".join(pezzi), d["width"], d["height"], d["stride"], QImage.Format(d["format"])).copy()


bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
f = sys.argv[1]
n = int(sys.argv[2]) if len(sys.argv) > 2 else 1
ms = int(sys.argv[3]) if len(sys.argv) > 3 else 60
foto = []
t0 = time.monotonic()
for k in range(n):
    attesa = t0 + k * ms / 1000 - time.monotonic()
    if attesa > 0:
        time.sleep(attesa)
    q = round((time.monotonic() - t0) * 1000)
    foto.append((q, scatta(bus)))
for q, im in foto:
    im.save(f if n == 1 else f.replace(".png", "-%04d.png" % q))
