import os, tempfile, unittest
_PROVE = tempfile.TemporaryDirectory(prefix="mocha-prove-"); tempfile.tempdir = _PROVE.name      # si svuota da sola alla fine
from mochastore import theme


class ThemeTest(unittest.TestCase):
    def test_accent_reads_file(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as f:
            f.write("#80d7f0\n")
        self.assertEqual(theme.accent(f.name), "#80d7f0")
        os.unlink(f.name)

    def test_accent_fallback(self):
        self.assertEqual(theme.accent("/nonexistent/accent"), "#89dceb")

    def test_accent_rejects_garbage(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as f:
            f.write("not a colour")
        self.assertEqual(theme.accent(f.name), "#89dceb")
        os.unlink(f.name)

    def test_source_colors(self):
        self.assertEqual(theme.SOURCE_COLORS, {
            "flathub": "#89dceb", "fedora": "#89b4fa", "rpmfusion": "#fab387",
            "terra": "#a6e3a1", "copr": "#f9e2af", "appimage": "#cba6f7",
            "kdestore": "#f5c2e7"})


if __name__ == "__main__":
    unittest.main()
