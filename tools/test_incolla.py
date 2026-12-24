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
        self.assertEqual(f("1. a\n2) b\n• c")["Elenco"], "• a\n• b\n• c")
        self.assertNotIn("minuscole", f("tutto minuscolo"))    # uguale all'originale: non si propone
        self.assertIn("Senza formattazione", f("ciao", formattato=True))

    def test_dati(self):
        self.assertEqual(f("a\tb\n1\t2")["Tabella Markdown"], "| a | b |\n| --- | --- |\n| 1 | 2 |")
        self.assertEqual(f('{"a":1}')["JSON ordinato"], '{\n  "a": 1\n}')
        self.assertEqual(f("5 miles", misura="8,05 km")["Convertito"], "8,05 km")
        self.assertEqual(f("", file=["/a/b c.txt"]), {"Percorso": "/a/b c.txt", "Solo il nome": "b c.txt", "Percorso tra virgolette": "'/a/b c.txt'"})
        self.assertEqual(I.forme("   "), [])
        self.assertLessEqual(len(I.forme("Riga Uno\tx\nriga due\ty", formattato=True, misura="z")), 8)

    def test_tabella_da_frase(self):
        r = I.forme("Farina 200 g, uova 2, latte mezzo litro", formattato=True)
        self.assertEqual([x["nome"] for x in r][:4], ["Senza formattazione", "Elenco", "Tabella", "Senza spazi in più"][:3] + ["MAIUSCOLE"])   # l'ordine del video
        t = r[2]
        self.assertEqual(t["testo"], "Farina\t200 g\nUova\t2\nLatte\tmezzo litro")
        self.assertEqual(t["anteprima"], "Farina | 200 g ⏎ Uova | 2 ⏎ Latte | mezzo litro")
        self.assertEqual(t["html"].count("<tr>"), 3)
        v = lambda x: I.voci(x)[1]
        self.assertEqual(v("200 g di farina, 2 uova e mezzo litro di latte"), [("Farina", "200 g"), ("Uova", "2"), ("Latte", "mezzo litro")])
        self.assertEqual(v("Affitto: 650 €\nLuce: 48,20 €"), [("Affitto", "650 €"), ("Luce", "48,20 €")])
        self.assertEqual(v("burro 1,5 kg; sale q.b."), [("Burro", "1,5 kg"), ("Sale", "q.b.")])
        self.assertEqual(I.voci("Ingredienti: farina 200 g, uova 2"), ("Ingredienti", [("Farina", "200 g"), ("Uova", "2")]))
        self.assertEqual(v("- pane 2\n- vino 1"), [("Pane", "2"), ("Vino", "1")])

    def test_frasi_normali(self):
        for t in ("Ciao, come va? Ci vediamo domani", "Arrivo alle 9, poi andiamo al mare", "Sono andato al mare, era bello",
                  "Roma, 24 dicembre 2026", "uova 2", "Il gatto, il cane e la volpe"):
            self.assertEqual(I.voci(t)[1], [], t)
            self.assertNotIn("Tabella", f(t), t)

    def test_html_sicuro(self):
        self.assertIn("&lt;b&gt;", I.html_tabella([["<b>", "1"]]))


if __name__ == "__main__":
    unittest.main()
