import os, tempfile, unittest
_PROVE = tempfile.TemporaryDirectory(prefix="mocha-prove-"); tempfile.tempdir = _PROVE.name      # si svuota da sola alla fine
from unittest import mock
from PySide6.QtCore import QCoreApplication
from mochastore.backends import rpm as R
from mochastore.backend import Backend

app = QCoreApplication.instance() or QCoreApplication([])


def _unused_conf(text):
    d = tempfile.mkdtemp()
    p = os.path.join(d, "root")
    with open(p, "w") as fh:
        fh.write(text)
    return p


class SnapshotCmdTest(unittest.TestCase):
    def test_ready_asks_snapper(self):
        # il file di configurazione di snapper non e' leggibile dagli utenti: si chiede a snapper
        ok = lambda cmd: (0, '{"root": [{"number": 0}]}')
        denied = lambda cmd: (1, "No permissions.")
        missing = lambda cmd: (127, "")
        self.assertTrue(R.snapshots_ready(run=ok))
        self.assertFalse(R.snapshots_ready(run=denied))
        self.assertFalse(R.snapshots_ready(run=missing))

    def test_list_snapshots(self):
        out = """{"root": [{"number": 0, "description": "current", "date": "", "type": "single"},
          {"number": 1, "date": "2026-12-12 16:57:54", "description": "Mocha OS: configurazione iniziale",
           "type": "single", "userdata": {"important": "yes"}},
          {"number": 2, "date": "2026-12-12 17:10:00", "description": "dnf install x", "type": "pre"}]}"""
        snaps = R.list_snapshots(run=lambda cmd: (0, out))
        self.assertEqual([s["number"] for s in snaps], [2, 1])          # piu' recente prima, senza "current"
        self.assertEqual(snaps[1]["important"], True)
        self.assertEqual(R.list_snapshots(run=lambda cmd: (1, "")), [])

    def test_snapshot_cmd(self):
        c = R.snapshot_cmd("Mocha Store: prima dell'aggiornamento")
        self.assertEqual(c[:4], ["snapper", "-c", "root", "create"])
        self.assertIn("important=yes", c)
        self.assertEqual(c[-1], "Mocha Store: prima dell'aggiornamento")

    def test_offline_cmds(self):
        self.assertEqual(R.offline_download_cmd(), ["pkcon", "-y", "--plain", "update", "--only-download"])
        self.assertEqual(R.offline_trigger_cmd(), ["pkcon", "--plain", "offline-trigger"])
        self.assertEqual(R.offline_cancel_cmd(), ["pkcon", "--plain", "offline-cancel"])

    def test_parse_offline_prepared(self):
        self.assertEqual(R.parse_offline_prepared("Prepared updates:\nkernel-7.3.9-300.fc45.x86_64\nmesa-libGL-25.3.1-1.fc45.x86_64\n"), 2)
        self.assertEqual(R.parse_offline_prepared("No offline updates have been prepared"), 0)
        self.assertEqual(R.parse_offline_prepared(""), 0)


class SnapshotBackendTest(unittest.TestCase):
    def setUp(self):
        self.b = Backend(autoload=False, run_jobs=False)
        self.b._updates = [dict(name="mesa", kind="rpm"), dict(name="org.x", kind="flatpak")]

    def titles(self):
        return [(j.title, j.argv[:2]) for j in self.b._queue.jobs]

    def test_update_all_takes_snapshot_first(self):
        with mock.patch.object(R, "snapshots_ready", return_value=True):
            self.b.updateAll()
            self.assertTrue(self.b.snapshotsReady)
        argv = [j.argv[0] for j in self.b._queue.jobs]
        self.assertEqual(argv, ["flatpak", "snapper", "pkcon"])

    def test_update_all_without_snapper_still_updates(self):
        with mock.patch.object(R, "snapshots_ready", return_value=False):
            self.b.updateAll()
        self.assertEqual([j.argv[0] for j in self.b._queue.jobs], ["flatpak", "pkcon"])

    def test_update_on_reboot(self):
        with mock.patch.object(R, "snapshots_ready", return_value=True):
            self.b.updateOnReboot()
        jobs = self.b._queue.jobs
        self.assertEqual([j.argv[0] for j in jobs], ["flatpak", "pkcon", "snapper", "pkcon"])
        self.assertIn("--only-download", jobs[1].argv)
        self.assertEqual(jobs[3].argv[-1], "offline-trigger")
        self.assertEqual(self.b._job_keys[jobs[3]], "offline")


if __name__ == "__main__":
    unittest.main()


class PkconExitTest(unittest.TestCase):
    def test_exit_5_means_nothing_to_do(self):
        self.assertTrue(R.pkcon_ok(0))
        self.assertTrue(R.pkcon_ok(5))      # "There are no updates available"
        self.assertFalse(R.pkcon_ok(1))
        self.assertFalse(R.pkcon_ok(4))
