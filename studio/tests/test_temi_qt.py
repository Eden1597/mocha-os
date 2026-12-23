import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import temi_qt
from store import Schema

O = temi_qt.colorazioni.ORIGINALI


class Temi(unittest.TestCase):
    def test_solo_i_nostri_sfondi_hanno_colori(self):
        self.assertEqual(temi_qt.leggi_nome(O + "/Mocha OS - Crema (esteso).png"), ("Crema", "esteso"))
        self.assertEqual(temi_qt.leggi_nome(O + "/Mocha OS - Crema.png"), ("Crema", "normale"))
        for f in ("/tmp/Mocha OS - Crema.png", O + "/altro.jpg", O + "/Mocha OS - Non esiste.png", ""):
            self.assertEqual(temi_qt.leggi_nome(f), ("", ""))

    def test_studio_e_temi_hanno_le_stesse_forme(self):
        s = [c[0] for c in Schema.load().params["icone.forma"]["choices"]]
        self.assertEqual(set(s) - {"originale"}, set(temi_qt.forme.FORME))

    def test_ogni_tema_ha_nomi_completi(self):
        for t in temi_qt.motore.temi():
            self.assertIn(t["suoni"], temi_qt.NOMI_SUONI)
            self.assertEqual(len(t["accento"]), 2)


if __name__ == "__main__":
    unittest.main()
