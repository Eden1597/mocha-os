import importlib.util, os, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("checkup", os.path.join(HERE, "checkup.py"))
C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)


G = 1024 ** 3


class DiskTest(unittest.TestCase):
    GOOD = {"avail_spare": 100, "spare_thresh": 1, "percent_used": 1, "media_errors": 0, "unsafe_shutdowns": 21}

    def test_healthy(self):
        r = C.disk_health(self.GOOD, warning=[], hours=1148, temp_k=313)
        self.assertEqual(r["state"], "ok")
        self.assertEqual(r["detail"], "Usura 1% · 1148 ore di uso · 40 °C")

    def test_critical_warning(self):
        self.assertEqual(C.disk_health(self.GOOD, warning=["spare"], hours=1, temp_k=313)["state"], "bad")

    def test_worn_or_errors_or_hot(self):
        self.assertEqual(C.disk_health(dict(self.GOOD, percent_used=85), [], 1, 313)["state"], "warn")
        self.assertEqual(C.disk_health(dict(self.GOOD, media_errors=3), [], 1, 313)["state"], "warn")
        self.assertEqual(C.disk_health(self.GOOD, [], 1, 273 + 72)["state"], "warn")

    def test_unknown(self):
        self.assertEqual(C.disk_health({}, None, None, None)["state"], "info")

    def test_space(self):
        self.assertEqual(C.disk_space(475 * G, 448 * G)["state"], "ok")
        self.assertEqual(C.disk_space(475 * G, 60 * G)["state"], "warn")
        self.assertEqual(C.disk_space(475 * G, 20 * G)["state"], "bad")
        self.assertEqual(C.disk_space(475 * G, 448 * G)["detail"], "448 GB liberi su 475 GB")


class OtherChecksTest(unittest.TestCase):
    def test_updates(self):
        self.assertEqual(C.updates({"rpm": 0, "flatpak": 0, "offline": 0, "error": ""})["state"], "ok")
        u = C.updates({"rpm": 12, "flatpak": 3, "offline": 0, "error": ""})
        self.assertEqual((u["state"], u["detail"]), ("warn", "15 aggiornamenti da installare"))
        self.assertEqual(u["action"], "store")
        self.assertEqual(C.updates({"rpm": 0, "flatpak": 0, "offline": 0, "error": "rpm"})["state"], "info")
        self.assertEqual(C.updates({"rpm": 5, "flatpak": 0, "offline": 5, "error": ""})["detail"], "Pronti: si installano al riavvio")

    def test_snapshots(self):
        day = 86400
        self.assertEqual(C.snapshots(None, now=0)["state"], "warn")
        self.assertEqual(C.snapshots(1000, now=1000 + 2 * day)["state"], "ok")
        s = C.snapshots(1000, now=1000 + 20 * day)
        self.assertEqual((s["state"], s["detail"]), ("warn", "L'ultima è di 20 giorni fa"))

    def test_failed_services(self):
        self.assertEqual(C.services([], [])["state"], "ok")
        s = C.services(["foo.service"], ["bar.service"])
        self.assertEqual((s["state"], s["detail"]), ("bad", "Non partiti: foo, bar"))

    def test_mocha_services(self):
        ok = {"mochaglass-accent.path": "active", "mochaglass-lockscreen.path": "active",
              "mochaglass-daycycle.timer": "active", "mochaglass-accent-listen.service": "active"}
        self.assertEqual(C.mocha(ok)["state"], "ok")
        r = C.mocha(dict(ok, **{"mochaglass-accent.path": "failed"}))
        self.assertEqual(r["state"], "warn"); self.assertIn("accento", r["detail"])
        self.assertEqual(r["action"], "repair")

    def test_firewall_backup_boot(self):
        self.assertEqual(C.firewall("running")["state"], "ok")
        self.assertEqual(C.firewall("not running")["state"], "warn")
        self.assertEqual(C.backup({})["state"], "info")
        g = 86400
        self.assertEqual(C.backup({"disco": "x", "ultima": 100 * g}, 100 * g + 5)["state"], "ok")
        self.assertEqual(C.backup({"disco": "x", "ultima": 100 * g, "completa": False}, 100 * g + 5)["state"], "warn")
        self.assertEqual(C.backup({"disco": "x", "nome": "T7", "ultima": 70 * g}, 100 * g)["state"], "warn")
        self.assertEqual(C.boot(26.8)["state"], "ok")
        self.assertEqual(C.boot(70.0)["state"], "warn")

    def test_summary(self):
        items = [{"state": "ok"}, {"state": "warn"}, {"state": "info"}]
        self.assertEqual(C.summary(items), {"state": "warn", "ok": 1, "warn": 1, "bad": 0, "info": 1})
        self.assertEqual(C.summary([{"state": "ok"}, {"state": "bad"}])["state"], "bad")


class ChangesTest(unittest.TestCase):
    def test_first_run_has_no_changes(self):
        self.assertEqual(C.changes({}, {"kernel": "7.3.8", "plasma": "6.8.4"}), [])

    def test_big_changes(self):
        prev = {"kernel": "7.3.8", "plasma": "6.8.4", "fedora": "45"}
        cur = {"kernel": "7.4.1", "plasma": "6.9.0", "fedora": "45"}
        self.assertEqual(C.changes(prev, cur), ["Plasma 6.8.4 → 6.9.0", "Kernel 7.3.8 → 7.4.1"])

    def test_big_means_plasma_or_fedora(self):
        self.assertFalse(C.is_big(["Kernel 7.3.8 → 7.3.9"]))
        self.assertTrue(C.is_big(["Plasma 6.8.4 → 6.9.0"]))
        self.assertTrue(C.is_big(["Fedora 45 → 46"]))


class NotifySettingTest(unittest.TestCase):
    def setUp(self):
        import tempfile
        self.d = tempfile.mkdtemp()
        self.old = (C.CONFIG, C.STATE, C.versions, C.run_all, C.notify)
        C.CONFIG = os.path.join(self.d, "checkup.json")
        C.STATE = os.path.join(self.d, "state.json")
        C.versions = lambda: {"fedora": "46", "plasma": "6.9.0", "kernel": "7.4.0"}
        C.run_all = lambda: [{"state": "bad", "title": "Disco", "detail": "x"}]
        self.sent = []
        C.notify = lambda *a: self.sent.append(a)

    def tearDown(self):
        C.CONFIG, C.STATE, C.versions, C.run_all, C.notify = self.old
        import shutil
        shutil.rmtree(self.d, ignore_errors=True)

    def test_default_on(self):
        self.assertTrue(C.notify_enabled())
        C.login()
        self.assertEqual(len(self.sent), 1)

    def test_off_still_records_changes(self):
        C.set_notify(False)
        self.assertFalse(C.notify_enabled())
        C.save_state({"versions": {"fedora": "45", "plasma": "6.8.4", "kernel": "7.3.8"}})
        C.login()
        self.assertEqual(self.sent, [])
        self.assertIn("Fedora 45 → 46", C.load_state()["lastChanges"])


if __name__ == "__main__":
    unittest.main()
