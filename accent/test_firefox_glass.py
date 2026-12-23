import importlib.util, os, shutil, tempfile, unittest
_PROVE = tempfile.TemporaryDirectory(prefix="mocha-prove-"); tempfile.tempdir = _PROVE.name      # si svuota da sola alla fine

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("apps", os.path.join(HERE, "apps-accent.py"))
apps = importlib.util.module_from_spec(spec); spec.loader.exec_module(apps)


class FirefoxGlassTest(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()
        root = os.path.join(self.home, ".config/mozilla/firefox")
        os.makedirs(os.path.join(root, "abc.default"))
        with open(os.path.join(root, "profiles.ini"), "w") as fh:
            fh.write("[Profile0]\nName=x\nIsRelative=1\nPath=abc.default\n")
        self.chrome = os.path.join(root, "abc.default", "chrome")
        self.back = os.path.join(self.home, "backdrop.jpg")
        with open(self.back, "wb") as fh:
            fh.write(b"\xff\xd8\xff fake jpeg")

    def tearDown(self):
        shutil.rmtree(self.home)

    def run_ff(self, backdrop):
        old = apps.HOME
        apps.HOME = self.home
        try:
            apps.firefox("#89b4fa", backdrop=backdrop)
        finally:
            apps.HOME = old

    def test_glass_uses_blurred_wallpaper(self):
        self.run_ff(self.back)
        self.assertTrue(os.path.exists(os.path.join(self.chrome, "mg-backdrop.jpg")))
        chrome = open(os.path.join(self.chrome, "userChrome.css")).read()
        content = open(os.path.join(self.chrome, "userContent.css")).read()
        self.assertIn('url("mg-backdrop.jpg")', chrome)
        self.assertIn('url("mg-backdrop.jpg")', content)
        self.assertIn("#89b4fa", chrome)
        self.assertNotIn("%(", chrome + content)

    def test_without_backdrop_stays_solid(self):
        self.run_ff(os.path.join(self.home, "nope.jpg"))
        chrome = open(os.path.join(self.chrome, "userChrome.css")).read()
        self.assertNotIn("mg-backdrop.jpg", chrome)
        self.assertIn("#89b4fa", chrome)


if __name__ == "__main__":
    unittest.main()
