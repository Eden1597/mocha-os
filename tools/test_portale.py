"""Portale, agente di rete e abbinamento: con un bus privato e finestre finte."""
import json
import os
import struct
import subprocess
import sys
import shutil
import tempfile
import threading
import unittest

from tools import abbina, portale, segreti


class Ricordo(unittest.TestCase):
    def test_come_lo_scrive_qt(self):
        from PySide6.QtCore import QByteArray, QDataStream, QIODevice
        ba = QByteArray(portale.ricordo(["0x0", "2560x0"]))
        d = QDataStream(ba, QIODevice.ReadOnly)
        self.assertEqual(d.readUInt32(), 1)
        self.assertEqual(d.readQString(), "outputs")
        self.assertEqual(d.readQVariant(), ["0x0", "2560x0"])
        self.assertTrue(d.atEnd())

    def test_finestre(self):
        b = portale.ricordo([], [("org.kde.kate", "Lettera è")])
        self.assertIn(b"QList<WindowRestoreInfo>\0", b)
        self.assertTrue(b.endswith("Lettera è".encode("utf-16-be")))
        self.assertEqual(struct.unpack(">I", b[:4])[0], 2)

    def test_nome_file(self):
        self.assertEqual(portale.nome_file({"uri": "file:///home/x/la%20foto.png"}), "la foto.png")
        self.assertEqual(portale.nome_file({"uri": "mailto:a@b.it"}), "mailto:a@b.it")
        self.assertEqual(portale.nome_file({}), "")


class Rete(unittest.TestCase):
    def c(self, **k):
        return {"connection": {"id": "Casa"}, "802-11-wireless": {"ssid": list("Casa è".encode())}, "802-11-wireless-security": dict({"key-mgmt": "wpa-psk"}, **k)}

    def test_solo_le_nostre(self):
        W = "802-11-wireless-security"
        self.assertEqual(segreti.nostra(self.c(), W, 3), "Casa è")
        self.assertEqual(segreti.nostra(self.c(**{"key-mgmt": "sae"}), W, 5), "Casa è")
        self.assertIsNone(segreti.nostra(self.c(), W, 0))                          # non si può chiedere: niente finestra
        self.assertIsNone(segreti.nostra(self.c(**{"psk-flags": 1}), W, 3))        # nel portafoglio di KDE
        self.assertIsNone(segreti.nostra(self.c(**{"key-mgmt": "wpa-eap"}), W, 3))
        self.assertIsNone(segreti.nostra(self.c(), "vpn", 3))


BLUEZ = r'''
import sys
from gi.repository import Gio, GLib
X = """<node><interface name="org.bluez.Device1"><method name="Pair"/><method name="CancelPairing"/><property name="Alias" type="s" access="read"/></interface>
<interface name="org.bluez.AgentManager1"><method name="RegisterAgent"><arg type="o" direction="in"/><arg type="s" direction="in"/></method></interface></node>"""
n = Gio.DBusNodeInfo.new_for_xml(X); metodo, arg = sys.argv[1], sys.argv[2]; ag = []
def ch(c, chi, p, i, m, a, inv):
    if m == "RegisterAgent":
        ag.append((chi, a.unpack()[0])); return inv.return_value(None)
    v = {"RequestConfirmation": lambda: GLib.Variant("(ou)", (p, int(arg))), "RequestPinCode": lambda: GLib.Variant("(o)", (p,)), "RequestAuthorization": lambda: GLib.Variant("(o)", (p,)),
         "DisplayPasskey": lambda: GLib.Variant("(ouq)", (p, int(arg), 0))}[metodo]()
    def fine(c, r):
        try:
            x = c.call_finish(r).unpack()
            if metodo == "RequestPinCode" and x[0] != arg: raise GLib.Error("pin")
            inv.return_value(None)
        except GLib.Error: inv.return_dbus_error("org.bluez.Error.AuthenticationRejected", "Authentication Rejected")
    c.call(ag[0][0], ag[0][1], "org.bluez.Agent1", metodo, v, None, 0, 5000, None, fine)
def bus(c, _):
    c.register_object("/d", n.interfaces[0], ch, lambda *a: GLib.Variant("s", "Cuffie"), None)
    c.register_object("/org/bluez", n.interfaces[1], ch, None, None)
Gio.bus_own_name(Gio.BusType.SESSION, "org.bluez", 0, bus, lambda *a: print("ok", flush=True), None); GLib.MainLoop().run()
'''


