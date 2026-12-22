import os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import checkup_bridge as B  # noqa: E402


class BridgeTest(unittest.TestCase):
    def test_parses_report(self):
        out = '{"summary": {"state": "ok", "ok": 2, "warn": 0, "bad": 0, "info": 0}, "items": [], "changes": []}'
        r = B.report(run=lambda cmd: (0, out))
        self.assertEqual(r["summary"]["state"], "ok")

    def test_error_gives_readable_item(self):
        r = B.report(run=lambda cmd: (1, ""))
        self.assertEqual(r["summary"]["state"], "warn")
        self.assertEqual(r["items"][0]["title"], "Check-up")

    def test_headline(self):
        self.assertEqual(B.headline({"state": "ok"}), "Tutto in ordine")
        self.assertEqual(B.headline({"state": "warn", "warn": 2}), "2 cose da guardare")
        self.assertEqual(B.headline({"state": "warn", "warn": 1}), "1 cosa da guardare")
        self.assertEqual(B.headline({"state": "bad", "bad": 1}), "C'è un problema")
        self.assertEqual(B.headline({}), "Controllo in corso…")

    def test_command(self):
        self.assertEqual(B.cmd()[-1].endswith("checkup.py"), True)
        self.assertEqual(B.cmd("repair")[-1], "repair")


class NotifyBridgeTest(unittest.TestCase):
    def test_set_notify_command(self):
        seen = []
        B.set_notify(False, run=lambda c: seen.append(c) or (0, ""))
        self.assertEqual(seen[0][-2:], ["notify", "off"])
        B.set_notify(True, run=lambda c: seen.append(c) or (0, ""))
        self.assertEqual(seen[1][-1], "on")


if __name__ == "__main__":
    unittest.main()
