#!/usr/bin/env python3
import json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import accento_serie as A


class T(unittest.TestCase):
    def test_nomi(self):
        for f in ("Mocha OS - Curva di luce.jpg", "Mocha OS - Curva di luce (esteso).png", "Curva di luce - originale giorno 1234abcd.jpg"):
            self.assertTrue(A.di_serie(["/x/" + f], "/niente"), f)
        for f in ("Mocha OS - Notte di luna.jpg", "Curva di luce - salvia 1234abcd.jpg", "span-1-0.jpg"):
            self.assertFalse(A.di_serie(["/x/" + f], "/niente"), f)
        self.assertFalse(A.di_serie(["/x/Mocha OS - Curva di luce.jpg", "/x/altro.jpg"], "/niente"))
        self.assertFalse(A.di_serie([], "/niente"))

    def test_piu_monitor(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json") as t:
            for colore, atteso in (("originale", True), ("salvia", False)):
                t.seek(0); t.truncate()
                json.dump({"scelta": {"all": {"nome": "Curva di luce", "colore": colore}}, "sfondi": {"notte": {"0": "/s/span-1.jpg"}, "giorno": {"0": "/s/span-2.jpg"}}}, t); t.flush()
                self.assertEqual(A.di_serie(["/s/span-2.jpg"], t.name), atteso)


if __name__ == "__main__":
    unittest.main()
