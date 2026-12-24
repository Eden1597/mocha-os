import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools import installa, pdf, ripristino  # noqa: E402


class Prove(unittest.TestCase):
    def test_comando(self):
        self.assertIn("sudo dnf install tesseract tesseract-langpack-ita ", installa.comando(["tesseract", "tesseract-langpack-ita"]))
        for brutti in ([], ["-y"], ["a;b"], ["$(x)"], ["a b"]):
            self.assertRaises(ValueError, installa.comando, brutti)

    def test_motivo(self):
        self.assertIn("password", pdf.motivo("qpdf: chiuso.pdf: invalid password"))
        self.assertIn("scrivere", pdf.motivo("open x.pdf: Permission denied"))
        self.assertIn("spazio", pdf.motivo("write: No space left on device"))
        self.assertIn("rovinato", pdf.motivo("rotto.pdf: can't find PDF header"))
        self.assertIn("Riprova", pdf.motivo("boh"))

    def test_data(self):
        self.assertEqual(ripristino.data("2026-12-23 20:31:05"), "23/12/2026, 20:31")
        self.assertEqual(ripristino.data("strano"), "strano")


if __name__ == "__main__":
    unittest.main()