class Coda(unittest.TestCase):
    def test_una_alla_volta(self):
        p = portale.Portale.__new__(portale.Portale)
        p.attiva, p.coda, p.richieste, aperte, esiti = False, [], {}, [], []
        p._registra = lambda h: p.richieste.setdefault(h, {"proc": None, "kde": False, "chiusa": False, "reg": 0})
        p._togli = lambda h: p.richieste.pop(h, None)

        def apri(r, h, *a):
            p.attiva = True
            aperte.append(h)
        p._apri = apri
        for h in "abc":
            p._chiedi(h, {}, lambda s, h=h: esiti.append((h, s)), None)
        self.assertEqual(aperte, ["a"])

        class Inv:
            return_value = staticmethod(lambda v: None)
        p._chiudi_richiesta(None, None, "b", None, "Close", None, Inv)      # annullata mentre aspettava
        self.assertEqual(esiti, [("b", {"no": True})])
        p._prossima()
        self.assertEqual(aperte, ["a", "c"])
        p._prossima()
        self.assertFalse(p.attiva)


class Bluetooth(unittest.TestCase):
    def prova(self, metodo, arg, risposta):
        """BlueZ finto su un bus privato; la finestra finta risponde subito. Restituisce (esito, domande mostrate)."""
        d = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, d, True)
        prog = ("import sys,json,os\nsys.path.insert(0,%r)\nfrom tools import abbina\nfrom gi.repository import Gio\nvero=abbina.subprocess.Popen\n"
                "abbina.subprocess.Popen=lambda c,**k: vero(['sh','-c','read -r x; echo \"$x\" >>%s/viste; echo %s'],**k)\n"
                "print('ESITO',abbina.Abbina('/d',Gio.bus_get_sync(Gio.BusType.SESSION,None)).esegui())") % (os.path.dirname(os.path.abspath(__file__)), d, json.dumps(risposta).replace('"', '\\\\"') and "'\\''" + json.dumps(risposta) + "'\\''")
        prog = prog.replace("'\\''", "\\'")
        open(d + "/b.py", "w").write(BLUEZ)
        open(d + "/a.py", "w").write(prog)
        r = subprocess.run(["dbus-run-session", "--", "sh", "-c", "%s %s/b.py %s %s & b=$!; sleep 0.8; timeout 15 %s %s/a.py; kill $b" % (sys.executable, d, metodo, arg, sys.executable, d)],
                           capture_output=True, text=True, timeout=30)
        viste = [json.loads(x) for x in open(d + "/viste")] if os.path.exists(d + "/viste") else []
        return r.stdout.partition("ESITO")[2].strip() if "ESITO" in r.stdout else r.stderr, viste

    def test_stesso_codice(self):
        e, v = self.prova("RequestConfirmation", "42", {"scelte": []})
        self.assertEqual(e, "")
        self.assertEqual((v[0]["codice"], v[0]["nome"], v[0]["modo"]), ("000042", "Cuffie", "conferma"))

    def test_codice_diverso(self):
        e, _ = self.prova("RequestConfirmation", "42", {"no": True})
        self.assertIn("Rejected", e)

    def test_pin_scritto(self):
        self.assertEqual(self.prova("RequestPinCode", "0000", {"password": "0000"})[0], "")

    def test_altro_dispositivo(self):
        from gi.repository import GLib
        a, esiti = abbina.Abbina.__new__(abbina.Abbina), []
        a.dispositivo, a.ui = "/d", None

        class Inv:
            return_value = staticmethod(lambda v: esiti.append("si"))
            return_dbus_error = staticmethod(lambda n, t: esiti.append(n))
        for d in ("/altro", "/d"):
            a._chiamata(None, None, None, None, "RequestAuthorization", GLib.Variant("(o)", (d,)), Inv)
        self.assertEqual(esiti, ["org.bluez.Error.Rejected", "si"])

    def test_senza_domande(self):
        self.assertEqual(self.prova("RequestAuthorization", "0", {}), ("", []))


if __name__ == "__main__":
    unittest.main()
