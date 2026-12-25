"""Prove di «Giornata»: quale momento si propone di riprendere, e quando è meglio non proporre niente."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools import today as G  # noqa: E402

M = 60


def seg(app, a, b):
    return {"app": app, "name": app.capitalize(), "icon": "x", "start": a * M, "end": b * M}


def giorno(*s, file=()):
    return {"label": "Martedì 22 dicembre", "segments": list(s), "files": [{"path": "/x/" + n, "name": n, "t": t * M} for n, t in file]}


class Giornata(unittest.TestCase):
    def test_blocchi(self):
        g = [seg("writer", 0, 40), seg("firefox", 45, 60), seg("writer", 120, 130), seg("mochaglass-studio", 131, 190)]
        self.assertEqual(G.blocchi(g), [(0, 60 * M, 55 * M), (120 * M, 130 * M, 10 * M)])

    def test_propone_il_file(self):
        r = G.ripresa(giorno(seg("writer", 0, 40), seg("firefox", 40, 60), file=[("Preventivo cucina.odt", 30)]), 0, 200 * M)
        self.assertEqual((r["sopra"], r["titolo"]), ("Stavi lavorando a", "Preventivo cucina"))
        self.assertTrue(r["sotto"].startswith("Writer e Firefox, fino alle "))
        self.assertEqual((r["apps"], r["files"]), (["writer", "firefox"], ["/x/Preventivo cucina.odt"]))

    def test_senza_file(self):
        r = G.ripresa(giorno(seg("firefox", 0, 60)), 1, 5000 * M)
        self.assertEqual((r["sopra"], r["titolo"]), ("Stavi usando", "Firefox"))
        self.assertTrue(r["sotto"].startswith("Ieri fino alle "))

    def test_non_quello_che_fai_adesso(self):
        """Se lavori da un'ora, «riprendi» è quello di prima della pausa, non quello che hai già davanti."""
        g = giorno(seg("writer", 0, 40), seg("firefox", 120, 178))
        self.assertEqual(G.ripresa(g, 0, 180 * M)["titolo"], "Writer")

    def test_niente_da_riprendere(self):
        self.assertEqual(G.ripresa(giorno(), 0, 100 * M), {})
        self.assertEqual(G.ripresa(giorno(seg("firefox", 0, 2)), 0, 100 * M), {})                    # due minuti non sono un lavoro
        self.assertEqual(G.ripresa(giorno(seg("python3.15", 0, 50), seg("mochaglass-tools", 50, 90)), 0, 200 * M), {})

    def test_cerca_indietro(self):
        giorni = {0: giorno(), 1: giorno(), 2: giorno(seg("kate", 0, 30))}
        r = G.cerca_ripresa(lambda o: giorni.get(o, giorno()), 5000 * M)
        self.assertEqual((r["offset"], r["titolo"]), (2, "Kate"))
        self.assertTrue(r["sotto"].startswith("Martedì 22 dicembre, fino alle "))
        self.assertEqual(G.cerca_ripresa(lambda o: giorno(), 0), {})

    def test_acqua_e_pause(self):
        self.assertEqual(G.acqua_e_pause({}), "Spenti")
        self.assertEqual(G.acqua_e_pause({"acqua": {"attivo": True}}), "Acceso: acqua")
        self.assertEqual(G.acqua_e_pause({"acqua": {"attivo": True}, "pausa": {"attivo": True}}), "Accesi: acqua e pause")


if __name__ == "__main__":
    unittest.main()
