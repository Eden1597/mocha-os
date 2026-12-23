import os, sys, tempfile, unittest
_PROVE = tempfile.TemporaryDirectory(prefix="mocha-prove-"); tempfile.tempdir = _PROVE.name      # si svuota da sola alla fine

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sysmgr as M  # noqa: E402


def tmpfile(text):
    fd, p = tempfile.mkstemp()
    with os.fdopen(fd, "w") as fh:
        fh.write(text)
    return p


class BootTest(unittest.TestCase):
    def test_plymouth_accent(self):
        p = tmpfile("[two-step]\nBackgroundStartColor=0x1e1e2e\nProgressBarForegroundColor=0xf4a87b\n")
        self.assertEqual(M.plymouth_accent(p), "#f4a87b")
        self.assertEqual(M.plymouth_accent("/nope"), "")

    def test_boot_state(self):
        ply = tmpfile("ProgressBarForegroundColor=0xf4a87b\n")
        cur = tmpfile("#89b4fa\n")
        run = lambda cmd: (0, "mochaglass\n")
        st = M.boot_state(run=run, plymouth_conf=ply, accent_file=cur)
        self.assertEqual(st, dict(installed=True, accent="#f4a87b", current="#89b4fa", stale=True))
        st = M.boot_state(run=lambda cmd: (0, "bgrt\n"), plymouth_conf=ply, accent_file=cur)
        self.assertFalse(st["installed"]); self.assertFalse(st["stale"])

    def test_setup_command_is_sudo_script(self):
        self.assertTrue(M.BOOT_SETUP_CMD.startswith("sudo bash "))
        self.assertIn("boot-setup.sh", M.BOOT_SETUP_CMD)
        self.assertIn("snapshots-setup.sh", M.SNAP_SETUP_CMD)


class WidgetTest(unittest.TestCase):
    def test_scripts(self):
        self.assertIn("org.cristiano.mochaupdates", M.widget_query_js())
        add = M.widget_set_js(True)
        self.assertIn("addWidget", add); self.assertIn("org.kde.plasma.systemtray", add)
        self.assertIn("remove()", M.widget_set_js(False))

    def test_parse_present(self):
        self.assertTrue(M.parse_present("1\n"))
        self.assertFalse(M.parse_present("0\n"))
        self.assertFalse(M.parse_present(""))


class UpdatesTest(unittest.TestCase):
    def test_counts(self):
        run = lambda cmd, cwd=None: (0, '{"rpm": 2, "flatpak": 1, "offline": 0, "error": ""}\n')
        self.assertEqual(M.update_counts(run=run), dict(rpm=2, flatpak=1, offline=0, error=""))
        bad = lambda cmd, cwd=None: (1, "")
        self.assertEqual(M.update_counts(run=bad)["error"], "controllo non riuscito")


if __name__ == "__main__":
    unittest.main()
