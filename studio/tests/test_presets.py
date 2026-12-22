import os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from presets_color import NAMES, preset_color, luminance  # noqa: E402


class PresetColorTest(unittest.TestCase):
    def test_names(self):
        self.assertEqual(NAMES, ["accento", "rosso", "pesca", "giallo", "verde", "salvia", "azzurro",
                                 "blu", "lilla", "rosa", "bianco"])

    def test_keeps_alpha(self):
        c = preset_color("rosso", "#7a12121c", dark=True)
        self.assertTrue(c.startswith("#7a"), c)
        self.assertEqual(len(c), 9)

    def test_dark_variant(self):
        self.assertLess(luminance(preset_color("giallo", "#1e1e2e", dark=True)), 0.2)
        self.assertGreater(luminance(preset_color("giallo", "#cdd6f4", dark=False)), 0.6)

    def test_opaque_stays_rrggbb(self):
        self.assertEqual(preset_color("rosso", "#cdd6f4", dark=False), "#f38ba8")

    def test_accent(self):
        self.assertEqual(preset_color("accento", "#cdd6f4", dark=False, accent="#80d7f0"), "#80d7f0")


if __name__ == "__main__":
    unittest.main()
