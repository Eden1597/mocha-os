import datetime
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools import reminders, ripeti  # noqa: E402

D = datetime.datetime
NOW = D(2026, 12, 25, 14, 20)          # venerdì


class Frasi(unittest.TestCase):
    def test_frasi(self):
        for t, quando, cosa, detto in (
                ("ogni lunedì alle 8 spazzatura", D(2026, 12, 28, 8), "Spazzatura", "ogni lunedì"),
                ("ogni giorno alle 6 sveglia", D(2026, 12, 26, 6), "Sveglia", "ogni giorno"),
                ("tutti i giorni alle 15 pillola", D(2026, 12, 25, 15), "Pillola", "ogni giorno"),
                ("ogni mattina di annaffiare", D(2026, 12, 26, 9), "Annaffiare", "ogni giorno"),
                ("ogni sera alle 10 di chiudere il gas", D(2026, 12, 25, 22), "Chiudere il gas", "ogni giorno"),
                ("ogni venerdì alle 18 calcetto", D(2026, 12, 25, 18), "Calcetto", "ogni venerdì"),
                ("ogni venerdì alle 9 mercato", D(2027, 1, 1, 9), "Mercato", "ogni venerdì"),
                ("dal lunedì al venerdì alle 13 pranzo", D(2026, 12, 28, 13), "Pranzo", "dal lunedì al venerdì"),
                ("il 5 di ogni mese affitto", D(2027, 1, 5, 9), "Affitto", "il 5 di ogni mese"),
                ("ogni 31 del mese conti", D(2026, 12, 31, 9), "Conti", "il 31 di ogni mese"),
                ("ogni anno il 3 maggio compleanno di Ada", D(2027, 5, 3, 9), "Compleanno di Ada", "ogni anno, il 3 maggio"),
                ("ogni 2 settimane lavare l'auto", D(2027, 1, 8, 9), "Lavare l'auto", "ogni 2 settimane")):
            r = reminders.parse_ogni("ricordami " + t, NOW)
            self.assertIsNotNone(r, t)
            self.assertEqual((r[0], r[1], r[2]["detto"]), (quando, cosa, detto), t)

    def test_senza_ripetizione(self):
        self.assertIsNone(reminders.parse_ogni("ricordami domani alle 9 di comprare ogni ingrediente", NOW)[2])


class Giro(unittest.TestCase):
    def it(self, at, **o):
        return {"id": "a", "at": int(at.timestamp()), "text": "x", "done": False, "ogni": ripeti.completa(dict({"n": 1}, **o), at)}

    def test_scatta_e_lascia_il_prossimo(self):
        v = ripeti.avanza([self.it(D(2026, 12, 25, 14), u="settimane")], NOW.timestamp())
        self.assertEqual([("ogni" in i, i["done"]) for i in v], [(False, False), (True, False)])
        self.assertEqual(D.fromtimestamp(v[1]["at"]), D(2027, 1, 1, 14))
        self.assertEqual(ripeti.avanza(v, NOW.timestamp()), v)          # una volta sola
        self.assertEqual(ripeti.ferma(v, "a"), v[:1])

    def test_pc_spento_per_giorni(self):
        v = ripeti.avanza([self.it(D(2026, 12, 20, 9), u="giorni")], NOW.timestamp())
        self.assertEqual(len(v), 2)
        self.assertTrue(v[0]["done"])
        self.assertEqual(D.fromtimestamp(v[1]["at"]), D(2026, 12, 26, 9))

    def test_spuntato_prima(self):
        v = ripeti.avanza([self.it(D(2026, 12, 28, 9), u="giorni")], NOW.timestamp(), "a")
        self.assertEqual(D.fromtimestamp(v[1]["at"]), D(2026, 12, 29, 9))

    def test_fine_mese_e_ora_legale(self):
        o = ripeti.completa({"u": "mesi", "n": 1}, D(2027, 1, 31, 9))
        d, v = D(2027, 1, 31, 9), []
        for _ in range(3):
            d = ripeti.prossimo(d, o)
            v.append((d.month, d.day, d.hour))
        self.assertEqual(v, [(2, 28, 9), (3, 31, 9), (4, 30, 9)])

    def test_calendario(self):
        e = reminders.ics_event(NOW, "Uno", "u1", {"u": "mesi", "n": 1, "g": 31})
        self.assertIn("DTSTART:20261225T142000\r\n", e)
        self.assertIn("RRULE:FREQ=MONTHLY;BYMONTHDAY=28,29,30,31;BYSETPOS=-1\r\n", e)
        f = reminders.ics_event(NOW, "Due", "u2")
        self.assertNotIn("RRULE", f)
        self.assertEqual(reminders.senza_evento("BEGIN:VCALENDAR\r\n" + e + f + "END:VCALENDAR\r\n", "u1"), "BEGIN:VCALENDAR\r\n" + f + "END:VCALENDAR\r\n")


if __name__ == "__main__":
    unittest.main()
