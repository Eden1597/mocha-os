import json, os, re, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from store import Schema  # noqa: E402
from targets import panels, dock  # noqa: E402


def payload(js):
    return json.loads(json.loads(re.match(r'var [DC]=JSON\.parse\(("(?:[^"\\]|\\.)*")\)', js).group(1)))


class PanelsTest(unittest.TestCase):
    def setUp(self):
        self.v = Schema.load().defaults()

    def test_defaults_match_current_glass(self):
        d = dict(panels.colorizer_patch(self.v, "top."))
        self.assertTrue(d["backgroundColor.enabled"])        # barra in alto a pillole scure, bordo del colore d'accento
        self.assertTrue(d["border.enabled"])
        d = dict(panels.colorizer_patch(self.v, "dock."))
        self.assertEqual(d["backgroundColor.sourceType"], 1)
        self.assertEqual(d["backgroundColor.alpha"], 0.42)
        self.assertEqual(d["radius.corner.topLeft"], 23)
        self.assertTrue(d["blurBehind"])
        self.assertEqual(d["border.color.custom"], "#ffffff")

    def test_gradient_and_accent(self):
        self.v.update({"dock.bgMode": "gradient", "dock.gradFrom": "#112233", "dock.borderMode": "accent"})
        d = dict(panels.colorizer_patch(self.v, "dock."))
        self.assertEqual(d["backgroundColor.sourceType"], 5)
        self.assertEqual(d["backgroundColor.gradient.stops"][0]["color"], "#112233")
        self.assertEqual(d["border.color.systemColor"], "highlightColor")

    def test_script_one_line_with_geometry(self):
        self.v["dock.height"] = 72
        js = panels.script(self.v)
        self.assertNotIn("\n", js)
        data = payload(js)
        self.assertEqual(data["dock"]["geo"]["height"], 72)
        self.assertEqual(data["top"]["geo"]["hiding"], "dodgewindows")

    def test_no_panels(self):
        self.assertTrue(panels.apply(self.v, run=lambda js: "").startswith("saltato"))


class DockTest(unittest.TestCase):
    def test_config_mapping(self):
        v = Schema.load().defaults()
        v["dock.indicatorColor"] = "dominant"
        c = dock.config(v)
        self.assertEqual(c["iconSizePx"], 56)
        self.assertFalse(c["indicatorAccentColor"])
        self.assertTrue(c["indicatorDominantColor"])
        self.assertEqual(c["indicatorsEnabled"], 1)
        self.assertNotIn("height", c)
        self.assertEqual(payload(dock.script(v))["iconSizePx"], 56)


if __name__ == "__main__":
    unittest.main()


class EffectsTest(unittest.TestCase):
    def setUp(self):
        from store import Schema
        self.v = Schema.load().defaults()

    def test_islands_patch(self):
        from targets import panels
        self.assertEqual(panels.islands_patch(self.v, "top."), [("enabled", False)])
        self.v["top.islands"] = True
        d = dict(panels.islands_patch(self.v, "top."))
        self.assertTrue(d["enabled"])
        self.assertEqual(d["radius.corner.topLeft"], 10)
        self.assertIn("widgets.normal", panels.script(self.v))

    def test_glow_overrides_shadow(self):
        from targets import panels
        self.v["dock.glow"] = True
        d = dict(panels.colorizer_patch(self.v, "dock."))
        self.assertTrue(d["shadow.background.enabled"])
        self.assertEqual(d["shadow.background.color.systemColor"], "highlightColor")
        self.assertEqual(d["shadow.background.yOffset"], 0)

    def test_indicator_look(self):
        from targets import dock
        self.assertNotIn("indicatorLook", dock.config(self.v))
        self.v["dock.indicatorLook"] = "line"
        self.assertEqual(dock.config(self.v)["indicatorStyle"], 0)
