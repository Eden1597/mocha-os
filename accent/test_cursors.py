import importlib.util, json, os, shutil, tempfile, unittest
_PROVE = tempfile.TemporaryDirectory(prefix="mocha-prove-"); tempfile.tempdir = _PROVE.name      # si svuota da sola alla fine
HERE = os.path.dirname(os.path.abspath(__file__))
SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24"><rect width="24" height="24" fill="#b4befe"/></svg>'

def load():
    s = importlib.util.spec_from_file_location("cur", os.path.join(HERE, "cursors.py"))
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m

class T(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.m = load()
        src = os.path.join(self.d, "src"); sc = os.path.join(src, "cursors_scalable", "default")
        os.makedirs(sc); os.makedirs(os.path.join(src, "cursors"))
        open(os.path.join(sc, "default.svg"), "w").write(SVG)
        json.dump([{"filename": "default.svg", "hotspot_x": 1, "hotspot_y": 1, "nominal_size": 24}],
                  open(os.path.join(sc, "metadata.json"), "w"))
        os.symlink("default", os.path.join(src, "cursors", "left_ptr"))
        self.m.SRC = src; self.m.DST = os.path.join(self.d, "dst"); self.m.SIZES = [24]
    def tearDown(self): shutil.rmtree(self.d)
    def svg(self): return open(os.path.join(self.m.DST, "cursors_scalable/default/default.svg")).read()
    def test_scalable_only_is_fast_part(self):
        self.m.main("#ff0000", part="scalable")
        self.assertIn("#ff0000", self.svg())
        self.assertFalse(os.path.exists(os.path.join(self.m.DST, "cursors", "default")))
    def test_scalable_keeps_previous_xcursors(self):
        self.m.main("#ff0000")                              # tutto
        self.assertTrue(os.path.exists(os.path.join(self.m.DST, "cursors", "default")))
        self.m.main("#00ff00", part="scalable")
        self.assertIn("#00ff00", self.svg())
        self.assertTrue(os.path.exists(os.path.join(self.m.DST, "cursors", "default")))
    def test_xcursor_part_uses_recolored_svgs(self):
        self.m.main("#00ff00", part="scalable")
        self.m.main("#00ff00", part="xcursor")
        data = open(os.path.join(self.m.DST, "cursors", "default"), "rb").read()
        self.assertTrue(data.startswith(b"Xcur"))
        self.assertIn(bytes([0, 255, 0, 255]), data)       # BGRA verde
        self.assertTrue(os.path.islink(os.path.join(self.m.DST, "cursors", "left_ptr")))

unittest.main()
