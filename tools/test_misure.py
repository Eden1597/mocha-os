"""Prove di misure, valute e orari dell'isola."""
import datetime
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools import misure as M  # noqa: E402

XML = "<Cube time='2026-12-21'>" + "".join("<Cube currency='%s' rate='%s'/>" % c for c in [("USD", 1.25), ("GBP", 0.8), ("JPY", 160)]
                                            + [("XX" + chr(65 + i), 2) for i in range(14)])


class Prove(unittest.TestCase):
    def setUp(self):
        import re
        tab = {c: float(v) for c, v in re.findall(r"currency='(\w+)' rate='([\d.]+)'", XML)}
        M.cambi = lambda rete=True: {"giorno": "2026-12-21", "cambi": dict(tab, EUR=1.0)}

    def r(self, t, **k):
        c = M.converti(t, **k)
        return c and c["a"]

    def test_da_soli(self):
        for t, a in [("5 miles", "8,05 km"), ("72 °F", "22,2 °C"), ("150 lbs", "68,04 kg"), ("60 mph", "97 km/h"), ("5'11\"", "1,8 m"),
                     ("1,500 miles", "2.414 km"), ("12 inches", "30,48 cm"), ("2 cups", "473 ml"), ("8 oz", "227 g"), ("1200 sq ft", "111,5 m²"),
                     ("$49.99", "39,99 €"), ("1.250,50 USD", "1.000,40 €"), ("£80", "100,00 €"), ("¥16,000", "100,00 €"), ("-40 °F", "-40 °C")]:
            self.assertEqual(self.r(t), a, t)

    def test_non_disturba(self):
        for t in ("20 km", "50 €", "5 in", "3 f", "ciao", "2026", "12*7", "Windows 11", "10 m", "iPhone 15", "20 USD in Texas domani", "5 stelle"):
            self.assertIsNone(self.r(t), t)

    def test_chiesto(self):
        for t, a in [("20 km", "12,43 miglia"), ("50 €", "62,50 USD"), ("20 km in miglia", "12,43 miglia"), ("100 usd in gbp", "64,00 GBP"),
                     ("quanto fa 10 kg in libbre?", "22,05 libbre"), ("0 °C", "32 °F"), ("5 in", "12,7 cm"), ("180 cm in piedi", "5,91 piedi")]:
            self.assertEqual(self.r(t, chiesto=True), a, t)
        self.assertIsNone(self.r("5 km in kg", chiesto=True))

    def test_orari(self):
        from zoneinfo import ZoneInfo
        ora = datetime.datetime(2026, 12, 22, 9, 0, tzinfo=ZoneInfo("Europe/Rome"))
        for t, a in [("3 PM EST", "21:00"), ("10:30 am PT", "19:30"), ("18:00 UTC", "19:00"), ("8 pm PST", "05:00 del giorno dopo")]:
            self.assertEqual(self.r(t, adesso=ora), a, t)
        self.assertIsNone(self.r("25:00 UTC", adesso=ora))

    def test_bce(self):
        d = M.leggi_bce(XML)
        self.assertEqual((d["giorno"], d["cambi"]["USD"], d["cambi"]["EUR"]), ("2026-12-21", 1.25, 1.0))
        with self.assertRaises(ValueError):
            M.leggi_bce("<html>errore</html>")

    def test_calcola(self):
        self.assertEqual(M.calcola("(2+3)*4**2"), 80)
        for t in ("9**9**9**9", "1/0", "__import__('os')", "2**(-1)**0.5", "a+1", "9" * 200):
            with self.assertRaises(ValueError, msg=t):
                M.calcola(t)


if __name__ == "__main__":
    unittest.main()
