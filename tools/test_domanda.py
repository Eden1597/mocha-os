import unittest

from tools import domanda, pdf


class Domanda(unittest.TestCase):
    def test_voci(self):
        d = domanda.leggi(["--titolo", "T", "--adesso", "b", "a=Uno", "b=Due = 2", "c"])
        self.assertEqual(d["voci"], [{"v": "a", "t": "Uno"}, {"v": "b", "t": "Due = 2"}, {"v": "c", "t": "c"}])
        self.assertFalse(d["campo"])

    def test_scrivi_anche_vuoto(self):
        d = domanda.leggi(["--testo", "x", "--scrivi", ""])
        self.assertTrue(d["campo"])

    def test_niente_da_chiedere(self):
        self.assertIsNone(domanda.leggi(["--titolo", "T"]))

    def test_pdf_importa_tutto(self):
        self.assertTrue(pdf.sys and pdf.subprocess)


if __name__ == "__main__":
    unittest.main()
