"""La finestra «Strumenti»: passaggi, lavori a metà, istanza unica. Fuori schermo, con HOME e cartelle finte."""
import os
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PROVA = r"""
import os, sys, time
sys.path.insert(0, %r)
import core, ospite
from PySide6.QtCore import QObject, QTimer, Slot
from PySide6.QtWidgets import QApplication
from tools import notes, slow, screentime, driver
driver.panoramica = lambda: []
notes.save(notes.add([], "Prima"))
def passi():
    o = core.run.ospite; w = o.win
    yield
    assert o.corrente == "note" and w.isVisible() and o.titolo == "Note veloci", (o.corrente, o.titolo)
    assert o.vai("lento"); yield
    assert o.corrente == "lento" and list(o.pagine) == ["lento"]
    api = o.pagine["lento"]["api"]; assert api.t.isActive()
    assert o.vai("driver"); yield
    assert not api.t.isActive(), "il timer di prima gira ancora"
    # un lavoro a metà resta montato
    it = o.pagine["driver"]["item"]; it.setProperty("inCorso", "x")
    assert o.vai("note"); yield
    assert set(o.pagine) == {"driver", "note"} and not it.isVisible()
    assert o.vai("driver"); yield
    assert o.pagine["driver"]["item"] is it and it.isVisible()
    it.setProperty("inCorso", ""); assert o.vai("note"); yield
    assert list(o.pagine) == ["note"]
    # un secondo avvio passa la richiesta a questa finestra
    import subprocess
    p = subprocess.Popen([sys.executable, %r, "tempo"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    for _ in range(40):
        yield
        if p.poll() is not None: break
    assert p.poll() == 0, p.stdout.read()
    yield
    assert o.corrente == "tempo", o.corrente
    # uno strumento rotto non porta giù la finestra
    screentime_main = notes.main; notes.main = lambda *a: 1 / 0
    assert not o.vai("note"); assert o.corrente == "tempo"; notes.main = screentime_main
    # chi trattiene la finestra
    w.setWidth(700); yield
    assert o.puoiChiudere()
    assert o.vai("windows"); yield
    it = o.pagine["windows"]["item"]; it.setProperty("attivo", True); o.vai("lento"); yield
    assert not o.puoiChiudere() and o.corrente == "windows" and it.property("avvertito"), "doveva trattenere la finestra"
    assert w.isVisible(); assert not o.puoiChiudere() and not w.isVisible(), "la seconda volta si nasconde e finisce da sola"
    it.setProperty("attivo", False); o.mostra(); yield
    # chiudere con un lavoro a metà: la finestra sparisce, il lavoro no, e un nuovo avvio la ritrova
    detti = []; core.notify = lambda *a, **k: detti.append(a[0])
    assert o.vai("driver"); yield
    it = o.pagine["driver"]["item"]; it.setProperty("inCorso", "x"); assert o.vai("note"); yield
    assert not o.puoiChiudere() and not w.isVisible() and detti == ["Driver continua"], detti
    yield
    p = subprocess.Popen([sys.executable, %r, "driver"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    for _ in range(40):
        yield
        if p.poll() is not None: break
    yield
    assert w.isVisible() and o.corrente == "driver" and o.pagine["driver"]["item"] is it and o.sotto is None, o.corrente
    # chi era già chiuso riparte da capo, chi lavora no
    assert o.vai("appunti"); yield
    vecchia = o.pagine["appunti"]["item"]; quante = len(o.fini); assert not o.puoiChiudere() and len(o.fini) < quante
    assert o._richiesta({"cmd": "appunti", "args": []}); yield
    assert o.pagine["appunti"]["item"] is not vecchia and len(o.fini) == quante and w.isVisible()
    it.setProperty("inCorso", ""); assert o.puoiChiudere()
    print("TUTTO BENE")
def parti():
    g = passi()
    def giro():
        try: next(g)
        except StopIteration: QApplication.quit(); return
        except BaseException as e:
            import traceback; traceback.print_exc(); sys.stderr.flush(); os._exit(5)
        QTimer.singleShot(250, giro)
    giro()
vero = QApplication.exec
QApplication.exec = lambda *a: (QTimer.singleShot(300, parti), vero())[1]
sys.argv = ["mt.py", "note"]
notes.main("note", [])
""" % (HERE, os.path.join(HERE, "mt.py"), os.path.join(HERE, "mt.py"))


class Ospite(unittest.TestCase):
    def test_giro(self):
        with tempfile.TemporaryDirectory() as t:
            e = {k: v for k, v in os.environ.items() if k not in ("WAYLAND_DISPLAY", "DISPLAY", "DBUS_SESSION_BUS_ADDRESS")}
            os.mkdir(t + "/run", 0o700)
            os.makedirs(t + "/.local/share")
            os.symlink(os.path.expanduser("~/.local/share/mochaglass-windows"), t + "/.local/share/mochaglass-windows")
            e.update(HOME=t, XDG_RUNTIME_DIR=t + "/run", XDG_CONFIG_HOME=t + "/.config", QT_QPA_PLATFORM="offscreen")
            r = subprocess.run([sys.executable, "-c", PROVA], env=e, capture_output=True, text=True, timeout=55)
            self.assertIn("TUTTO BENE", r.stdout, r.stdout + r.stderr[-3000:])
            self.assertNotIn("QML:", r.stderr, r.stderr[-3000:])
            self.assertEqual(r.returncode, 0)
            self.assertFalse(os.path.exists(t + "/run/mocha-strumenti.sock"))


if __name__ == "__main__":
    unittest.main()
