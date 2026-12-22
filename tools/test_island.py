"""Prove della Mocha Island: appunti che capiscono e riconoscimento della cattura dello schermo."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools import island as I  # noqa: E402


class Clip(unittest.TestCase):
    def kind(self, t):
        c = I.classify_clip(t)
        return c and c["kind"]

    def test_kinds(self):
        self.assertEqual(self.kind("mario.rossi@gmail.com"), "email")
        self.assertEqual(self.kind("#f4ad7b"), "color")
        self.assertEqual(self.kind("IT60 X054 2811 1010 0000 0123 456"), "iban")
        self.assertEqual(self.kind("RR123456789IT"), "parcel")
        self.assertEqual(self.kind("+39 333 123 4567"), "phone")
        self.assertEqual(self.kind("Via Roma 12, 00100 Roma"), "address")
        self.assertEqual(I.classify_clip("12*7+3")["result"], "87")
        self.assertEqual(I.classify_clip("10/4")["result"], "2,5")

    def test_ignores_normal_text(self):
        for t in ("ciao come stai", "2026", "https://example.com", "", "riga uno\nriga due", "x" * 300):
            self.assertIsNone(I.classify_clip(t), t)


class Screen(unittest.TestCase):
    def test_screencast(self):
        dump = '''	id 80, type PipeWire:Interface:Node/3
 		application.name = "OBS Studio"
 		media.class = "Stream/Input/Video"
	id 81, type PipeWire:Interface:Node/3
 		application.name = "kwin_wayland"
 		media.class = "Stream/Input/Video"
	id 82, type PipeWire:Interface:Node/3
 		application.name = "Firefox"
 		media.class = "Stream/Output/Audio"'''
        self.assertEqual(I.screencasts(dump), ["OBS Studio"])
        self.assertEqual(I.screencasts(""), [])




class Notifications(unittest.TestCase):
    """Notifiche inoltrate da Plasma all'isola (org.kde.NotificationWatcher.Notify)."""

    def args(self, actions=(), hints=None, summary="Giulia", body="Stasera alle 8?", icon=""):
        return (24, "Telegram", 0, icon, summary, body, list(actions), hints or {}, -1)

    def test_actions_and_default(self):
        n = I.parse_notify(self.args(["default", "", "reply", "Rispondi", "later", "Più tardi", "x", "Terza"]), "/tmp")
        self.assertEqual([a["key"] for a in n["actions"]], ["reply", "later"])   # al massimo due, senza "default"
        self.assertTrue(n["hasDefault"])
        self.assertEqual((n["id"], n["title"], n["body"]), (24, "Giulia", "Stasera alle 8?"))

    def test_inline_reply_diventa_rispondi(self):
        n = I.parse_notify(self.args(["default", "", "inline-reply", "", "read", "Segna come letto"]), "/tmp")
        self.assertEqual([(a["key"], a["label"]) for a in n["actions"]], [(I.REPLY, "Rispondi"), ("read", "Segna come letto")])
        n = I.parse_notify(self.args(["inline-reply", "", "r", "Rispondi"]), "/tmp")      # gia' c'e': niente doppione
        self.assertEqual([a["key"] for a in n["actions"]], ["r"])

    def test_markup_and_empty_title(self):
        n = I.parse_notify(self.args(summary="", body="<b>Ciao</b> &amp; <i>a presto</i><br/>riga"), "/tmp")
        self.assertEqual(n["title"], "Telegram")
        self.assertEqual(n["body"], "Ciao & a presto riga")

    def test_urgency_and_icons(self):
        n = I.parse_notify(self.args(hints={"urgency": 2}, icon="org.telegram.desktop"), "/tmp")
        self.assertTrue(n["urgent"])
        self.assertEqual((n["icon"], n["image"]), ("org.telegram.desktop", ""))
        n = I.parse_notify(self.args(hints={"urgency": b"\x01"}, icon="/percorso/che/non/esiste.png"), "/tmp")
        self.assertFalse(n["urgent"])
        self.assertEqual((n["icon"], n["image"]), ("", ""))

    def test_image_data(self):
        import tempfile
        raw = bytes([255, 0, 0, 255] * 4)                 # 2x2 rosso, con trasparenza
        with tempfile.TemporaryDirectory() as d:
            n = I.parse_notify(self.args(hints={"image-data": (2, 2, 8, True, 8, 4, raw)}), d)
            self.assertTrue(n["image"].endswith("n24.png") and os.path.exists(n["image"]))


class PlasmaPopups(unittest.TestCase):
    def test_groups(self):
        rc = ("[Applications][org.telegram.desktop]\nSeen=true\n\n[Applications][firefox]\nShowPopups=false\n\n"
              "[Services][kdeconnect]\nSeen=true\n\n[DoNotDisturb]\nUntil=2099,12,31,23,59,0\nShowPopups=false\n")
        self.assertEqual(I.popup_groups(rc), {("Applications", "org.telegram.desktop"): False,
                                              ("Applications", "firefox"): True,
                                              ("Services", "kdeconnect"): False})


if __name__ == "__main__":
    unittest.main()
