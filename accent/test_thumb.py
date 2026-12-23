import os, subprocess, sys, tempfile, time, unittest
_PROVE = tempfile.TemporaryDirectory(prefix="mocha-prove-"); tempfile.tempdir = _PROVE.name      # si svuota da sola alla fine
HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "thumb.py")

def run(*a, cache):
    env = dict(os.environ, MOCHAGLASS_THUMB_CACHE=cache)
    return subprocess.run([sys.executable, SCRIPT, *a], capture_output=True, text=True, env=env).stdout.split("\n")[:-1]

def size(p):
    return subprocess.run(["magick", "identify", "-format", "%wx%h", p], capture_output=True, text=True).stdout

class T(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(); self.cache = os.path.join(self.d, "cache")
        self.img = os.path.join(self.d, "w.png")
        subprocess.run(["magick", "-size", "800x450", "gradient:red-blue", self.img], check=True)
    def test_thumb_created_220_and_reused(self):
        out = run(self.img, cache=self.cache)
        self.assertEqual(len(out), 1)
        self.assertTrue(os.path.exists(out[0]))
        self.assertEqual(size(out[0]), "220x220")
        mt = os.path.getmtime(out[0])
        time.sleep(0.05)
        self.assertEqual(run(self.img, cache=self.cache), out)
        self.assertEqual(os.path.getmtime(out[0]), mt)      # non rigenerata
    def test_changed_image_new_thumb(self):
        a = run(self.img, cache=self.cache)[0]
        time.sleep(0.02)
        subprocess.run(["magick", "-size", "800x450", "xc:green", self.img], check=True)
        b = run(self.img, cache=self.cache)[0]
        self.assertNotEqual(a, b)
    def test_package_and_missing(self):
        pkg = os.path.join(self.d, "Pkg/contents/images"); os.makedirs(pkg)
        subprocess.run(["magick", "-size", "640x360", "xc:orange", os.path.join(pkg, "640x360.jpg")], check=True)
        out = run(os.path.join(self.d, "Pkg") + "/", "/nope.png", cache=self.cache)
        self.assertEqual(len(out), 1)
        self.assertEqual(size(out[0]), "220x220")
    def test_warm_folder(self):
        out = run("--warm", self.d, cache=self.cache)
        self.assertEqual(out, [])
        self.assertEqual(len(os.listdir(self.cache)), 1)

unittest.main()
