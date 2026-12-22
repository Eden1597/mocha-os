import unittest
import auto


class GameTest(unittest.TestCase):
    def test_detects_steam_game(self):
        self.assertTrue(auto.steam_game_running(["bash", "/home/x/.steam/ubuntu12_32/reaper SteamLaunch AppId=2050650 -- proton"]))
        self.assertFalse(auto.steam_game_running(["steam -silent", "steamwebhelper --type=gpu"]))

    def test_turns_on_only_when_no_mode(self):
        self.assertEqual(auto.game_decision(True, "", False), "on")
        self.assertIsNone(auto.game_decision(True, "concentrazione", False))   # non scavalca le scelte
        self.assertIsNone(auto.game_decision(True, "gioco", True))

    def test_turns_off_only_its_own(self):
        self.assertEqual(auto.game_decision(False, "gioco", True), "off")
        self.assertIsNone(auto.game_decision(False, "gioco", False))           # accesa a mano: resta
        self.assertIsNone(auto.game_decision(False, "relax", True))            # cambiata nel frattempo


class TimeTest(unittest.TestCase):
    def test_add_time_sums_and_names(self):
        d = auto.add_time({}, "org.kde.dolphin", 5, ("Dolphin", "system-file-manager"))
        d = auto.add_time(d, "org.kde.dolphin", 7.6)
        self.assertEqual(d["org.kde.dolphin"]["secs"], 12)
        self.assertEqual(d["org.kde.dolphin"]["name"], "Dolphin")

    def test_ignores_empty(self):
        self.assertEqual(auto.add_time({}, "", 5), {})
        self.assertEqual(auto.add_time({}, "x", 0), {})


class TimelineTest(unittest.TestCase):
    def test_lontano_dal_pc(self):
        import time
        import types
        a = auto.Auto.__new__(auto.Auto)
        a.app, a.owned, a.suona, a.suona_at = "firefox", False, False, time.monotonic()
        a.extras = types.SimpleNamespace(away_since=None)
        self.assertFalse(a.lontano())
        a.extras.away_since = time.monotonic() - 60
        self.assertFalse(a.lontano())                  # fermo da poco: stai leggendo
        a.extras.away_since = time.monotonic() - 600
        self.assertTrue(a.lontano())
        a.suona = True                                 # guardi un video
        self.assertFalse(a.lontano())
        a.suona, a.owned = False, True                 # giochi col controller
        self.assertFalse(a.lontano())

    def test_segments(self):
        t = []
        auto.add_segment(t, "firefox", 100, 160)
        auto.add_segment(t, "firefox", 200, 260)       # pausa breve: stesso pezzo
        auto.add_segment(t, "kate", 260, 300)
        auto.add_segment(t, "firefox", 1000, 1010)     # pausa lunga: pezzo nuovo
        auto.add_segment(t, "", 1, 2)
        self.assertEqual(t, [["firefox", 100, 260], ["kate", 260, 300], ["firefox", 1000, 1010]])


if __name__ == "__main__":
    unittest.main()
