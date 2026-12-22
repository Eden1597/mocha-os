import importlib.util, os, unittest

CODE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "code")
spec = importlib.util.spec_from_file_location("keys", os.path.join(CODE, "keys.py"))
K = importlib.util.module_from_spec(spec); spec.loader.exec_module(K)

RC = r"""[kwin]
Overview=Meta+W,Meta+W,Attiva/disattiva la panoramica
Window Quick Tile Left=Meta+Left,Meta+Left,Incastra la finestra a sinistra
Walk Through Windows=Alt+Tab\tMeta+Tab,Alt+Tab,Percorri le finestre
PoloniumActivateRight=Meta+L,none,Polonium: Activate Right
Window Close=Alt+F4,Alt+F4,Chiudi la finestra
Unused=none,none,Niente
_k_friendly_name=KWin

[ksmserver]
Lock Session=Screensaver\tMeta+L,Meta+L\tScreensaver,Blocca sessione

[plasmashell]
activate widget 456=Alt+F1,none,Attiva oggetto Mocha Menu
activate widget 32=Alt+F1,none,Attiva oggetto Avviatore di applicazioni
activate task manager entry 1=Meta+1,Meta+1,Attiva la voce 1

[kmix]
mute=Volume Mute,Volume Mute,Silenzia
"""


class KeysTest(unittest.TestCase):
    def setUp(self):
        self.db = K.parse(RC)

    def test_parse(self):
        self.assertEqual(self.db["kwin"]["Walk Through Windows"]["keys"], ["Alt+Tab", "Meta+Tab"])
        self.assertEqual(self.db["kwin"]["Unused"]["keys"], [])
        self.assertNotIn("_k_friendly_name", self.db["kwin"])
        self.assertEqual(self.db["ksmserver"]["Lock Session"]["keys"], ["Screensaver", "Meta+L"])

    def test_caps(self):
        self.assertEqual(K.caps("Meta+Ctrl+Left"), ["Meta", "Ctrl", "←"])
        self.assertEqual(K.caps("Alt+Shift+Tab"), ["Alt", "Maiusc", "Tab"])
        self.assertEqual(K.caps("Meta+PgUp"), ["Meta", "Pag ↑"])
        self.assertEqual(K.caps("Meta++"), ["Meta", "+"])
        self.assertEqual(K.caps("Meta+Space"), ["Meta", "Spazio"])

    def test_hardware_keys_hidden(self):
        self.assertTrue(K.hardware("Screensaver"))
        self.assertTrue(K.hardware("Volume Mute"))
        self.assertFalse(K.hardware("Meta+L"))
        self.assertEqual(K.combos(["Screensaver", "Meta+L"]), [["Meta", "L"]])

    def test_conflicts_ignore_stale_widgets(self):
        c = K.conflicts(self.db, present_widgets={456})
        self.assertEqual(c, [{"keys": ["Meta", "L"], "actions": ["Blocca sessione", "Polonium: Activate Right"]}])
        # con il vecchio widget 32 ancora presente, anche Alt+F1 sarebbe un conflitto
        c2 = K.conflicts(self.db, present_widgets={456, 32})
        self.assertEqual(len(c2), 2)

    def test_mocha_widgets(self):
        m = K.mocha_widgets(self.db, present_widgets={456})
        self.assertEqual(m, [{"label": "Mocha Menu", "keys": [["Alt", "F1"]]}])

    def test_sections(self):
        out = K.build(self.db, present_widgets={456})
        titles = [s["title"] for s in out["sections"]]
        self.assertEqual(titles[0], "Essenziali")
        ess = out["sections"][0]["items"]
        self.assertIn({"label": "Mocha Menu", "keys": [["Alt", "F1"]]}, ess)
        self.assertIn({"label": "Panoramica delle finestre", "keys": [["Meta", "W"]]}, ess)
        # nessuna sezione vuota, nessuna voce senza tasti
        for s in out["sections"]:
            self.assertTrue(s["items"])
            for i in s["items"]:
                self.assertTrue(i["keys"])


if __name__ == "__main__":
    unittest.main()
