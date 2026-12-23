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




class Schermi(unittest.TestCase):
    """A schermo spento l'isola non disegna: capire quando lo sono davvero tutti."""

    def prova(self, *stati):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            for i, (collegato, dpms) in enumerate(stati):
                os.makedirs(f"{d}/card1-DP-{i}")
                for nome, v in (("status", collegato), ("dpms", dpms)):
                    with open(f"{d}/card1-DP-{i}/{nome}", "w") as fh:
                        fh.write(v + "\n")
            return I.schermi_spenti(d)

    def test_schermi(self):
        self.assertTrue(self.prova(("connected", "Off"), ("connected", "Off"), ("disconnected", "On"), ("unknown", "On")))
        self.assertFalse(self.prova(("connected", "Off"), ("connected", "On")))
        self.assertFalse(self.prova(("disconnected", "Off")))      # nessuno schermo riconosciuto: nel dubbio accesi
        self.assertFalse(self.prova())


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

    def test_nome_icona_in_image_path(self):
        n = I.parse_notify(self.args(hints={"image-path": "system-shutdown"}), "/tmp")
        self.assertEqual((n["icon"], n["image"]), ("system-shutdown", ""))

    def test_avviso_di_un_servizio_kde(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "powerdevil.notifyrc"), "w") as fh:
                fh.write("[Global]\nIconName=x\n[Event/lowbattery]\nName=a\nIconName=battery-caution\n[Event/altro]\nName=b\n")
            self.assertEqual(I.event_icon("powerdevil", "lowbattery", d), "battery-caution")
            self.assertEqual(I.event_icon("powerdevil", "altro", d), "")
            self.assertEqual(I.event_icon("../powerdevil", "lowbattery", d), "")
            self.assertEqual(I.event_icon("manca", "lowbattery", d), "")
        n = I.parse_notify(self.args(hints={"x-kde-appname": "freespacenotifier"}), "/tmp")
        self.assertEqual(n["segno"], "attenzione")

    def test_marchi_interi_e_foto_nel_cerchio(self):
        import tempfile
        from PySide6.QtCore import QRectF
        from PySide6.QtGui import QColor, QImage, QPainter
        with tempfile.TemporaryDirectory() as d:
            for nome, raggio, logo in (("foto", 0, False), ("tondo", 50, False), ("marchio", 22, True)):
                im = QImage(100, 100, QImage.Format_ARGB32)
                im.fill(0)
                p = QPainter(im)
                p.setPen(QColor(0, 0, 0, 0))
                p.setBrush(QColor("red"))
                p.drawRoundedRect(QRectF(0, 0, 100, 100), raggio, raggio)
                p.end()
                f = os.path.join(d, nome + ".png")
                im.save(f)
                n = I.parse_notify(self.args(icon=f), d)
                self.assertEqual((n["icon"], n["image"]), (f, "") if logo else ("", f), nome)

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

    def test_avvisi_di_mocha_e_kde(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            for f in ("powerdevil.notifyrc", "bluedevil.notifyrc", "leggimi.txt"):
                open(os.path.join(d, f), "w").close()
            self.assertEqual(I.service_groups(d), [("Applications", "@other"), ("Services", "bluedevil"), ("Services", "powerdevil")])
        self.assertEqual(I.service_groups("/non/esiste"), [("Applications", "@other")])

    def test_urgenti_con_non_disturbare(self):
        self.assertTrue(I.critical_in_dnd("[DoNotDisturb]\nUntil=2099\n"))          # di serie passano, come in KDE
        self.assertFalse(I.critical_in_dnd("[Notifications]\nCriticalInDndMode=false\n"))
        self.assertTrue(I.critical_in_dnd("[Notifications]\nCriticalInDndMode=true\n"))


class Segni(unittest.TestCase):
    """Icone animate degli avvisi (qml/segni.js)."""

    @classmethod
    def setUpClass(cls):
        from PySide6.QtCore import QCoreApplication
        from PySide6.QtQml import QJSEngine
        cls.app = QCoreApplication.instance() or QCoreApplication([])
        cls.js = QJSEngine()
        src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "qml", "segni.js")).read()
        r = cls.js.evaluate(src.replace(".pragma library", ""))
        assert not r.isError(), r.toString()

    def ev(self, code):
        r = self.js.evaluate(code)
        self.assertFalse(r.isError(), r.toString())
        return r.toVariant()

    def test_dal_nome_dell_icona(self):
        for icona, segno in (("dialog-warning", "attenzione"), ("emblem-ok-symbolic", "successo"), ("battery-010", "batteria"),
                             ("battery-low", "batteria"), ("security-high", "sicurezza"), ("security-low", "errore"),
                             ("alarm-symbolic", "timer"), ("appointment-soon", "promemoria"), ("system-software-install", "download"),
                             ("system-software-update", "aggiornamento"), ("folder-download", "download"),
                             ("org.telegram.desktop", ""), ("updatefoo", ""), ("", ""), ("toString", "")):
            self.assertEqual(self.ev("scegli('', '%s', '')" % icona), segno, icona)

    def test_chi_lo_chiede_vince_e_la_foto_resta(self):
        self.assertEqual(self.ev("scegli('acqua', 'dialog-warning', '')"), "acqua")
        self.assertEqual(self.ev("scegli('acqua', '', '/tmp/x.png')"), "acqua")
        self.assertEqual(self.ev("scegli('nonesiste', 'dialog-warning', '')"), "attenzione")
        self.assertEqual(self.ev("scegli('constructor', '', '')"), "")
        self.assertEqual(self.ev("scegli('', 'dialog-warning', '/tmp/x.png')"), "")

    def test_livello(self):
        self.assertEqual(self.ev("livello('Batteria al 9%', 'battery-caution')"), 0.09)
        self.assertEqual(self.ev("livello('', 'battery-080')"), 0.8)
        self.assertEqual(self.ev("livello('', 'battery-low')"), -1)          # KDE la usa anche per «alimentatore staccato»
        self.assertEqual(self.ev("livello('', 'battery-caution')"), 0.12)
        self.assertEqual(self.ev("livello('In carica', 'battery-charging')"), -1)

    def test_ogni_icona_porta_a_un_disegno(self):
        self.assertEqual(self.ev("Object.keys(ICONE).filter(k => !SEGNI[ICONE[k]]).join()"), "")

    def test_il_segno_arriva_dalla_notifica(self):
        a = (3, "Mocha OS", 0, "chronometer", "Bevi", "", ["a", "Uno", "b", "Due", "c", "Tre"], {"x-mocha-segno": "acqua"}, 2500)
        n = I.parse_notify(a, "/tmp")
        self.assertEqual((n["segno"], n["nostra"], n["timeout"], len(n["actions"])), ("acqua", True, 2500, 3))
        n = I.parse_notify((3, "Telegram") + a[2:7] + ({}, -1), "/tmp")
        self.assertEqual((n["segno"], n["nostra"], len(n["actions"])), ("", False, 2))


if __name__ == "__main__":
    unittest.main()
