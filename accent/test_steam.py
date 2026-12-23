import importlib.util, json, os, tempfile, unittest
_PROVE = tempfile.TemporaryDirectory(prefix="mocha-prove-"); tempfile.tempdir = _PROVE.name      # si svuota da sola alla fine

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("apps", os.path.join(HERE, "apps-accent.py"))
A = importlib.util.module_from_spec(spec); spec.loader.exec_module(A)


class T(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.d, ".steam/steam"))
        self.th = os.path.join(self.d, ".steam/steam/millennium/themes/MochaGlass")
        self.conf = os.path.join(self.d, "config.json")
        json.dump({"themes": {"activeTheme": "MochaGlass", "themeColors": {"MochaGlass": {"--mg-accent": "#000000"}}},
                   "general": {"x": 1}}, open(self.conf, "w"))

    def run_steam(self, acc):
        return A.steam(acc, self.th, A.STEAM_SRC, self.conf)

    def test_theme_files_and_accent(self):
        self.assertTrue(self.run_steam("#f4ad7b"))
        skin = json.load(open(os.path.join(self.th, "skin.json")))
        self.assertEqual(skin["Patches"][0]["TargetJs"], "recolor.js")
        self.assertEqual(skin["Steam-WebKit"], "mocha-web.css")
        self.assertNotIn("UseDefaultPatches", skin)
        js = open(os.path.join(self.th, "recolor.js")).read()
        self.assertIn('hex("#f4ad7b"', js)
        self.assertNotIn("__MG_ACCENT__", js)
        web = open(os.path.join(self.th, "mocha-web.css")).read()
        self.assertIn("--mg-accent: #f4ad7b;", web)

    def test_accent_change_updates_millennium_config_only_colors(self):
        self.run_steam("#90a6df")
        c = json.load(open(self.conf))
        self.assertEqual(c["themes"]["themeColors"]["MochaGlass"]["--mg-accent"], "#90a6df")
        self.assertEqual(c["themes"]["themeColors"]["MochaGlass"]["--mg-accent-rgb"], "144, 166, 223")
        self.assertEqual(c["general"], {"x": 1})
        self.assertEqual(c["themes"]["activeTheme"], "MochaGlass")

    def test_removes_v1_files(self):
        os.makedirs(self.th)
        open(os.path.join(self.th, "libraryroot.custom.css"), "w").write("x")
        self.run_steam("#90a6df")
        self.assertFalse(os.path.exists(os.path.join(self.th, "libraryroot.custom.css")))

    def test_colors_file_is_single_root_block(self):
        css = A.steam_colors("#90a6df")
        self.assertEqual(css.count("{"), 1)

    def test_recolor_engine_keeps_mocha_layer_in_charge(self):
        self.run_steam("#90a6df")
        js = open(os.path.join(self.th, "recolor.js")).read()
        self.assertIn(":where(", js)               # regole ricolorate a specificita' zero
        self.assertIn("data-mg", js)               # passaggio dal vivo senza stili sull'elemento
        self.assertNotIn('setProperty(p, nv, "important")', js)

    def test_layers_have_no_generic_menu_selectors(self):
        self.run_steam("#90a6df")
        css = open(os.path.join(self.th, "mocha-os.css")).read()
        # erano la causa delle cornici sovrapposte nella barra in alto
        self.assertNotIn('[class*="MenuItem"]', css)
        self.assertNotIn('[class*="contextMenu"]', css)
        self.assertNotIn(".MenuWrapper, ", css)

    def test_big_picture_fixes_present(self):
        self.run_steam("#90a6df")
        css = open(os.path.join(self.th, "mocha-os.css")).read()
        js = open(os.path.join(self.th, "recolor.js")).read()
        self.assertIn(".PlayButton::after", css)          # riflesso del pulsante Gioca arrotondato
        self.assertIn(":is(.GamepadUIPopupWindowBody, .BasicUI)", css)
        self.assertIn("popupBridge", js)                  # tema anche nei menu di Big Picture
        self.assertIn('img[src^="data:image/svg+xml"]', css)

    def test_skips_without_steam(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertFalse(A.steam("#90a6df", os.path.join(d, ".steam/steam/millennium/themes/MochaGlass")))


if __name__ == "__main__":
    unittest.main()
