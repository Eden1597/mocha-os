import importlib.util, os, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("modes", os.path.join(HERE, "modes.py"))
M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M)


class ModesTest(unittest.TestCase):
    def test_four_modes(self):
        self.assertEqual(list(M.MODES), ["concentrazione", "gioco", "presentazione", "relax"])
        for m in M.MODES.values():
            self.assertIn("title", m); self.assertIn("icon", m)

    def test_hold_command_wraps_what_is_needed(self):
        g = M.hold_cmd("gioco")
        self.assertEqual(g[:2], ["systemd-run", "--user"])
        self.assertIn("--unit=mochaglass-mode", g)
        self.assertIn("gamemoderun", g)
        self.assertIn("systemd-inhibit", g)
        self.assertEqual(g[-2:], ["hold", "gioco"])
        r = M.hold_cmd("relax")
        self.assertNotIn("gamemoderun", r)
        self.assertNotIn("systemd-inhibit", r)
        self.assertNotIn("gamemoderun", M.hold_cmd("presentazione"))
        self.assertIn("systemd-inhibit", M.hold_cmd("presentazione"))

    def test_changes_and_restore(self):
        cur = {"profile": "balanced", "night": "false", "bright": 35, "sched": ""}
        ch = M.changes("gioco", cur)
        self.assertEqual(ch, {"profile": "performance", "sched": "lavd"})
        ch = M.changes("relax", cur)
        self.assertEqual(ch, {"profile": "power-saver", "night": "true", "bright": 50})
        self.assertEqual(M.changes("presentazione", cur), {"bright": 100})
        self.assertEqual(M.changes("concentrazione", cur), {})
        # da ripristinare: solo cio' che la modalita' ha cambiato, ai valori di prima
        self.assertEqual(M.saved_for({"profile": "power-saver", "night": "true", "bright": 50}, cur),
                         {"profile": "balanced", "night": "false", "bright": 35})

    def test_switching_mode_keeps_original_saved(self):
        orig = {"profile": "balanced", "night": "false", "bright": 35}
        s1 = M.saved_for({"profile": "performance"}, orig)
        # passando da gioco a relax il "prima" resta quello originale
        now = {"profile": "performance", "night": "false", "bright": 35}
        s2 = M.merge_saved(s1, M.saved_for(M.changes("relax", now), now))
        self.assertEqual(s2, {"profile": "balanced", "night": "false", "bright": 35})

    def test_mode_owns_brightness(self):
        self.assertTrue(M.owns_brightness({"mode": "relax"}))
        self.assertFalse(M.owns_brightness({"mode": "gioco"}))
        self.assertFalse(M.owns_brightness({}))


class ConfigureTest(unittest.TestCase):
    def test_no_config_keeps_defaults(self):
        m = M.configure(M.BASE, {})
        self.assertEqual({k: {a: b for a, b in v.items() if a != "what"} for k, v in m.items()}, M.BASE)
        self.assertEqual(m["concentrazione"]["what"], "Profilo bilanciato, niente notifiche")

    def test_overrides(self):
        m = M.configure(M.BASE, {"gioco": {"dnd": False, "profile": "", "bright": 80},
                                 "relax": {"night": "", "bright": 0}, "ignota": {"dnd": True}})
        self.assertNotIn("dnd", m["gioco"])
        self.assertNotIn("profile", m["gioco"])
        self.assertEqual(m["gioco"]["bright"], 80)
        self.assertTrue(m["gioco"]["gamemode"])
        self.assertNotIn("night", m["relax"])
        self.assertNotIn("bright", m["relax"])
        self.assertNotIn("ignota", m)
        self.assertEqual(M.BASE["gioco"]["profile"], "performance")   # la base non cambia

    def test_describe(self):
        self.assertEqual(M.describe({"dnd": True}), "Niente notifiche")
        self.assertEqual(M.describe({"inhibit": True, "bright": 100, "dnd": True}),
                         "Schermo sempre acceso, luminosità 100%, niente notifiche")
        self.assertEqual(M.describe({"profile": "power-saver", "night": "true"}), "PC silenzioso, luce calda")
        self.assertEqual(M.describe({}), "Non cambia niente")

    def test_configured_text_follows_settings(self):
        m = M.configure(M.BASE, {"concentrazione": {"night": "true"}})
        self.assertEqual(m["concentrazione"]["what"], "Profilo bilanciato, luce calda, niente notifiche")


if __name__ == "__main__":
    unittest.main()
