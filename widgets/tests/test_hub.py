import importlib.util
import os
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("hub", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../code/hub.py"))
H = importlib.util.module_from_spec(spec)
spec.loader.exec_module(H)

UPOWER = """Device: /org/freedesktop/UPower/devices/DisplayDevice
  power supply:         no
  percentage:          0%

Device: /org/freedesktop/UPower/devices/mouse_hidpp_battery_0
  native-path:          hidpp_battery_0
  model:                G305 Lightspeed
  power supply:         no
  mouse
    present:             yes
    state:               discharging
    percentage:          55%

Device: /org/freedesktop/UPower/devices/headset_dev_AA
  model:                WH-1000XM4
  headset
    state:               charging
    percentage:          80%
"""


class HubTest(unittest.TestCase):
    def test_upower(self):
        b = H.parse_upower(UPOWER)
        self.assertEqual([(x["name"], x["kind"], x["pct"], x["charging"]) for x in b],
                         [("G305 Lightspeed", "Mouse", 55, False), ("WH-1000XM4", "Cuffie", 80, True)])

    def test_reminders_keep_recent_late_ones(self):
        now = 1_000_000
        items = [{"id": "a", "at": now + 600, "text": "dopo"}, {"id": "b", "at": now - 600, "text": "in ritardo"},
                 {"id": "c", "at": now - 200000, "text": "vecchio"}, {"id": "d", "at": now + 60, "text": "fatto", "done": True}]
        r = H.reminders(items, now)
        self.assertEqual([(x["id"], x["late"]) for x in r], [("b", True), ("a", False)])

    def test_photos_skip_screenshots_and_wallpapers(self):
        with tempfile.TemporaryDirectory() as d:
            for p in ("Vacanze/mare.jpg", "Schermate/s.png", "Sfondi/w.jpg", "wallhaven-1.jpg", "gatto.PNG", "doc.pdf"):
                os.makedirs(os.path.dirname(os.path.join(d, p)) or d, exist_ok=True)
                open(os.path.join(d, p), "w").close()
            got = sorted(os.path.relpath(x["path"], d) for x in H.photos(d, seed=1))
            self.assertEqual(got, ["Vacanze/mare.jpg", "gatto.PNG"])

    def test_focus_today_counts_only_today(self):
        import time
        now = time.mktime((2026, 12, 14, 12, 0, 0, 0, 0, -1))
        log = [{"day": "2026-12-14", "min": 25, "full": True}, {"day": "2026-12-14", "min": 10, "full": False},
               {"day": "2026-12-13", "min": 50, "full": True}]
        self.assertEqual(H.focus_today(log, now), (35, 1))


if __name__ == "__main__":
    unittest.main()
