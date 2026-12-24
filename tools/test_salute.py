"""Prove di «Salute»: cosa conta come problema e cosa dice il riquadro in alto."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools import salute as S  # noqa: E402

G = 1024 ** 3
ORA = 1_800_000_000
OK = {"disco": "x", "nome": "Casa", "ultima": ORA - 3600, "completa": True}


class Salute(unittest.TestCase):
    def test_tutto_bene(self):
        v = [S.v_spazio(476 * G, 262 * G, "ok"), S.v_copia(OK, "ok", True, ORA), S.v_driver([{"nome": "a", "funziona": True}]),
             S.v_aggiornamenti({"rpm": 0, "flatpak": 0}), S.v_ripristino(ORA - 90000, ORA)]
        g = S.giudizio(v)
        self.assertEqual((g["titolo"], g["bene"], g["passi"]), ("Tutto a posto", True, []))
        self.assertEqual(v[0]["valore"], "262 GB")
        self.assertEqual(v[-1]["valore"], "Ieri")

    def test_non_sono_problemi(self):
        """Aggiornamenti, copie mai accese, un momento di lavoro e un driver senza soluzione: si vedono, ma non allarmano."""
        v = [S.v_aggiornamenti({"rpm": 30, "flatpak": 7}), S.v_copia({}, "info", False, ORA), S.v_velocita({"kind": "cpu", "apps": []}),
             S.v_driver([{"nome": "a", "funziona": False, "consigli": []}])]
        g = S.giudizio(v)
        self.assertEqual(g["titolo"], "Tutto a posto")
        self.assertIn("37 aggiornamenti", g["sotto"])
        self.assertIn("un aggiornamento", S.giudizio([S.v_aggiornamenti({"rpm": 1, "flatpak": 0})])["sotto"])

    def test_problemi(self):
        copia = S.v_copia(dict(OK, ultima=ORA - 20 * 86400), "warn", True, ORA)
        drv = S.v_driver([{"nome": "Ricevitore", "funziona": False, "consigli": [{"installato": False}]}])
        self.assertEqual((copia["valore"], copia["auto"]), ("20 giorni fa", True))
        self.assertEqual(S.giudizio([drv])["titolo"], "Manca un driver")
        g = S.giudizio([drv, copia])
        self.assertEqual((g["titolo"], g["auto"], len(g["passi"])), ("Due cose da sistemare", 1, 2))
        self.assertEqual(g["sotto"], "Manca un driver e la copia dei file è vecchia.")
        disco = S.v_altro({"id": "disk", "title": "Disco", "state": "bad", "detail": "x"})
        self.assertEqual(S.giudizio([drv, copia, disco])["passi"][0]["id"], "disk")          # il più grave per primo

    def test_mai_da_solo(self):
        """Quello che toglie o installa qualcosa non è mai un passo automatico."""
        for v in (S.v_spazio(100 * G, 2 * G, "bad"), S.v_driver([{"nome": "a", "funziona": False, "consigli": [{}]}]),
                  S.v_copia(dict(OK, ultima=ORA - 20 * 86400), "warn", False, ORA), S.v_copia(dict(OK, completa=False), "warn", True, ORA)):
            self.assertFalse(v["auto"], v["id"])
            self.assertTrue(v["passo"])

    def test_ancora_in_corso(self):
        g = S.giudizio([S.v_spazio(100 * G, 2 * G, "bad")], pronto=False)
        self.assertEqual((g["bene"], g["passi"]), (False, []))


if __name__ == "__main__":
    unittest.main()
