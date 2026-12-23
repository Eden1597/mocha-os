import os, subprocess, sys, tempfile, unittest
_PROVE = tempfile.TemporaryDirectory(prefix="mocha-prove-"); tempfile.tempdir = _PROVE.name      # si svuota da sola alla fine
SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resolve-wallpaper.py")
def run(*a):
    return subprocess.run([sys.executable, SCRIPT, *a], capture_output=True, text=True).stdout.split("\n")[:-1]
def touch(p):
    os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").close()

class T(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
    def test_plain_file_kept(self):
        f = os.path.join(self.d, "a.jpg"); touch(f)
        self.assertEqual(run(f), [f])
    def test_package_picks_largest_landscape(self):
        p = os.path.join(self.d, "Milky")
        for n in ("1080x1920.png", "5120x2880.png", "1920x1080.png"):
            touch(os.path.join(p, "contents/images", n))
        self.assertEqual(run(p + "/"), [os.path.join(p, "contents/images/5120x2880.png")])
    def test_package_prefers_dark(self):
        p = os.path.join(self.d, "F45")
        touch(os.path.join(p, "contents/images/3840x2160.png"))
        touch(os.path.join(p, "contents/images_dark/3840x2160.png"))
        self.assertEqual(run(p), [os.path.join(p, "contents/images_dark/3840x2160.png")])
    def test_only_portrait_still_used(self):
        p = os.path.join(self.d, "Tall")
        touch(os.path.join(p, "contents/images/1080x1920.jpg"))
        self.assertEqual(run(p), [os.path.join(p, "contents/images/1080x1920.jpg")])
    def test_missing_and_multiple(self):
        f = os.path.join(self.d, "b.png"); touch(f)
        self.assertEqual(run("/nope/x.jpg", f, os.path.join(self.d, "empty")), [f])
unittest.main()
