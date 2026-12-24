"""Benvenuto e Ripristina: prove senza schermo."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools import ripristino, welcome


class Prove(unittest.TestCase):
    def test_sfondi(self):
        with tempfile.TemporaryDirectory() as d:
            for f in ("Mocha OS - Crema.png", "Mocha OS - Notte di luna.jpg", "Mocha OS - Notte di luna (esteso).jpg",
                      "Mocha OS - Lago all alba.png", "altro.png"):
                open(os.path.join(d, f), "w").close()
            self.assertEqual([x["nome"] for x in welcome.sfondi(d)], ["Notte di luna", "Crema", "Lago all'alba"])

    def test_programmi_solo_dalla_lista(self):
        self.assertEqual([c[0] for c in welcome.comandi(["org.gimp.GIMP", "--from=http://x", "com.altro.App"])], ["org.gimp.GIMP"])
        ids = [p[0] for p in welcome.PROGRAMMI]
        self.assertEqual(len(ids), len(set(ids)))

    def test_due_schermi(self):
        uno = [{"id": 0, "x": 0, "y": 0, "w": 1920, "h": 1080}]
        due = uno + [{"id": 1, "x": 1920, "y": 0, "w": 1080, "h": 1920}]
        pari = uno + [{"id": 1, "x": 1920, "y": 0, "w": 1920, "h": 1080}]
        sopra = uno + [{"id": 1, "x": 0, "y": 1080, "w": 1920, "h": 1080}]
        self.assertEqual([welcome.estendibile(x) for x in ([], uno, pari, sopra)], [False, False, True, False])
        s = {"file": "n", "esteso": "e", "verticale": "v"}
        self.assertEqual(welcome.scelta_sfondo(s, True, pari), ("span", {"all": "e"}))
        self.assertEqual(welcome.scelta_sfondo(s, False, due), ("per", {"0": "n", "1": "v"}))
        self.assertEqual(welcome.scelta_sfondo(dict(s, esteso=""), True, uno), ("per", {"0": "n"}))

    def test_coda_installazioni(self):
        a = welcome.Api()
        welcome.core.notify = lambda *x, **k: None
        a._accoda("Uno", "Uno", ["true"]); a._accoda("due", "Due", ["false"]); a._accoda("uno", "Uno", ["true"])
        while a._operaio:
            pass
        self.assertEqual(a._lavori, {"uno": "fatto", "due": "errore"})

    def test_menu_di_kde(self):
        import kcm
        self.assertEqual(kcm.comando([])[-1], "impostazioni")
        self.assertEqual(kcm.comando(["kcm_wallpaper"])[-1], "Sfondi")
        self.assertEqual(kcm.comando(["kcm_kscreen"])[-1], "schermi:kcm_kscreen")
        self.assertEqual(kcm.comando(["kcm_kwinrules"]), [kcm.KDE, "kcm_kwinrules"])
        self.assertEqual(kcm.comando(["kcm_networkmanagement", "--args", "Uuid=1"])[0], kcm.KDE)
        # come arriva davvero da plasma-open-settings
        self.assertEqual(kcm.comando(["kcm_mouse", "--args", "cm_mouse"])[-1], "input:kcm_mouse")
        self.assertEqual(kcm.comando(["plasma-open-settings", "--args", "lasma-open-settings"])[-1], "impostazioni")

    def test_script_plasma(self):
        self.assertIn('p.hiding="autohide"', welcome.dock_js("nascosto"))
        self.assertIn("if(true)", welcome.widget_js("meteo", True))
        self.assertRaises(KeyError, welcome.dock_js, "x")

    def test_snapshot(self):
        t = '{"root":[{"number":0,"date":"","description":"current"},{"number":3,"date":"2026-12-01 10:00:00","description":"a"},' \
            '{"number":7,"date":"2026-12-18 20:32:11","description":""}]}'
        self.assertEqual([(r["n"], r["quando"]) for r in ripristino.parse_snapshot(t)], [(7, "18/12/2026, 20:32"), (3, "01/12/2026, 10:00")])
        self.assertEqual(ripristino.parse_snapshot("rotto"), [])


if __name__ == "__main__":
    unittest.main()
