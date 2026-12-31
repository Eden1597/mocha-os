"""Luce vera: trova la luna, non inventa luci, e non chiede moduli che un sistema appena installato non ha."""
import re, unittest
from PIL import Image, ImageDraw
import luce


def notte(raggio=0, x=600, y=120):
    im = Image.new("RGB", (800, 450), "#14122a")
    if raggio:
        ImageDraw.Draw(im).ellipse((x - raggio, y - raggio, x + raggio, y + raggio), fill="#ffe8c8")
    return im


class Luce(unittest.TestCase):
    def test_trova_la_luna(self):
        x, y, colore = luce.cerca(notte(30))
        self.assertAlmostEqual(x, 600 / 800, delta=.02)
        self.assertAlmostEqual(y, 120 / 450, delta=.03)
        self.assertRegex(colore, r"^#[0-9a-f]{6}$")

    def test_senza_luna(self):
        self.assertIsNone(luce.cerca(notte()))

    def test_due_luci_o_troppo_grande(self):
        im = notte(30); ImageDraw.Draw(im).ellipse((100, 300, 160, 360), fill="#ffe8c8")
        self.assertIsNone(luce.cerca(im))
        self.assertIsNone(luce.cerca(notte(110, 400, 225)))

    def test_niente_numpy(self):
        with open(luce.__file__) as f:
            self.assertIsNone(re.search(r"^\s*(import|from) numpy", f.read(), re.M))


if __name__ == "__main__":
    unittest.main()
