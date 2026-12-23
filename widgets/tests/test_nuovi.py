"""Conto alla rovescia (date, Pasqua, feste) e consigli dell'orologio."""
import datetime
import importlib.util
import os
import tempfile
_PROVE = tempfile.TemporaryDirectory(prefix="mocha-prove-"); tempfile.tempdir = _PROVE.name      # si svuota da sola alla fine
import unittest

QUI = os.path.dirname(os.path.abspath(__file__))


def carica(nome):
    spec = importlib.util.spec_from_file_location(nome, os.path.join(QUI, "../code/%s.py" % nome))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


H = carica("hub")
C = carica("consigli")


class Date(unittest.TestCase):
    def test_pasqua(self):
        self.assertEqual(H.pasqua(2026), datetime.date(2026, 4, 5))
        self.assertEqual(H.pasqua(2027), datetime.date(2027, 3, 28))
        self.assertEqual(H.pasqua(2030), datetime.date(2030, 4, 21))

    def test_leggi_data(self):
        self.assertEqual(H.leggi_data("12/03 Compleanno di Anna"), (12, 3, None, "Compleanno di Anna"))
        self.assertEqual(H.leggi_data("3 agosto 2027 Partenza"), (3, 8, 2027, "Partenza"))
        self.assertEqual(H.leggi_data("1-6-27 Mare"), (1, 6, 2027, "Mare"))
        self.assertIsNone(H.leggi_data("31/02 Impossibile"))
        self.assertIsNone(H.leggi_data("Compleanno"))

    def test_29_febbraio_negli_anni_non_bisestili(self):
        self.assertEqual(H.prossima(29, 2, None, datetime.date(2026, 3, 1)), datetime.date(2028, 2, 29))

    def test_conto_mie_prima_delle_feste_e_senza_doppioni(self):
        with tempfile.TemporaryDirectory() as d:
            H.DATE = os.path.join(d, "date.json")
            H.save(H.DATE, [{"g": 25, "m": 12, "a": None, "nome": "Natale"}, {"g": 20, "m": 12, "a": None, "nome": "Cena"}])
            v = H.conto(datetime.date(2026, 12, 17))
            self.assertEqual([x["nome"] for x in v[:2]], ["Cena", "Natale"])
            self.assertTrue(v[1]["mia"])
            self.assertEqual(v[0]["giorni"], 3)
            self.assertEqual(sum(1 for x in v if x["nome"] == "Natale"), 1)


class Orologio(unittest.TestCase):
    def test_ore_piccole_propone_relax(self):
        C.cambio_ora = lambda *a, **k: None
        C.HOME = tempfile.mkdtemp()
        t = C.orologio({}, datetime.datetime(2026, 12, 17, 1, 10))
        self.assertEqual(t["azione"]["arg"], "relax")
        self.assertEqual(C.orologio({}, datetime.datetime(2026, 12, 17, 15, 0)), {})


if __name__ == "__main__":
    unittest.main()
