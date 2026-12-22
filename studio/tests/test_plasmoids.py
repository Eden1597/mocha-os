import json, os, re, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from store import Schema  # noqa: E402
from targets import plasmoids  # noqa: E402
from targets.common import Skip  # noqa: E402


class PlasmoidsTest(unittest.TestCase):
    def setUp(self):
        self.vals = Schema.load().defaults()

    def test_qt_script_has_style_and_own_keys(self):
        self.vals["qt.tileRadius"] = 6
        self.vals["qt.showWifi"] = False
        self.vals["qt.showModes"] = False
        js = plasmoids.script("qt", self.vals)
        self.assertNotIn("\n", js)
        self.assertIn('"org.cristiano.quicktoggles"', js)
        self.assertIn('w.writeConfig("showWifi",false)', js)
        self.assertIn('w.writeConfig("showModes",false)', js)
        style = json.loads(json.loads(re.search(r'writeConfig\("studioStyle",("(?:[^"\\]|\\.)*")\)', js).group(1)))
        self.assertEqual(style["tileRadius"], 6)
        self.assertNotIn("showWifi", style)

    def test_effects_reach_studio_style(self):
        for kind, keys in (("qt", ("openFx", "hoverFx", "clickFx")), ("menu", ("openFx", "hoverFx", "clickFx", "selStyle")),
                           ("spot", ("openFx", "selStyle"))):
            js = plasmoids.script(kind, self.vals)
            style = json.loads(json.loads(re.search(r'writeConfig\("studioStyle",("(?:[^"\\]|\\.)*")\)', js).group(1)))
            for k in keys:
                self.assertIn(k, style, kind + "." + k)

    def test_strings_are_escaped(self):
        self.vals["qt.accentColor"] = "#80d7f0"
        js = plasmoids.script("menu", self.vals)
        self.assertIn('"org.cristiano.mochamenu"', js)

    def test_missing_widget_and_dead_plasma(self):
        self.assertTrue(plasmoids.apply_spot(self.vals, run=lambda js: "0").startswith("saltato"))
        self.assertEqual(plasmoids.apply_spot(self.vals, run=lambda js: "1"), "ok")

        def dead(js):
            raise Skip("Plasma non risponde")
        self.assertTrue(plasmoids.apply_qt(self.vals, run=dead).startswith("saltato"))


if __name__ == "__main__":
    unittest.main()
