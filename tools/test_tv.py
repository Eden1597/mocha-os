import io
import os
import struct
import sys
import unittest
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools"))
from tools import tv  # noqa: E402

DEVICES = """I: Bus=0003 Vendor=045e Product=028e Version=0114
N: Name="Microsoft X-Box 360 pad"
H: Handlers=event21 js0

I: Bus=0003 Vendor=046d Product=c52b Version=0111
N: Name="Logitech USB Receiver"
H: Handlers=sysrq kbd leds event5
"""


class Recenti(unittest.TestCase):
    def test_in_testa_senza_doppioni(self):
        r = tv.remember([{"row": "web", "id": "a"}, {"row": "giochi", "id": "1"}], "giochi", {"id": "1"})
        self.assertEqual(r, [{"row": "giochi", "id": "1"}, {"row": "web", "id": "a"}])

    def test_limite(self):
        r = []
        for i in range(12):
            r = tv.remember(r, "video", {"id": str(i)})
        self.assertEqual(len(r), 8)
        self.assertEqual(r[0]["id"], "11")


class Controller(unittest.TestCase):
    def test_solo_joypad(self):
        self.assertEqual(tv.pad_devices(DEVICES), [("Microsoft X-Box 360 pad", "event21")])

    def test_pulsanti_e_croce(self):
        d = tv.PadDecoder()
        self.assertEqual(d.feed(tv.EV_KEY, 304, 1), ["Return"])
        self.assertEqual(d.feed(tv.EV_KEY, 304, 0), [])          # rilascio: niente
        self.assertEqual(d.feed(tv.EV_KEY, 305, 1), ["Back"])
        self.assertEqual(d.feed(tv.EV_KEY, 316, 1), ["Home"])
        self.assertEqual(d.feed(tv.EV_ABS, 16, -1), ["Left"])
        self.assertEqual(d.feed(tv.EV_ABS, 17, 1), ["Down"])
        self.assertEqual(d.feed(tv.EV_ABS, 17, 0), [])

    def test_croce_tenuta_ripete(self):
        d = tv.PadDecoder()
        d.feed(tv.EV_ABS, 17, 1)
        self.assertEqual(d.held(), "Down")
        d.feed(tv.EV_ABS, 17, 0)
        self.assertIsNone(d.held())

    def test_levetta_destra_e_tasti_in_piu(self):
        d = tv.PadDecoder()
        self.assertEqual(d.feed(tv.EV_ABS, 3, 32767), [])
        self.assertEqual(d.right, [1.0, 0.0])
        d.feed(tv.EV_ABS, 3, 2000)                                  # quasi al centro: fermo
        self.assertEqual(d.right, [0.0, 0.0])
        self.assertEqual(d.feed(tv.EV_KEY, 308, 1), ["Y"])
        self.assertEqual(d.feed(tv.EV_KEY, 307, 1), ["Back"])

    def test_levetta_una_volta_e_poi_tenuta(self):
        d = tv.PadDecoder(0, 255)                                   # controller con assi 0..255
        self.assertEqual(d.feed(tv.EV_ABS, 0, 128), [])             # al centro
        self.assertEqual(d.feed(tv.EV_ABS, 0, 250), ["Right"])
        self.assertEqual(d.feed(tv.EV_ABS, 0, 252), [])             # ancora a destra: niente doppioni
        self.assertEqual(d.held(), "Right")
        self.assertEqual(d.feed(tv.EV_ABS, 0, 130), [])
        self.assertIsNone(d.held())
        self.assertEqual(d.feed(tv.EV_ABS, 1, 2), ["Up"])


