import json, os, subprocess, sys, tempfile, unittest
_PROVE = tempfile.TemporaryDirectory(prefix="mocha-prove-"); tempfile.tempdir = _PROVE.name      # si svuota da sola alla fine

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import walls  # noqa: E402

SCREENS = [{"id": 0, "x": 0, "y": 0, "w": 2560, "h": 1440, "image": "file:///a.png"},
           {"id": 1, "x": 2560, "y": 0, "w": 2560, "h": 1440, "image": "file:///usr/share/wallpapers/X/"}]


class WallsTest(unittest.TestCase):
    def test_parse_screens_sorted_left_to_right(self):
        text = json.dumps([SCREENS[1], SCREENS[0]])
        out = walls.parse_screens(text)
        self.assertEqual([s["id"] for s in out], [0, 1])
        self.assertEqual(out[1]["image"], "/usr/share/wallpapers/X/")
        self.assertEqual(walls.parse_screens("non json"), [])

    def test_span_crops_cover_wide_image(self):
        # immagine 10240x1440 (piu' larga dell'area 5120x1440): si taglia ai lati
        c = walls.span_crops(SCREENS, 10240, 1440)
        self.assertEqual(c[0], (2560, 0, 2560, 1440))
        self.assertEqual(c[1], (5120, 0, 2560, 1440))

    def test_span_crops_cover_16_9_image(self):
        # 3840x2160 su 5120x1440: scala 4/3, si taglia sopra e sotto
        c = walls.span_crops(SCREENS, 3840, 2160)
        x0, y0, w0, h0 = c[0]
        x1, y1, w1, h1 = c[1]
        self.assertEqual((x0, w0), (0, 1920))
        self.assertEqual((x1, w1), (1920, 1920))
        self.assertEqual(h0, 1080)
        self.assertEqual(y0, 540)            # centrato in verticale
        self.assertEqual((y1, h1), (y0, h0))

    def test_span_crops_uneven_layout(self):
        scr = [{"id": 0, "x": 0, "y": 0, "w": 1920, "h": 1080}, {"id": 1, "x": 1920, "y": 0, "w": 2560, "h": 1440}]
        c = walls.span_crops(scr, 4480, 1440)
        self.assertEqual(c[0], (0, 0, 1920, 1080))
        self.assertEqual(c[1], (1920, 0, 2560, 1440))

    def test_assign_js_sets_image_per_screen(self):
        js = walls.assign_js({0: "/a b.png", 1: "/usr/share/wallpapers/X/"})
        self.assertIn('"file:///a b.png"', js)
        self.assertIn('"file:///usr/share/wallpapers/X/"', js)
        self.assertIn("d.screen", js)
        self.assertIn('wallpaperPlugin="org.kde.image"', js)

    def test_gallery_lists_files_and_packages(self):
        d = tempfile.mkdtemp()
        open(os.path.join(d, "mare-blu.jpg"), "w").close()
        open(os.path.join(d, "note.txt"), "w").close()
        pkg = os.path.join(d, "Pkg")
        os.makedirs(os.path.join(pkg, "contents", "images"))
        open(os.path.join(pkg, "contents", "images", "1920x1080.jpg"), "w").close()
        with open(os.path.join(pkg, "metadata.json"), "w") as fh:
            json.dump({"KPlugin": {"Name": "Il Pacchetto"}}, fh)
        items = walls.gallery([("Prova", d)])
        names = sorted(i["name"] for i in items)
        self.assertEqual(names, ["Il Pacchetto", "Mare blu"])
        p = [i for i in items if i["name"] == "Il Pacchetto"][0]
        self.assertEqual(p["path"], pkg + "/")
        self.assertTrue(p["file"].endswith("1920x1080.jpg"))
        self.assertEqual(p["group"], "Prova")

    def test_make_span_slices(self):
        d = tempfile.mkdtemp()
        img = os.path.join(d, "w.png")
        subprocess.run(["magick", "-size", "512x144", "gradient:red-blue", "-rotate", "90", "-rotate", "-90", img], check=True)
        scr = [{"id": 0, "x": 0, "y": 0, "w": 256, "h": 144}, {"id": 1, "x": 256, "y": 0, "w": 256, "h": 144}]
        out = walls.make_span(img, scr, out_dir=d)
        self.assertEqual(sorted(out), [0, 1])
        for sid, p in out.items():
            size = subprocess.run(["magick", "identify", "-format", "%wx%h", p], capture_output=True, text=True).stdout
            self.assertEqual(size, "256x144")
        self.assertNotEqual(out[0], out[1])

    def test_gallery_thumb_16_9_cached(self):
        d = tempfile.mkdtemp()
        img = os.path.join(d, "tall.png")
        subprocess.run(["magick", "-size", "300x900", "xc:teal", img], check=True)
        a = walls.gallery_thumb(img, out_dir=os.path.join(d, "c"))
        size = subprocess.run(["magick", "identify", "-format", "%wx%h", a], capture_output=True, text=True).stdout
        self.assertEqual(size, "400x225")
        self.assertEqual(walls.gallery_thumb(img, out_dir=os.path.join(d, "c")), a)
        self.assertEqual(walls.gallery_thumb("/nope.png", out_dir=os.path.join(d, "c")), "")

    def test_small_warning(self):
        d = tempfile.mkdtemp()
        img = os.path.join(d, "piccola.png")
        subprocess.run(["magick", "-size", "876x400", "xc:navy", img], check=True)
        self.assertIn("876×400", walls.small_warning(img, "per", SCREENS))
        big = os.path.join(d, "grande.png")
        subprocess.run(["magick", "-size", "2560x1440", "xc:navy", big], check=True)
        self.assertEqual(walls.small_warning(big, "same", SCREENS), "")
        self.assertIn("5120×1440", walls.small_warning(big, "span", SCREENS))

    def test_plan_modes(self):
        self.assertEqual(walls.plan("same", {"all": "/x.jpg"}, SCREENS), {0: "/x.jpg", 1: "/x.jpg"})
        self.assertEqual(walls.plan("per", {"0": "/a.jpg", "1": "/b.jpg"}, SCREENS), {0: "/a.jpg", 1: "/b.jpg"})
        # schermo senza scelta: resta com'e'
        self.assertEqual(walls.plan("per", {"0": "/a.jpg"}, SCREENS), {0: "/a.jpg"})




class DayCycleTest(unittest.TestCase):
    def test_parse_day_brief(self):
        out = "day=on\ndayphase=tramonto\ndaylock=\ndayrise=07:29\ndayset=16:40\ndayglass=chiaro\ndaybright=off\n"
        d = walls.parse_day(out)
        self.assertEqual(d, {"enabled": True, "phase": "tramonto", "lock": "", "sunrise": "07:29", "sunset": "16:40",
                             "glass": "chiaro", "bright": False})

    def test_parse_day_garbage(self):
        self.assertEqual(walls.parse_day("")["enabled"], False)
        self.assertEqual(walls.parse_day("")["phase"], "")
        self.assertEqual(walls.parse_day("")["glass"], "scuro")
        self.assertTrue(walls.parse_day("")["bright"])

    def test_day_commands(self):
        self.assertEqual(walls.day_cmd("on")[-1], "on")
        self.assertEqual(walls.day_cmd("lock", "notte")[-2:], ["lock", "notte"])
        self.assertEqual(walls.day_cmd("lock", "")[-2:], ["lock", "none"])

if __name__ == "__main__":
    unittest.main()
