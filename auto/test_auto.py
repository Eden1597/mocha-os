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
        self.assertIsNone(auto.game_decision(True, "", False, spenta=True))    # spenta a mano mentre si gioca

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


class GiochiFuoriDaSteam(unittest.TestCase):
    def test_lanciatori(self):
        self.assertTrue(auto.altro_gioco(["python3 /usr/bin/umu-run /giochi/a.exe"]))
        self.assertTrue(auto.altro_gioco(["lutris-wrapper: Hades"]))
        self.assertFalse(auto.altro_gioco(["lutris", "heroic --no-sandbox"]))

    def test_menu(self):
        g = "[Desktop Entry]\nName=%s\nExec=%s\nCategories=%s\n"
        self.assertTrue(auto.e_un_gioco(g % ("SuperTuxKart", "supertuxkart", "Game;ArcadeGame;")))
        self.assertFalse(auto.e_un_gioco(g % ("Steam", "steam %U", "Game;Network;")))
        self.assertTrue(auto.e_un_gioco(g % ("Doom", "gamemoderun mangohud doom %U", "Game;")))
        self.assertFalse(auto.e_un_gioco(g % ("Hades", "gamemoderun steam steam://rungameid/1", "Game;")))
        self.assertFalse(auto.e_un_gioco(g % ("Solitario", "kpat", "Game;CardGame;")))
        self.assertFalse(auto.e_un_gioco(g % ("Kate", "kate", "Utility;")))

    def test_gruppi(self):
        self.assertEqual(auto.app_del_cgroup("app-org.kde.kate@12ab.service"), "org.kde.kate")
        self.assertEqual(auto.app_del_cgroup("app-flatpak-org.x.Y-123.scope"), "org.x.Y")
        self.assertEqual(auto.app_del_cgroup(r"app-super\x2dtux-123.scope"), "super-tux")
        self.assertEqual(auto.app_del_cgroup("app-foo@autostart.service"), "")


class Posti(unittest.TestCase):
    def test_una_riga_al_minuto(self):
        g = auto.segna_posti([], 0, ["a"])
        g = auto.segna_posti(g, 300, ["a"])
        self.assertEqual(len(g), 1)                          # niente di nuovo
        g = auto.segna_posti(g, 400, ["b"])
        g = auto.segna_posti(g, 420, ["c"])                  # stesso minuto: si aggiorna
        self.assertEqual([x["w"] for x in g], [["a"], ["c"]])
        self.assertEqual(len(auto.segna_posti(g, 430, ["a"])), 1)      # tornata com'era


if __name__ == "__main__":
    unittest.main()
