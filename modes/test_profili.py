import unittest
import profili as p

ON = {r["id"]: True for r in p.RULES}


class T(unittest.TestCase):
    def test_match_obs(self):
        self.assertEqual(p.wanted(["/usr/bin/obs --startreplaybuffer"], ON)["mode"], "presentazione")

    def test_steam_left_to_auto(self):
        self.assertIsNone(p.wanted(["/home/x/.steam/ubuntu12_32/reaper SteamLaunch AppId=2050650 -- foo"], ON))

    def test_disabled_rule(self):
        self.assertIsNone(p.wanted(["obs"], dict(ON, obs=False)))

    def test_start_when_free(self):
        self.assertEqual(p.decide({"mode": "gioco"}, "", ""), ("start", "gioco"))

    def test_respects_manual_mode(self):
        self.assertIsNone(p.decide({"mode": "gioco"}, "relax", ""))

    def test_stop_only_own(self):
        self.assertEqual(p.decide(None, "gioco", "gioco"), ("stop", None))
        self.assertIsNone(p.decide(None, "gioco", ""))


if __name__ == "__main__":
    unittest.main()
