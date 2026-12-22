import json, os, sys, tempfile, unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from store import Schema, Store, Debouncer  # noqa: E402
import backup  # noqa: E402


class SchemaTest(unittest.TestCase):
    def setUp(self):
        self.s = Schema.load()

    def test_every_param_has_valid_default(self):
        for pid, p in self.s.params.items():
            self.assertEqual(self.s.coerce(pid, p["default"]), p["default"], pid)

    def test_number_clamped(self):
        self.assertEqual(self.s.coerce("lock.clock.size", 9999), 360)
        self.assertEqual(self.s.coerce("lock.clock.size", -5), 60)
        self.assertEqual(self.s.coerce("lock.clock.size", "200"), 200)

    def test_bad_values_fall_back_to_default(self):
        self.assertEqual(self.s.coerce("lock.clock.hoursColor", "rosso"), "#cdd6f4")
        self.assertEqual(self.s.coerce("lock.sep.style", "spirale"), "dots")
        self.assertEqual(self.s.coerce("lock.clock.size", "tanto"), 196)
        self.assertEqual(self.s.coerce("lock.clock.weight", "800"), 800)

    def test_colors_normalised(self):
        self.assertEqual(self.s.coerce("lock.clock.hoursColor", "#ABCDEF"), "#abcdef")
        self.assertEqual(self.s.coerce("lock.date.pillColor", "#80112233"), "#80112233")

    def test_bool(self):
        self.assertIs(self.s.coerce("lock.clock.visible", "false"), False)
        self.assertIs(self.s.coerce("lock.clock.visible", 1), True)


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.st = Store(Schema.load(), self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_set_get_persist(self):
        self.st.set("lock.clock.size", 150)
        self.assertEqual(Store(Schema.load(), self.tmp.name).get("lock.clock.size"), 150)

    def test_unknown_key_ignored(self):
        self.assertIsNone(self.st.set("nessuno.esiste", 3))

    def test_profile_saves_only_differences(self):
        self.st.set("lock.clock.size", 150)
        self.st.profile_save("Prova")
        data = json.load(open(os.path.join(self.tmp.name, "profiles", "Prova.json")))
        self.assertEqual(data["values"], {"lock.clock.size": 150})

    def test_profile_load_tolerates_junk(self):
        os.makedirs(os.path.join(self.tmp.name, "profiles"), exist_ok=True)
        with open(os.path.join(self.tmp.name, "profiles", "Vecchio.json"), "w") as fh:
            json.dump({"values": {"lock.clock.size": 99999, "chiave.vecchia": 1, "lock.sep.style": 7}}, fh)
        changed = self.st.profile_load("Vecchio")
        self.assertEqual(self.st.get("lock.clock.size"), 360)
        self.assertEqual(self.st.get("lock.sep.style"), "dots")
        self.assertIn("lock.clock.size", changed)
        self.assertEqual(self.st.active_profile, "Vecchio")

    def test_profile_load_resets_others_to_default(self):
        self.st.set("lock.date.size", 30)
        self.st.profile_save("A")
        self.st.set("lock.clock.size", 100)
        self.st.profile_load("A")
        self.assertEqual(self.st.get("lock.clock.size"), 196)
        self.assertEqual(self.st.get("lock.date.size"), 30)

    def test_corrupt_profile_file(self):
        os.makedirs(os.path.join(self.tmp.name, "profiles"), exist_ok=True)
        open(os.path.join(self.tmp.name, "profiles", "Rotto.json"), "w").write("{non json")
        with self.assertRaises(ValueError):
            self.st.profile_load("Rotto")
        self.assertEqual(self.st.get("lock.clock.size"), 196)

    def test_profile_name_is_sanitised(self):
        name = self.st.profile_save("../../evil/x")
        self.assertNotIn("/", name)
        self.assertTrue(os.path.exists(os.path.join(self.tmp.name, "profiles", name + ".json")))

    def test_list_rename_duplicate_delete(self):
        self.st.profile_save("A")
        self.st.profile_duplicate("A", "B")
        self.st.profile_rename("B", "C")
        self.assertEqual(sorted(self.st.profile_list()), ["A", "C"])
        self.st.profile_delete("C")
        self.assertEqual(self.st.profile_list(), ["A"])

    def test_export_import(self):
        self.st.set("lock.clock.size", 123)
        self.st.profile_save("Exp")
        out = os.path.join(self.tmp.name, "exp.json")
        self.st.export("Exp", out)
        self.st.profile_delete("Exp")
        name = self.st.import_(out)
        self.assertEqual(name, "Exp")
        self.st.set("lock.clock.size", 200)
        self.st.profile_load("Exp")
        self.assertEqual(self.st.get("lock.clock.size"), 123)

    def test_undo_redo_merges_drag(self):
        for v in (150, 140, 130):
            self.st.set("lock.clock.size", v)
        self.st.set("lock.date.size", 20)
        self.assertEqual(self.st.undo(), ["lock.date.size"])
        self.assertEqual(self.st.undo(), ["lock.clock.size"])
        self.assertEqual(self.st.get("lock.clock.size"), 196)
        self.st.redo()
        self.assertEqual(self.st.get("lock.clock.size"), 130)

    def test_reset(self):
        self.st.set("lock.clock.size", 150)
        self.st.set("lock.date.size", 20)
        self.assertEqual(self.st.reset(["lock.clock.size"]), ["lock.clock.size"])
        self.assertEqual(self.st.get("lock.clock.size"), 196)
        self.assertEqual(self.st.get("lock.date.size"), 20)
        self.st.reset()
        self.assertEqual(self.st.get("lock.date.size"), 15)

    def test_dirty_flag(self):
        self.st.profile_save("A")
        self.assertFalse(self.st.dirty)
        self.st.set("lock.clock.size", 150)
        self.assertTrue(self.st.dirty)


class DebouncerTest(unittest.TestCase):
    def test_burst_gives_one_flush(self):
        t = [0.0]
        d = Debouncer(fast_ms=150, heavy_ms=800, clock=lambda: t[0])
        for i in range(10):
            d.push("lock", heavy=False)
            t[0] += 0.01
            self.assertEqual(d.pop_due(), set())
        t[0] += 0.2
        self.assertEqual(d.pop_due(), {"lock"})
        self.assertEqual(d.pop_due(), set())

    def test_heavy_waits(self):
        t = [0.0]
        d = Debouncer(fast_ms=150, heavy_ms=800, clock=lambda: t[0])
        d.push("theme", heavy=True)
        t[0] += 0.3
        self.assertEqual(d.pop_due(), set())
        self.assertEqual(d.flush_heavy(), {"theme"})


class BackupTest(unittest.TestCase):
    def test_snapshot_once_and_restore(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "conf.txt")
            open(src, "w").write("originale")
            dest = os.path.join(tmp, "orig")
            self.assertTrue(backup.snapshot(dest, [src]))
            open(src, "w").write("modificato")
            self.assertFalse(backup.snapshot(dest, [src]))  # solo la prima volta
            backup.restore(dest)
            self.assertEqual(open(src).read(), "originale")


if __name__ == "__main__":
    unittest.main()
