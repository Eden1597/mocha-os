import datetime
import importlib.util
import json
import os
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("consigli", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../code/consigli.py"))
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)


class Consigli(unittest.TestCase):
    def test_memoria(self):
        self.assertAlmostEqual(C.meminfo("MemTotal: 1000 kB\nMemAvailable: 250 kB\n"), 75)
        self.assertEqual(C.meminfo(""), 0)

    def test_processo_piu_pesante_raggruppa(self):
        ps = "  500000 firefox\n  400000 Isolated Web Co\n 2000000 claude\n 300000 firefox\n"
        self.assertEqual(C.top_process(ps), ("Claude", 2000000))
        self.assertIsNone(C.top_process(""))

    def test_durata_e_gb(self):
        self.assertEqual(C.durata(95 * 60), "1 h 35")
        self.assertEqual(C.durata(20 * 60), "20 min")
        self.assertEqual(C.gb(2831155), "2,7 GB")

    def test_ricordi_stesso_giorno_anni_passati(self):
        oggi = datetime.date(2026, 12, 17)
        ts = lambda y, m, d: int(datetime.datetime(y, m, d, 12).timestamp())
        foto = [{"path": "a", "date": ts(2024, 12, 17)}, {"path": "b", "date": ts(2025, 12, 17)},
                {"path": "c", "date": ts(2025, 12, 16)}, {"path": "d", "date": ts(2026, 12, 17)}]
        r = C.ricordi(foto, oggi)
        self.assertEqual([f["path"] for f in r], ["a", "b"])
        self.assertEqual(r[0]["anni"], 2)

    def test_seduta_si_azzera_dopo_una_pausa(self):
        with tempfile.TemporaryDirectory() as d:
            t = datetime.datetime(2026, 12, 22, 0, 30).timestamp()
            def giorno(g, *pezzi):
                json.dump({"timeline": [["app", t + a * 60, t + b * 60] for a, b in pezzi]}, open(os.path.join(d, g + ".json"), "w"))
            self.assertEqual(C.seduta(t, d), 0)                     # niente di registrato
            giorno("2026-12-21", (-200, -120), (-60, -31))
            giorno("2026-12-22", (-30, -10), (-8, -1))              # a cavallo della mezzanotte, con pause brevi
            self.assertEqual(C.seduta(t, d), 3600)
            self.assertEqual(C.seduta(t + 600, d), 0)               # 11 minuti lontano: pausa fatta

    def test_rinvia_sposta_solo_quelli_scaduti(self):
        with tempfile.TemporaryDirectory() as d:
            C.REMINDERS = os.path.join(d, "p.json")
            now = datetime.datetime(2026, 12, 17, 10).timestamp()
            json.dump([{"id": "a", "at": int(now) - 3600, "text": "x", "notified": 5},
                       {"id": "b", "at": int(now) + 3600, "text": "y"},
                       {"id": "c", "at": int(now) - 3600, "text": "z", "done": True}], open(C.REMINDERS, "w"))
            self.assertEqual(C.rinvia(now), 1)
            items = {i["id"]: i for i in json.load(open(C.REMINDERS))}
            self.assertEqual(datetime.datetime.fromtimestamp(items["a"]["at"]), datetime.datetime(2026, 12, 18, 9))
            self.assertEqual(items["a"]["notified"], 0)
            self.assertEqual(items["b"]["at"], int(now) + 3600)

    def test_nota_con_un_quando(self):
        notes = [{"id": "1", "text": "comprare il latte", "ts": 3},
                 {"id": "2", "text": "chiamare Marco domani alle 9", "ts": 2},
                 {"id": "3", "text": "dentista domani alle 10", "ts": 1}]
        n, (quando, cosa) = C.note_quando(notes, [])
        self.assertEqual(n["id"], "2")
        self.assertEqual(quando.hour, 9)
        self.assertEqual(C.note_quando(notes, ["2"])[0]["id"], "3")    # una nota gia' proposta non torna

    def test_widget_sconosciuto_non_rompe(self):
        self.assertEqual(C.CONSIGLI.get("nessuno"), None)


if __name__ == "__main__":
    unittest.main()
