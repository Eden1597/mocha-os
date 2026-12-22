"""Prove di «Perché non si apre»."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools import perche as P  # noqa: E402


class Perche(unittest.TestCase):
    def test_id(self):
        self.assertEqual(P.id_app(r"app-zz\x2dprova\x2drotta@ca46148c359b42848393f99878186f08.service"), "zz-prova-rotta")
        self.assertEqual(P.id_app("app-org.kde.gwenview@ca46148c359b42848393f99878186f08.service"), "org.kde.gwenview")
        for no in ("app-vboxclient@autostart.service", "mochaglass-island.service", "app-firefox-3244.scope", "", None):
            self.assertIsNone(P.id_app(no))

    def test_motivi(self):
        d = lambda t, e="exit-code", s="1": P.diagnosi("GIMP", e, s, t.split("\n"))
        x = d("gimp: error while loading shared libraries: libfoo.so.1: cannot open shared object file: No such file", s="127")
        self.assertEqual((x["ripara"], x["dato"]), ("libreria", "libfoo.so.1"))
        self.assertEqual(d("error: runtime/org.gnome.Platform/x86_64/49 not installed")["ripara"], "flatpak")
        self.assertEqual(d("write: No space left on device")["ripara"], "spazio")
        self.assertEqual(d("vkCreateInstance: VK_ERROR_INCOMPATIBLE_DRIVER")["ripara"], "driver")
        self.assertIn("memoria", d("", "oom-kill")["motivo"])
        self.assertIn("bloccata", d("", "core-dump", "11")["motivo"])
        self.assertIn("non c'è più", d("", s="203")["motivo"])
        self.assertEqual(d("boh")["ripara"], "")

    def test_quando_tacere(self):
        ok = lambda **k: P.da_segnalare(**dict(dict(app="gimp", esito="exit-code", stato="1", durata=1.0, altre=set(), ultime={}, adesso=1000), **k))
        self.assertTrue(ok())
        self.assertFalse(ok(durata=60))                       # si era aperta
        self.assertFalse(ok(altre={"gimp"}))                  # ce n'è già una aperta
        self.assertFalse(ok(esito="signal", stato="15"))      # chiusa apposta
        self.assertFalse(ok(ultime={"gimp": 990}))            # appena detto
        self.assertTrue(ok(ultime={"gimp": 900}))

    def test_comando_sicuro(self):
        self.assertIsNone(P.comando_ripara({"ripara": "libreria", "dato": "a; rm", "flatpak": ""}))
        self.assertEqual(P.comando_ripara({"ripara": "libreria", "dato": "libz.so.1", "flatpak": ""})[-1], "libz.so.1()(64bit)")
        self.assertIsNone(P.comando_ripara({"ripara": "", "dato": "", "flatpak": ""}))


if __name__ == "__main__":
    unittest.main()
