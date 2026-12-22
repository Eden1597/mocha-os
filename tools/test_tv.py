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


if __name__ == "__main__":
    unittest.main()
