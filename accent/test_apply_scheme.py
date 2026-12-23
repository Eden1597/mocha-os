import importlib.util, os, tempfile, unittest
_PROVE = tempfile.TemporaryDirectory(prefix="mocha-prove-"); tempfile.tempdir = _PROVE.name      # si svuota da sola alla fine
HERE = os.path.dirname(os.path.abspath(__file__))
s = importlib.util.spec_from_file_location("aps", os.path.join(HERE, "apply-scheme.py"))
m = importlib.util.module_from_spec(s); s.loader.exec_module(m)

BASE = """[ColorEffects:Disabled]
Color=56,56,56

[Colors:Selection]
BackgroundNormal=180, 190, 254
DecorationFocus=180, 190, 254

[Colors:View]
BackgroundNormal=30, 30, 46
DecorationFocus=180, 190, 254

[General]
ColorScheme=CatppuccinMochaGlass
Name=Catppuccin Mocha OS
"""

class T(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.cs = os.path.join(self.d, "schemes"); os.makedirs(self.cs)
        open(os.path.join(self.cs, "CatppuccinMochaGlass.colors"), "w").write(BASE)
        self.kg = os.path.join(self.d, "kdeglobals")
        self.cur = "CatppuccinMochaGlass"
        self.calls = []
        open(self.kg, "w").write("[General]\nColorScheme=%s\n" % self.cur)

    def runner(self, *cmd):
        self.calls.append(cmd)
        if cmd[0] == "kreadconfig6":
            return self.cur
        if cmd[:2] == ("plasma-apply-colorscheme", "--accent-color"):
            # simula Plasma: colori dello schema attivo (letti dal suo file) + accento
            p = os.path.join(self.cs, self.cur + ".colors")
            src = open(p).read() if os.path.exists(p) else ""
            self.seen_src = src
            acc = cmd[2]
            open(self.kg, "w").write("[Colors:Selection]\nBackgroundNormal=1,2,3\nDecorationFocus=%s\n\n"
                                     "[Colors:View]\nBackgroundNormal=30,30,46\nDecorationFocus=%s\n\n"
                                     "[General]\nColorScheme=%s\n" % (acc, acc, self.cur))
        elif cmd[0] == "plasma-apply-colorscheme":
            self.cur = cmd[1]
        return ""

    def apply(self, acc="9,9,9"):
        m.apply(acc, scheme_dir=self.cs, kdeglobals=self.kg, runner=self.runner)

    def text(self, name):
        return open(os.path.join(self.cs, name + ".colors")).read()

    def test_switches_to_copy_with_accent_already_in(self):
        self.apply()
        self.assertEqual(self.cur, "CatppuccinMochaGlassAlt")
        alt = self.text("CatppuccinMochaGlassAlt")
        self.assertIn("DecorationFocus=9,9,9", alt)
        self.assertIn("BackgroundNormal=1,2,3", alt)
        self.assertNotIn("180, 190, 254", alt)          # nessun lavanda intermedio
        self.assertIn("[ColorEffects:Disabled]", alt)   # il resto dello schema resta
        self.assertIn("Name=Catppuccin Mocha OS (accento)", alt)
        self.assertEqual(self.text("CatppuccinMochaGlass"), BASE)   # originale intatto
        # l'accento va applicato prima del cambio di nome
        names = [c[1] for c in self.calls if c[0] == "plasma-apply-colorscheme"]
        self.assertEqual(names, ["--accent-color", "CatppuccinMochaGlassAlt"])

    def test_alternates_between_two_copies_never_base(self):
        self.apply(); self.apply(); self.assertEqual(self.cur, "CatppuccinMochaGlassAlt2")
        self.apply(); self.assertEqual(self.cur, "CatppuccinMochaGlassAlt")

    def test_accent_applied_on_fresh_base_colors(self):
        self.apply()
        # Studio cambia la palette di base mentre e' attiva una copia
        open(os.path.join(self.cs, "CatppuccinMochaGlass.colors"), "w").write(BASE.replace("30, 30, 46", "0, 0, 0"))
        self.apply()
        self.assertIn("0, 0, 0", self.seen_src)

    def test_other_scheme_only_accent(self):
        self.cur = "BreezeDark"
        self.apply()
        self.assertEqual(self.cur, "BreezeDark")
        self.assertEqual([c[1] for c in self.calls if c[0] == "plasma-apply-colorscheme"], ["--accent-color"])

unittest.main()
