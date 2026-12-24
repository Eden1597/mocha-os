import unittest

from leggibile import FONDI, contrasto, leggibile


class Prove(unittest.TestCase):
    def test_gia_chiari(self):
        for c in ("#8edfad", "#b4befe", "#80d7f0", "#f4ad7b"):
            self.assertEqual(leggibile(c), c)

    def test_scuri(self):
        for c in ("#000080", "#7a1f1f", "#3030a0", "#8839ef", "#000000"):
            self.assertTrue(all(contrasto(leggibile(c), f) >= 4.5 for f in FONDI), c)

    def test_strani(self):
        self.assertEqual(leggibile("boh"), "boh")


if __name__ == "__main__":
    unittest.main()
