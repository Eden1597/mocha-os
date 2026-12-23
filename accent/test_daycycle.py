import datetime as dt, importlib.util, json, os, tempfile, unittest
_PROVE = tempfile.TemporaryDirectory(prefix="mocha-prove-"); tempfile.tempdir = _PROVE.name      # si svuota da sola alla fine
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("daycycle", os.path.join(HERE, "daycycle.py"))
D = importlib.util.module_from_spec(spec); spec.loader.exec_module(D)
ROME = ZoneInfo("Europe/Rome")


class SunTest(unittest.TestCase):
    def test_rome_december(self):
        rise, sset = D.sun_times(dt.date(2026, 12, 12), 41.9, 12.5, ROME)
        self.assertLess(abs((rise - dt.datetime(2026, 12, 12, 7, 29, tzinfo=ROME)).total_seconds()), 300)
        self.assertLess(abs((sset - dt.datetime(2026, 12, 12, 16, 39, tzinfo=ROME)).total_seconds()), 300)

    def test_rome_june(self):
        rise, sset = D.sun_times(dt.date(2026, 6, 21), 41.9, 12.5, ROME)
        self.assertLess(abs((rise - dt.datetime(2026, 6, 21, 5, 36, tzinfo=ROME)).total_seconds()), 300)
        self.assertLess(abs((sset - dt.datetime(2026, 6, 21, 20, 48, tzinfo=ROME)).total_seconds()), 300)

    def test_coords_from_timezone(self):
        lat, lon = D.tz_coords("Europe/Rome")
        self.assertAlmostEqual(lat, 41.9, delta=0.2); self.assertAlmostEqual(lon, 12.5, delta=0.2)
        self.assertIsNone(D.tz_coords("Nowhere/Nope"))


class PhaseTest(unittest.TestCase):
    rise = dt.datetime(2026, 12, 12, 7, 30, tzinfo=ROME)
    sset = dt.datetime(2026, 12, 12, 16, 40, tzinfo=ROME)

    def at(self, h, m):
        return D.phase(dt.datetime(2026, 12, 12, h, m, tzinfo=ROME), self.rise, self.sset)

    def test_phases(self):
        self.assertEqual(self.at(3, 0), "notte")
        self.assertEqual(self.at(7, 0), "alba")
        self.assertEqual(self.at(8, 30), "alba")
        self.assertEqual(self.at(9, 0), "giorno")
        self.assertEqual(self.at(15, 30), "tramonto")
        self.assertEqual(self.at(17, 20), "tramonto")
        self.assertEqual(self.at(17, 30), "notte")
        self.assertEqual(self.at(23, 59), "notte")


class ClassifyTest(unittest.TestCase):
    def test_classes(self):
        self.assertEqual(D.classify(0.70, 0.62, 0.55), "giorno")        # chiaro e neutro
        self.assertEqual(D.classify(0.55, 0.42, 0.25), "dorato")        # caldo (rosso >> blu)
        self.assertEqual(D.classify(0.12, 0.12, 0.16), "notte")         # scuro
        self.assertEqual(D.classify(0.25, 0.25, 0.35), "notte")         # penombra fredda
        self.assertEqual(D.classify(0.30, 0.18, 0.10), "dorato")        # scuro ma molto caldo: tramonto
        self.assertEqual(D.classify(0.62, 0.38, 0.45), "dorato")        # tramonto rosa/viola
        self.assertEqual(D.classify(0.45, 0.62, 0.80), "giorno")        # cielo azzurro
        self.assertEqual(D.classify(0.49, 0.34, 0.40), "dorato")        # tramonto rosa spento
        self.assertEqual(D.classify(0.38, 0.37, 0.35), "giorno")        # grigio neutro

    def test_pool_by_phase_with_overrides_and_fallback(self):
        groups = {"/a.jpg": "giorno", "/b.jpg": "dorato", "/c.jpg": "notte", "/d.jpg": "giorno"}
        self.assertEqual(D.pool_for("giorno", groups, {}), ["/a.jpg", "/d.jpg"])
        self.assertEqual(D.pool_for("tramonto", groups, {}), ["/b.jpg"])
        self.assertEqual(D.pool_for("alba", groups, {}), ["/b.jpg"])
        self.assertEqual(D.pool_for("notte", groups, {"/a.jpg": "notte"}), ["/a.jpg", "/c.jpg"])
        self.assertEqual(D.pool_for("notte", {"/a.jpg": "giorno"}, {}), ["/a.jpg"])   # gruppo vuoto: tutte


