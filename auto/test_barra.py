#!/usr/bin/env python3
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import barra as B


class T(unittest.TestCase):
    def test_scure_sul_chiaro(self):
        self.assertTrue(B.scure(B.luce(B.hex_rgb("#afc0b0"))))       # Bosco di giorno
        self.assertFalse(B.scure(B.luce(B.hex_rgb("#0d0d16"))))      # Curva di luce

    def test_vicino_al_pareggio_resta_com_era(self):
        l = next(x / 1000 for x in range(1000) if B.contrasto(x / 1000, B.luce(B.hex_rgb(B.SCURE))) >= B.contrasto(x / 1000, B.luce(B.hex_rgb(B.CHIARE))))
        self.assertFalse(B.scure(l, False)); self.assertTrue(B.scure(l, True))

    def test_ritaglio(self):
        self.assertEqual(B.ritaglio(2560, 1440, (2560, 0, 2560, 1440), (4823, 0, 297, 52)), (2263, 0, 297, 52))
        self.assertEqual(B.ritaglio(1000, 1000, (0, 0, 2000, 1000), (0, 0, 200, 50)), (0, 250, 100, 25))     # immagine quadrata: tagliata sopra

    def test_vetro(self):
        self.assertEqual(B.mescola((1, 1, 1), {"top.bgMode": "none"}), (1, 1, 1))
        self.assertLess(B.mescola((1, 1, 1), {"top.bgMode": "custom", "top.bgColor": "#000000", "top.bgAlpha": .8})[0], .21)


    def test_piena_sopra_una_finestra(self):
        b = B.Barra.__new__(B.Barra)
        b.ora = {}
        b.barre = [{"schermo": "X", "lato": l, "x": 0, "y": 0, "w": 9, "h": 9, "sx": 0, "sy": 0, "area": [0, 0, 9, 9], "finestra": "f"} for l in ("left", "right")]
        prima, B.valori = B.valori, dict
        try:
            self.assertEqual(b.calcola(), {"X": {"left": False, "right": False, "piene": ["left", "right"]}})
        finally:
            B.valori = prima


if __name__ == "__main__":
    unittest.main()