class Widevine(unittest.TestCase):
    def test_crx3(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("manifest.json", "{}")
        zipdata = buf.getvalue()
        header = b"\x00" * 37
        crx = b"Cr24" + struct.pack("<II", 3, len(header)) + header + zipdata
        self.assertEqual(tv.crx_payload(crx), zipdata)
        self.assertEqual(tv.crx_payload(zipdata), zipdata)

    def test_versione_piu_recente(self):
        paths = ["/x/4.10.2830.0/_platform_specific/linux_x64/libwidevinecdm.so",
                 "/x/4.10.3112.0/_platform_specific/linux_x64/libwidevinecdm.so",
                 "/x/4.9.9999.0/_platform_specific/linux_x64/libwidevinecdm.so"]
        self.assertEqual(sorted(paths, key=tv.version_key)[-1], paths[1])

    def test_drm_senza_modulo_va_in_firefox(self):
        api = tv.Api.__new__(tv.Api)
        api._widevine = ""
        s = {x["name"]: x for x in tv.Api.streaming(api)}
        self.assertTrue(s["YouTube"]["embed"])
        self.assertFalse(s["Netflix"]["embed"])
        self.assertIn("da attivare", s["Netflix"]["sub"])
        api._widevine = "/x/libwidevinecdm.so"
        s = {x["name"]: x for x in tv.Api.streaming(api)}
        self.assertTrue(s["Netflix"]["embed"])


class Appunti(unittest.TestCase):
    def test_copia_non_aspetta(self):
        """Il vero wl-copy lascia un figlio in sottofondo: aprire Disney+ dalla ricerca bloccava tutto."""
        import tempfile
        import time
        with tempfile.TemporaryDirectory() as d:
            finto = os.path.join(d, "wl-copy")
            with open(finto, "w") as fh:
                fh.write("#!/bin/sh\nsleep 4 &\n")
            os.chmod(finto, 0o755)
            vecchio = os.environ["PATH"]
            os.environ["PATH"] = d + ":" + vecchio
            try:
                a = time.time()
                tv.Api.copia(None, "Iron Man")
                self.assertLess(time.time() - a, 1)
            finally:
                os.environ["PATH"] = vecchio


class DalTelefono(unittest.TestCase):
    """Un campo vero di Mocha TV: lo stato deve partire (prima andava in errore) e le password restare nascoste."""
    QML = b"""import QtQuick
    Window { width: 300; height: 100; visible: true
        TextInput { objectName: "a"; focus: true; text: "matrixx" }
        TextInput { objectName: "b"; echoMode: TextInput.Password } }"""

    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def test_stato_e_cancella(self):
        from PySide6.QtCore import QObject, QUrl
        from PySide6.QtQml import QQmlApplicationEngine
        from PySide6.QtQuick import QQuickItem
        motore = QQmlApplicationEngine()
        motore.loadData(self.QML, QUrl())
        win = motore.rootObjects()[0]
        win.requestActivate()
        api = tv.Api.__new__(tv.Api)
        QObject.__init__(api)
        mandati = []
        api._giro, api._external, api._tel_titolo, api._tel_ultimo, api._tastiera = 0, "", "x", None, False
        api._filo = type("F", (), {"vuole_codice": False, "manda": lambda s, m: mandati.append(m["stato"]) or True})()
        for _ in range(20):
            self.app.processEvents()
        api._tel_stato()
        self.assertEqual((mandati[-1]["campo"], mandati[-1]["password"]), (True, False))
        self.assertNotIn("matrix", str(mandati))                    # mai cosa c'è scritto
        a, b = win.findChild(QQuickItem, "a"), win.findChild(QQuickItem, "b")
        a.setProperty("cursorPosition", 7)
        api._dal_telefono({"op": "comando", "cancella": 1})
        self.assertEqual(a.property("text"), "matrix")
        api._dal_telefono({"op": "comando", "cancella": 3, "testo": "tisse"})
        self.assertEqual(a.property("text"), "mattisse")            # prima cancella, poi scrive
        for storto in (True, -1, "3", None, 1.5):
            api._dal_telefono({"op": "comando", "cancella": storto})
        self.assertEqual(a.property("text"), "mattisse")
        b.forceActiveFocus()
        api._tel_stato()
        self.assertTrue(mandati[-1]["password"])


class TastieraASchermo(unittest.TestCase):
    """La tastiera deve aprirsi ogni volta che A (o un clic del puntatore) porta in un campo, anche in ritardo."""
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        from PySide6.QtCore import QObject
        self.api = tv.Api.__new__(tv.Api)
        QObject.__init__(self.api)
        self.api._tastiera, self.api._punta, self.api._giro = False, False, 0
        self.campo, self.aperture = None, []
        self.api._campo = lambda: self.campo
        self.api.apriTastiera.connect(self.aperture.append)

    def aspetta(self, s):
        import time
        fine = time.time() + s
        while time.time() < fine:
            self.app.processEvents()
            time.sleep(0.01)

    def test_campo_che_arriva_tardi(self):
        self.api._aspetta_campo("pad")
        self.aspetta(0.8)
        self.assertEqual(self.aperture, [])
        self.campo = object()
        self.aspetta(0.4)
        self.assertEqual(self.aperture, ["pad"])                    # una volta sola

    def test_dopo_invio_solo_un_campo_nuovo(self):
        self.campo = object()
        self.api._aspetta_campo("pad", nuovo=True)
        self.aspetta(0.6)
        self.assertEqual(self.aperture, [])                         # la ricerca tiene il fuoco: non si riapre
        self.campo = None
        self.aspetta(0.3)
        self.campo = object()                                       # arriva il campo della password
        self.aspetta(0.4)
        self.assertEqual(self.aperture, ["pad"])

    def test_un_altro_tasto_annulla(self):
        self.api._aspetta_campo("pad")
        self.api._giro += 1
        self.campo = object()
        self.aspetta(0.6)
        self.assertEqual(self.aperture, [])


class ListeConLeFrecce(unittest.TestCase):
    """In Qt «interactive: false» spegne anche le frecce: chi le usa deve riaccenderle o gestirle da sé."""
    def test_frecce_accese(self):
        import re
        qml = os.path.join(os.path.dirname(os.path.abspath(__file__)), "qml")
        for nome, viste in (("TvCerca.qml", ("grid", "lista")), ("TvAggiungi.qml", ("mie",))):
            testo = open(os.path.join(qml, nome)).read()
            for v in viste:
                blocco = re.search(r"id: %s\n.*?delegate:" % v, testo, re.S).group(0)
                self.assertIn("keyNavigationEnabled: true", blocco, nome + " " + v)


if __name__ == "__main__":
    unittest.main()