class StateTest(unittest.TestCase):
    def test_tick_changes_wallpaper_only_on_new_phase(self):
        d = tempfile.mkdtemp()
        calls = []
        cfg = dict(D.DEFAULT, enabled=True)
        st = os.path.join(d, "state.json")
        self.assertTrue(D.tick(cfg, "giorno", state=st, advance=lambda: calls.append(1), rotating=True, look=lambda ph: None))
        self.assertFalse(D.tick(cfg, "giorno", state=st, advance=lambda: calls.append(1), rotating=True, look=lambda ph: None))
        self.assertTrue(D.tick(cfg, "tramonto", state=st, advance=lambda: calls.append(1), rotating=True, look=lambda ph: None))
        self.assertEqual(len(calls), 2)
        self.assertFalse(D.tick(dict(cfg, enabled=False), "notte", state=st, advance=lambda: calls.append(1), look=lambda ph: None))

    def test_no_change_when_rotation_is_off(self):
        st = os.path.join(tempfile.mkdtemp(), "state.json")
        calls = []
        cfg = dict(D.DEFAULT, enabled=True)
        D.tick(cfg, "giorno", state=st, advance=lambda: calls.append(1), rotating=False, look=lambda ph: None)
        self.assertEqual(calls, [])

    def test_lock_overrides_phase(self):
        self.assertEqual(D.effective_phase(dict(D.DEFAULT, lock="notte"), "giorno"), "notte")
        self.assertEqual(D.effective_phase(D.DEFAULT, "giorno"), "giorno")


class LookTest(unittest.TestCase):
    def test_glass_follows_day_only_when_on(self):
        on = dict(D.DEFAULT, enabled=True)
        self.assertEqual(D.glass_for(on, "giorno"), "chiaro")
        self.assertEqual(D.glass_for(on, "alba"), "medio")
        self.assertEqual(D.glass_for(on, "tramonto"), "medio")
        self.assertEqual(D.glass_for(on, "notte"), "scuro")
        self.assertEqual(D.glass_for(dict(D.DEFAULT, glass="chiaro"), "notte"), "chiaro")
        self.assertEqual(D.glass_for(D.DEFAULT, "giorno"), "scuro")

    def test_glass_values_are_studio_params(self):
        for level in ("chiaro", "medio", "scuro"):
            v = D.GLASS[level]
            self.assertEqual(set(v), {"top.bgAlpha", "dock.bgAlpha", "theme.dialogOpacity",
                                      "theme.widgetOpacity", "theme.tooltipOpacity"})
        self.assertLess(D.GLASS["chiaro"]["top.bgAlpha"], D.GLASS["scuro"]["top.bgAlpha"])
        self.assertEqual(D.GLASS["scuro"]["theme.dialogOpacity"], 0.8)      # = Mocha OS di oggi

    def test_brightness_only_when_following(self):
        on = dict(D.DEFAULT, enabled=True)
        self.assertGreater(D.bright_for(on, "giorno"), D.bright_for(on, "notte"))
        self.assertIsNone(D.bright_for(D.DEFAULT, "giorno"))
        self.assertIsNone(D.bright_for(dict(on, followBright=False), "giorno"))
        self.assertEqual(D.bright_for(dict(on, bright={"notte": 25}), "notte"), 25)

    def test_brightness_steps(self):
        self.assertEqual(D.bright_steps(7300, 4000, 10000, n=3), [6200, 5100, 4000])
        self.assertEqual(D.bright_steps(4000, 4000, 10000), [])

    def test_tick_applies_look_on_phase_change(self):
        st = os.path.join(tempfile.mkdtemp(), "state.json")
        seen = []
        cfg = dict(D.DEFAULT, enabled=True)
        D.tick(cfg, "giorno", state=st, advance=lambda: None, rotating=True, look=lambda ph: seen.append(ph))
        D.tick(cfg, "giorno", state=st, advance=lambda: None, rotating=True, look=lambda ph: seen.append(ph))
        self.assertEqual(seen, ["giorno"])
        # rotazione spenta (sfondo scelto a mano): lo sfondo resta, ma vetro e luminosita' seguono
        D.tick(cfg, "notte", state=st, advance=lambda: seen.append("sfondo"), rotating=False, look=lambda ph: seen.append(ph))
        self.assertEqual(seen, ["giorno", "notte"])


class ModeTest(unittest.TestCase):
    def test_mode_with_brightness_wins(self):
        d = tempfile.mkdtemp(); p = os.path.join(d, "mode.json")
        self.assertFalse(D.mode_owns_brightness(p))
        with open(p, "w") as fh: json.dump({"mode": "presentazione"}, fh)
        self.assertTrue(D.mode_owns_brightness(p))
        with open(p, "w") as fh: json.dump({"mode": "gioco"}, fh)
        self.assertFalse(D.mode_owns_brightness(p))


if __name__ == "__main__":
    unittest.main()
