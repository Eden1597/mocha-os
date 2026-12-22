"""Prove del testo rapido."""
import datetime
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools import snippets as S  # noqa: E402

ITEMS = [{"code": ";mail", "text": "", "note": "Il tuo indirizzo email: scrivilo con Modifica"},
         {"code": ";firma", "text": "Cordiali saluti", "note": "Chiusura"},
         {"code": ";fattura", "text": "Allego la fattura", "note": ""}]


class Snip(unittest.TestCase):
    def test_expand(self):
        now = datetime.datetime(2026, 12, 13, 9, 5)
        self.assertEqual(S.expand("{data} {ora}", now), "13/12/2026 09:05")
        self.assertEqual(S.expand("{oggi}", now), "domenica 13 dicembre 2026")

    def test_search(self):
        self.assertEqual([i["code"] for i in S.search(ITEMS, ";fi")], [";firma"])
        self.assertEqual([i["code"] for i in S.search(ITEMS, "fattura")], [";fattura"])
        self.assertEqual([i["code"] for i in S.search(ITEMS, "mail")], [";mail"])
        self.assertEqual([i["code"] for i in S.search(ITEMS, "")][-1], ";mail")     # i vuoti in fondo

    def test_appunti_di_prima(self):
        self.assertEqual(S.tipo_da_rimettere(["text/plain", "text/uri-list"]), "text/uri-list")
        self.assertEqual(S.tipo_da_rimettere(["image/jpeg", "image/png"]), "image/png")
        self.assertEqual(S.tipo_da_rimettere(["image/webp"]), "image/webp")
        self.assertEqual(S.tipo_da_rimettere(["text/html", "text/plain"]), "")


if __name__ == "__main__":
    unittest.main()
