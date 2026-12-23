"""Prove di pulizia, «perché è lento», promemoria e PDF."""
import datetime
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools import cleanup, pdf, reminders, slow  # noqa: E402

NOW = datetime.datetime(2026, 12, 13, 18, 30)       # domenica


class Reminders(unittest.TestCase):
    def check(self, text, when, what):
        r = reminders.parse(text, NOW)
        self.assertIsNotNone(r, text)
        self.assertEqual(r[0].strftime("%d/%m %H:%M"), when, text)
        self.assertEqual(r[1], what, text)

    def test_phrases(self):
        self.check("ricordami domani alle 9 di chiamare Luca", "14/12 09:00", "Chiamare Luca")
        self.check("ricordami tra 20 minuti di togliere la pasta", "13/12 18:50", "Togliere la pasta")
        self.check("ricordami venerdì alle 15:30 dentista", "18/12 15:30", "Dentista")
        self.check("ricordami il 20 dicembre di pagare la bolletta", "20/12 09:00", "Pagare la bolletta")
        self.check("ricordami stasera di chiamare la mamma", "13/12 21:00", "Chiamare la mamma")
        self.check("ricordami alle 3 di portare fuori il cane", "14/12 15:00", "Portare fuori il cane")
        self.check("ricordami lunedì prossimo alle 9 e mezza riunione con Giulia", "14/12 09:30", "Riunione con Giulia")
        self.check("ricordami il 5 di rinnovare l'assicurazione", "05/01 09:00", "Rinnovare l'assicurazione")
        self.check("ricordami alle 9 di sera di spegnere il forno", "13/12 21:00", "Spegnere il forno")

    def test_no_when(self):
        self.assertIsNone(reminders.parse("ricordami di fare la spesa", NOW))

    def test_ics(self):
        ev = reminders.ics_event(NOW, "Pagare, subito; ora", "x1")
        self.assertIn(r"SUMMARY:Pagare\, subito\; ora", ev)
        self.assertIn("UID:x1", ev)


class Pdf(unittest.TestCase):
    def test_range(self):
        self.assertEqual(pdf.valid_range("1-3, 5, 8-", 10), "1-3,5,8-z")
        self.assertIsNone(pdf.valid_range("0", 10))
        self.assertIsNone(pdf.valid_range("4-2", 10))
        self.assertIsNone(pdf.valid_range("12", 10))
        self.assertIsNone(pdf.valid_range("tutte", 10))


class Cleanup(unittest.TestCase):
    def test_duplicates(self):
        content = {"/a/x.jpg": "h1", "/b/x (copia).jpg": "h1", "/c/y.jpg": "h2", "/d/z.jpg": "h3"}
        entries = [("/a/x.jpg", 100), ("/b/x (copia).jpg", 100), ("/c/y.jpg", 100), ("/d/z.jpg", 50)]
        g = cleanup.duplicate_groups(entries, content.get)
        self.assertEqual(g, [(100, ["/a/x.jpg", "/b/x (copia).jpg"])])

    def test_flatpak(self):
        out = "        ID                              Branch    Op\n 1.     org.gtk.Gtk3theme.Breeze        3.22      r\n 2.     org.kde.Platform                5.15-23.08 r\n"
        self.assertEqual(cleanup.unused_flatpaks(out), ["org.gtk.Gtk3theme.Breeze 3.22", "org.kde.Platform 5.15-23.08"])


class Slow(unittest.TestCase):
    def test_verdict(self):
        self.assertEqual(slow.verdict(20, 92, 0, 0, 0)[0], "mem")
        self.assertEqual(slow.verdict(95, 40, 0, 0, 0)[0], "cpu")
        self.assertEqual(slow.verdict(10, 40, 0, 300, 0)[0], "disk")
        self.assertEqual(slow.verdict(10, 40, 0, 0, 97)[0], "gpu")
        self.assertEqual(slow.verdict(5, 40, 0, 0, 3)[0], "ok")

    def test_group_and_names(self):
        self.assertEqual(slow.nice_name("Isolated Web Co", ""), "Firefox (una scheda)")
        self.assertEqual(slow.nice_name("python3", "python3\0/x/mochaglass-auto/auto.py\0"), "Mocha OS")
        self.assertEqual(slow.nice_name("akonadi_imap_re", "/usr/bin/akonadi_imap_resource\0"), slow.POSTA)
        self.assertEqual(slow.nice_name("mysqld", "/usr/bin/mysqld\0--datadir=/h/.local/share/akonadi/db\0"), slow.POSTA)
        self.assertEqual(slow.nice_name("mysqld", "/usr/bin/mysqld\0"), "Mysqld")
        self.assertTrue(all(len(c) <= 15 for c in slow.SYSTEM), "i nomi dei processi si fermano a 15 lettere")
        rows = [{"pid": 1, "name": "Firefox", "cpu": 10, "mem": 5, "io": 0, "stopped": False, "system": False, "icon": "firefox"},
                {"pid": 2, "name": "Firefox", "cpu": 5, "mem": 5, "io": 1, "stopped": False, "system": False, "icon": "firefox"}]
        g = slow.group(rows)
        self.assertEqual(len(g), 1)
        self.assertEqual((g[0]["cpu"], g[0]["mem"], g[0]["pids"]), (15, 10, [1, 2]))


if __name__ == "__main__":
    unittest.main()
