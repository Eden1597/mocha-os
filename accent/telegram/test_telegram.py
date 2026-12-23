import importlib.util, os, sys, tempfile, unittest, zipfile, shutil
_PROVE = tempfile.TemporaryDirectory(prefix="mocha-prove-"); tempfile.tempdir = _PROVE.name      # si svuota da sola alla fine
SRC = os.path.expanduser("~/.local/share/mochaglass-accent/apps-accent.py")
spec = importlib.util.spec_from_file_location("apps_accent", SRC); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

class T(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        shutil.copy(os.path.expanduser("~/.local/share/mochaglass-accent/telegram/catppuccin-mocha.palette"),
                    os.path.join(self.d, "catppuccin-mocha.palette"))
    def tearDown(self): shutil.rmtree(self.d)
    def palette(self, out):
        with zipfile.ZipFile(out) as z:
            return z.read("colors.tdesktop-theme").decode(), z.namelist()
    def test_accent_and_name(self):
        out = m.telegram("#80d7f0", tdir=self.d, backdrop=None)
        p, names = self.palette(out)
        self.assertIn("ctpAccent: #80d7f0;", p)
        self.assertNotIn("ctpAccent: ctpGreen;", p)
        self.assertIn("name: Mocha OS", p)
        self.assertNotIn("wallpaper:", p)
        self.assertIn("trayCounterBg: ctpAccent", p)
        self.assertIn("callAnswerBg: ctpGreen", p)   # verde semantico invariato
        self.assertEqual(names, ["colors.tdesktop-theme"])
    def test_background_included(self):
        bg = os.path.join(self.d, "bg.png")
        os.system(f"magick -size 64x36 xc:'#334455' {bg}")
        out = m.telegram("#a6e3a1", tdir=self.d, backdrop=bg)
        p, names = self.palette(out)
        self.assertIn("background.jpg", names)
        self.assertIn("ctpAccent: #a6e3a1;", p)
    def test_missing_template_is_noop(self):
        os.remove(os.path.join(self.d, "catppuccin-mocha.palette"))
        self.assertIsNone(m.telegram("#80d7f0", tdir=self.d, backdrop=None))

    def test_content_stable_and_sensitive(self):
        out = m.telegram("#80d7f0", tdir=self.d, backdrop=None); a = m.tg_content(out)
        m.telegram("#80d7f0", tdir=self.d, backdrop=None); b = m.tg_content(out)
        m.telegram("#ef81c9", tdir=self.d, backdrop=None); c = m.tg_content(out)
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)
        self.assertIsNone(m.tg_content(os.path.join(self.d, "nope")))
    def test_update_notifies_only_on_change(self):
        calls = []
        orig = m.notify_telegram
        m.notify_telegram = lambda path: calls.append(path)
        try:
            m.telegram_update("#80d7f0", tdir=self.d, backdrop=None, installed=True)   # primo tema: avvisa
            m.telegram_update("#80d7f0", tdir=self.d, backdrop=None, installed=True)   # uguale: no
            m.telegram_update("#ef81c9", tdir=self.d, backdrop=None, installed=True)   # cambiato: avvisa
            m.telegram_update("#a6e3a1", tdir=self.d, backdrop=None, installed=False)  # senza Telegram: no
        finally:
            m.notify_telegram = orig
        self.assertEqual(len(calls), 2)
        self.assertTrue(calls[0].endswith("MochaGlass.tdesktop-theme"))
    def test_notify_debounced_and_replaces_previous(self):
        calls = []
        m.notify_telegram("/x/MochaGlass.tdesktop-theme", runner=lambda cmd: calls.append(cmd))
        self.assertEqual(calls[0][:3], ["systemctl", "--user", "stop"])
        self.assertIn("mochaglass-telegram-notify-*", calls[0])
        script = calls[1][-1]
        self.assertTrue(script.startswith("sleep 20;"))
        self.assertIn("--unit", calls[1])


unittest.main()
