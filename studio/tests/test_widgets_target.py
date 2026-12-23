import json, os, sys, tempfile, unittest
_PROVE = tempfile.TemporaryDirectory(prefix="mocha-prove-"); tempfile.tempdir = _PROVE.name      # si svuota da sola alla fine
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from store import Schema  # noqa: E402
from targets import widgets  # noqa: E402
from targets.common import Skip  # noqa: E402

OK = lambda *a, **k: SimpleNamespace(stdout="ok\n")  # noqa: E731


class WidgetsTargetTest(unittest.TestCase):
    def setUp(self):
        self.vals = Schema.load().defaults()
        self.tmp = tempfile.mkdtemp()
        self.choices = os.path.join(self.tmp, "scelte.json")
        self.style = os.path.join(self.tmp, "stile.json")

    def apply(self, present, ran=None, **kw):
        ran = [] if ran is None else ran

        def run(js):
            ran.append(js)
            return ",".join(present) if js == widgets.script_present() else "ok"
        return widgets.apply(self.vals, run=run, cmd=kw.get("cmd", OK), choices_path=self.choices, style_path=self.style), ran

    def test_all_listed(self):
        self.assertEqual(len(widgets.WIDGETS), 14)
        for key, *_ in widgets.WIDGETS:
            self.assertIn("wid.show." + key, self.vals)

    def test_first_run_touches_nothing(self):
        present = ["org.cristiano.mgweather", "org.cristiano.mgnotes"]
        res, ran = self.apply(present)
        self.assertEqual(res, "ok")
        self.assertEqual(ran, [widgets.script_present()])          # solo la lettura
        self.assertTrue(json.load(open(self.choices)))

    def test_only_changed_widget_is_added_or_removed(self):
        present = ["org.cristiano.mgweather"]
        self.apply(present)
        self.vals["wid.show.notes"] = True
        self.vals["wid.show.weather"] = False
        res, ran = self.apply(present)
        self.assertTrue(any('"org.cristiano.mgnotes"' in js and "addWidget" in js for js in ran))
        self.assertTrue(any('"org.cristiano.mgweather"' in js and "remove()" in js for js in ran))
        self.assertEqual(len(ran), 3)

    def test_scripts_are_one_line(self):
        for js in (widgets.script_present(), widgets.script_remove("x"), widgets.script_add("x", 384, 192)):
            self.assertNotIn("\n", js)

    def test_style_all_and_one(self):
        st = widgets.style_conf(self.vals)
        self.assertEqual(st["*"], {"stile": "vetro", "trasparenza": 0.13, "raggio": 26, "ombra": True})
        self.assertEqual([k for k in st if k not in ("*", "opt")], [])
        self.vals["wid.stile"] = "fumo"
        self.vals["wid.music.stile"] = "pieno"
        st = widgets.style_conf(self.vals)
        self.assertEqual(st["*"]["stile"], "fumo")
        self.assertEqual(st["org.cristiano.mgmusic"], {"stile": "pieno"})

    def test_widget_options_go_to_opt(self):
        self.vals["wid.battery.soglia"] = 15
        self.vals["wid.photos.consigli"] = False
        st = widgets.style_conf(self.vals)
        self.assertEqual(st["opt"]["battery"]["soglia"], 15)
        self.assertIs(st["opt"]["photos"]["consigli"], False)
        self.assertNotIn("stile", st["opt"].get("music", {}))

    def test_city_problem_reported(self):
        def cmd(*a, **k):
            return SimpleNamespace(stdout="errore: citta' non trovata\n" if a[2] == "city" else "ok\n")
        res, _ = self.apply([], cmd=cmd)
        self.assertIn("non trovata", res)

    def test_dead_plasma(self):
        def dead(js):
            raise Skip("Plasma non risponde")
        res = widgets.apply(self.vals, run=dead, cmd=OK, choices_path=self.choices, style_path=self.style)
        self.assertTrue(res.startswith("saltato"))


if __name__ == "__main__":
    unittest.main()
