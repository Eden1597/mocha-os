import os, sys, tempfile, unittest
_PROVE = tempfile.TemporaryDirectory(prefix="mocha-prove-"); tempfile.tempdir = _PROVE.name      # si svuota da sola alla fine

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from store import Schema  # noqa: E402
from targets import accent, palette, kwin, theme  # noqa: E402
import engine  # noqa: E402


class SystemTargetsTest(unittest.TestCase):
    def setUp(self):
        self.v = Schema.load().defaults()

    def test_angoli_attivi(self):
        self.v.update({"kwin.corner.tl": "grid", "kwin.corner.tr": "overview", "kwin.corner.bl": "overview", "kwin.corner.br": "lock", "kwin.focus": "high"})
        d = {(g[0], k): x for _f, g, k, x in kwin.writes(self.v)}
        self.assertEqual(d["Effect-overview", "BorderActivate"], "1,5")
        self.assertEqual(d["Effect-overview", "GridBorderActivate"], "7")
        self.assertEqual((d["ElectricBorders", "BottomRight"], d["ElectricBorders", "TopLeft"]), ("LockScreen", "None"))
        self.assertEqual(d["Windows", "FocusStealingPreventionLevel"], 3)

    def test_accent_env(self):
        self.v.update({"accent.mode": "fixed", "accent.color": "#ff8800", "accent.cursor": False})
        env = accent.render(self.v)
        self.assertIn("MG_MODE=fixed\n", env)
        self.assertIn("MG_COLOR='#ff8800'\n", env)
        self.assertIn("MG_CURSOR=0\n", env)

    def test_palette_defaults_keep_scheme(self):
        with open(palette.SCHEME) as fh:
            text = fh.read()
        self.assertEqual(palette.patch_text(text, self.v), text)
        self.v["palette.base"] = "#000000"
        self.assertIn("BackgroundNormal=0, 0, 0", palette.patch_text(text, self.v))

    def test_palette_apply_uses_shared_accent_helper(self):
        """Dopo aver scritto la palette, lo schema si riapplica con apply-scheme.py
        (accento + cambio di nome senza colori intermedi), non con un accento nudo."""
        import shutil, types
        d = tempfile.mkdtemp()
        src = os.path.join(d, "CatppuccinMochaGlass.colors")
        shutil.copy(palette.SCHEME, src)
        calls = []
        def runner(*cmd, timeout=60):
            calls.append(cmd)
            return types.SimpleNamespace(returncode=0, stdout="")
        orig = palette.SCHEME
        palette.SCHEME = src
        try:
            v = dict(self.v); v["palette.base"] = "#000000"
            self.assertEqual(palette.apply(v, runner=runner), "ok")
        finally:
            palette.SCHEME = orig
        self.assertIn("BackgroundNormal=0, 0, 0", open(src).read())
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][0], "python3")
        self.assertTrue(calls[0][1].endswith("mochaglass-accent/apply-scheme.py"))
        self.assertRegex(calls[0][2], r"^#[0-9a-f]{6}$")
        shutil.rmtree(d)

    def test_wall_file_resolves_kde_packages(self):
        from targets import common
        d = tempfile.mkdtemp()
        img = os.path.join(d, "a.jpg"); open(img, "w").close()
        pkg = os.path.join(d, "Pkg", "contents", "images"); os.makedirs(pkg)
        for n in ("1080x1920.png", "2560x1440.png"):
            open(os.path.join(pkg, n), "w").close()
        self.assertEqual(common.wall_file("file://" + img), img)
        self.assertEqual(common.wall_file("file://" + os.path.join(d, "Pkg") + "/"), os.path.join(pkg, "2560x1440.png"))
        self.assertEqual(common.wall_file(""), "")
        self.assertEqual(common.wall_file("/nope.png"), "")

    def test_kwin_writes(self):
        self.v["kwin.openEffect"] = "glide"
        w = {(f, tuple(g), k): val for f, g, k, val in kwin.writes(self.v)}
        self.assertTrue(w[("kwinrc", ("Plugins",), "glideEnabled")])
        self.assertFalse(w[("kwinrc", ("Plugins",), "scaleEnabled")])
        self.assertEqual(w[("darklyrc", ("Common",), "CornerRadius")], 10)
        got = []
        self.assertEqual(kwin.apply(self.v, writer=lambda *a: got.append(a), reconf=lambda: None), "ok")
        self.assertTrue(got)

    def test_zoom_never_doubles_mochaglass_finestre(self):
        # "Scala" di KDE insieme a mochaglass-finestre: la sfocatura si spegne a fine apertura
        self.v["kwin.openEffect"] = "scale"
        w = {k: val for f, g, k, val in kwin.writes(self.v)}
        self.assertIs(w["scaleEnabled"], False)

    def test_theme_svg_scales_with_radius(self):
        a = theme.frame_svg(4, 0.8, 0.1, 0.3)
        b = theme.frame_svg(30, 0.8, 0.1, 0.3)
        self.assertIn('A4,4', a)
        self.assertIn('A30,30', b)
        with tempfile.TemporaryDirectory() as d:
            for sub in ("dialogs", "widgets"):
                os.makedirs(os.path.join(d, sub))
            open(os.path.join(d, "plasmarc"), "w").write("[ContrastEffect]\nsaturation=1.2\n")
            theme.write_all(self.v, d)
            self.assertTrue(os.path.exists(os.path.join(d, "widgets", "lineedit.svg")))

    def test_theme_corner_gap_carries_the_shadow(self):
        # KWin disegna l'ombra solo fuori dal rettangolo della finestra: l'angolino fra la curva e
        # lo spigolo resterebbe chiaro. Va scurito come l'ombra al bordo, in tutti e 4 gli angoli.
        svg = theme.frame_svg(14, 0.8, 0.1, 0.38)
        gap = '<path d="M0,0 L14,0 A14,14 0 0 0 0,14 Z" fill="#000" fill-opacity="0.38"/>'
        self.assertEqual(svg.count(gap), 4)
        self.assertNotIn('M0,0 L14,0', theme.frame_svg(14, 0.8, 0.1, 0))

    def test_theme_shadow_margins_match_tiles(self):
        import re
        svg = theme.frame_svg(14, 0.8, 0.1, 0.38)
        for side, dim in (("top", "height"), ("bottom", "height"), ("left", "width"), ("right", "width")):
            hint = re.search(r'id="shadow-hint-%s-margin"[^>]* %s="(\d+)"' % (side, dim), svg).group(1)
            tile = re.search(r'id="shadow-%s"[^>]* %s="(\d+)"' % (side, dim), svg).group(1)
            self.assertEqual(hint, tile, side)

    def test_engine_isolates_failures(self):
        old = engine.APPLY["qt"]
        engine.APPLY["qt"] = lambda v: 1 / 0
        try:
            res = engine.apply(self.v, {"qt", "lock"} - {"lock"})
            self.assertTrue(res["qt"].startswith("errore"))
        finally:
            engine.APPLY["qt"] = old


if __name__ == "__main__":
    unittest.main()


class NewEffectsTest(unittest.TestCase):
    def test_kwin_close_and_translucency(self):
        from store import Schema
        from targets import kwin
        v = Schema.load().defaults()
        w = {(f, tuple(g), k): val for f, g, k, val in kwin.writes(v)}
        self.assertFalse(w[("kwinrc", ("Plugins",), "fallapartEnabled")])
        v["kwin.closeFx"] = "fallapart"; v["kwin.moveTranslucency"] = True
        w = {(f, tuple(g), k): val for f, g, k, val in kwin.writes(v)}
        self.assertTrue(w[("kwinrc", ("Plugins",), "fallapartEnabled")])
        self.assertTrue(w[("kwinrc", ("Plugins",), "translucencyEnabled")])

    def test_lock_new_keys(self):
        from store import Schema
        from targets import lockscreen
        js = lockscreen.render(Schema.load().defaults())
        self.assertIn('"aurora_style"', js)
        self.assertIn('"clock_enterFx"', js)
