#!/usr/bin/env python3
"""Fa partire l'accento nell'istante in cui cambia uno sfondo.
Ascolta il segnale org.kde.PlasmaShell.wallpaperChanged: Plasma lo emette subito, mentre il
file di configurazione (quello che guarda mochaglass-accent.path) viene salvato secondi dopo.
Raggruppa i segnali ravvicinati (piu' monitor, piu' clic) e avvia mochaglass-accent.service.
All'avvio prepara in sottofondo le miniature degli sfondi, per un'analisi istantanea."""
import os, subprocess
from gi.repository import Gio, GLib

HERE = os.path.dirname(os.path.abspath(__file__))
DEBOUNCE_MS = 250
WARM_DIRS = ["/usr/share/wallpapers", os.path.expanduser("~/.local/share/wallpapers"),
             os.path.expanduser("~/Immagini/Sfondi"), os.path.expanduser("~/.local/share/plasmify/wallpapers")]
_pending = None


def fire():
    global _pending
    _pending = None
    subprocess.Popen(["systemctl", "--user", "start", "--no-block", "mochaglass-accent.service"])
    return False


def on_signal(*_):
    global _pending
    if _pending is not None:
        GLib.source_remove(_pending)
    _pending = GLib.timeout_add(DEBOUNCE_MS, fire)


def main():
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    bus.signal_subscribe(None, "org.kde.PlasmaShell", "wallpaperChanged", "/PlasmaShell",
                         None, Gio.DBusSignalFlags.NONE, on_signal)
    subprocess.Popen(["nice", "-n", "15", "python3", os.path.join(HERE, "thumb.py"), "--warm", *WARM_DIRS],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    GLib.MainLoop().run()


if __name__ == "__main__":
    main()
