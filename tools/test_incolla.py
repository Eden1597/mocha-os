"""Prove di «Incolla come…»."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools import incolla as I  # noqa: E402


def f(*a, **k):
    return {x["nome"]: x["testo"] for x in I.forme(*a, **k)}


class Incolla(unittest.TestCase):
    def test_link(self):
        self.assertEqual(I.link_pulito("https://youtu.be/abc?si=XYZ&t=30"), "https://youtu.be/abc?t=30")
        self.assertEqual(I.link_pulito("https://a.it/p?utm_source=x&id=7&fbclid=1#s"), "https://a.it/p?id=7#s")
        self.assertEqual(I.link_pulito("https://a.it/?q=a%20b&si=1"), "https://a.it/?q=a%20b&si=1")      # niente da togliere: identico
        self.assertEqual(f("https://www.a.it/x")["Solo il sito"], "a.it")

    def test_testo(self):
        r = f("CIAO A TUTTI. come va")
        self.assertEqual(r["Prima lettera maiuscola"], "Ciao a tutti. Come va")
        self.assertEqual(f("il nome della rosa")["Come Un Titolo"], "Il Nome della Rosa")
        self.assertEqual(I.titolo("l'isola è bella"), "L'Isola È Bella")
        self.assertEqual(f("una pa-\nrola spez-\nzata")["Tutto su una riga"], "una parola spezzata")
        self.assertEqual(f("1. a\n2) b\n• c")["Elenco puntato"], "- a\n- b\n- c")
        self.assertNotIn("minuscolo", f("tutto minuscolo"))    # uguale all'originale: non si propone
        self.assertIn("Senza formattazione", f("ciao", formattato=True))

    def test_dati(self):
        self.assertEqual(f("a\tb\n1\t2")["Tabella Markdown"], "| a | b |\n| --- | --- |\n| 1 | 2 |")
        self.assertEqual(f('{"a":1}')["JSON ordinato"], '{\n  "a": 1\n}')
        self.assertEqual(f("5 miles", misura="8,05 km")["Convertito"], "8,05 km")
        self.assertEqual(f("", file=["/a/b c.txt"]), {"Percorso": "/a/b c.txt", "Solo il nome": "b c.txt", "Percorso tra virgolette": "'/a/b c.txt'"})
        self.assertEqual(I.forme("   "), [])
        self.assertLessEqual(len(I.forme("Riga Uno\tx\nriga due\ty", formattato=True, misura="z")), 8)


if __name__ == "__main__":
    unittest.main()
