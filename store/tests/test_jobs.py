import os
import tempfile
import unittest
from unittest import mock
from PySide6.QtCore import QCoreApplication, QEventLoop, QTimer
from mochastore import jobs as J

app = QCoreApplication.instance() or QCoreApplication([])


def wait(cond, ms=5000):
    loop = QEventLoop()
    t = QTimer(); t.setInterval(20)
    t.timeout.connect(lambda: cond() and loop.quit()); t.start()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()
    t.stop()


class ParseTest(unittest.TestCase):
    def test_progress(self):
        self.assertEqual(J.parse_progress("Installing 2/3… 45%"), 45)
        self.assertEqual(J.parse_progress("Percentage:\t70"), 70)
        self.assertEqual(J.parse_progress("Percentage: 101"), None)
        self.assertIsNone(J.parse_progress("Resolving dependencies"))

    def test_classify(self):
        self.assertEqual(J.classify_failure(126, ""), "cancelled")
        self.assertEqual(J.classify_failure(127, ""), "cancelled")
        self.assertEqual(J.classify_failure(1, "error: Not authorized"), "cancelled")
        self.assertEqual(J.classify_failure(1, "Request dismissed"), "cancelled")
        self.assertEqual(J.classify_failure(1, "error: Timeout was reached"), "network")
        self.assertEqual(J.classify_failure(1, "Could not resolve host"), "network")
        self.assertEqual(J.classify_failure(1, "Impossibile scaricare i pacchetti"), "network")
        self.assertEqual(J.classify_failure(1, "Failed to download metadata"), "network")
        self.assertEqual(J.classify_failure(1, "Errore: <urlopen error [Errno -2] Name or service not known>"), "network")
        self.assertEqual(J.classify_failure(1, "boom"), "error")


class QueueTest(unittest.TestCase):
    def test_success(self):
        q = J.JobQueue()
        job = q.submit("t", ["sh", "-c", "echo 10%; echo 60%; exit 0"], "rpm")
        wait(lambda: job.state == "done")
        self.assertEqual(job.state, "done")
        self.assertEqual(job.progress, 100)

    def test_network_failure(self):
        q = J.JobQueue()
        job = q.submit("t", ["sh", "-c", "echo 'error: Timeout was reached' >&2; exit 1"], "flatpak")
        wait(lambda: job.state == "failed")
        self.assertEqual(job.state, "failed")
        self.assertIn("connessione", job.message)

    def test_cancelled_by_polkit(self):
        q = J.JobQueue()
        job = q.submit("t", ["sh", "-c", "exit 126"], "rpm")
        wait(lambda: job.state == "cancelled")
        self.assertEqual(job.state, "cancelled")

    def test_same_kind_sequential(self):
        q = J.JobQueue()
        a = q.submit("a", ["sh", "-c", "sleep 0.3"], "rpm")
        b = q.submit("b", ["sh", "-c", "true"], "rpm")
        wait(lambda: a.state == "running")
        self.assertEqual(b.state, "queued")
        wait(lambda: b.state == "done")
        self.assertEqual((a.state, b.state), ("done", "done"))

    def test_cancel_and_retry(self):
        q = J.JobQueue()
        a = q.submit("a", ["sh", "-c", "sleep 5"], "file")
        wait(lambda: a.state == "running")
        q.cancel(a)
        wait(lambda: a.state == "cancelled")
        self.assertEqual(a.state, "cancelled")
        q.retry(a)
        wait(lambda: a.state == "running")
        self.assertEqual(a.state, "running")
        q.cancel(a)
        wait(lambda: a.state == "cancelled")

    def test_runs_in_store_root(self):
        q = J.JobQueue()
        job = q.submit("t", ["sh", "-c", "test -d mochastore"], "file")
        wait(lambda: not job.active)
        self.assertEqual(job.state, "done")

    def test_missing_program(self):
        q = J.JobQueue()
        job = q.submit("t", ["/nonexistent/prog"], "rpm")
        wait(lambda: job.state == "failed")
        self.assertEqual(job.state, "failed")

    def test_network_warning_while_running(self):
        q = J.JobQueue()
        got = []
        q.networkWarning.connect(got.append)
        a = q.submit("a", ["sh", "-c", "sleep 0.5"], "rpm")
        wait(lambda: a.state == "running")
        q.on_connection_changed()
        self.assertEqual(len(got), 1)
        wait(lambda: a.state == "done")
        q.on_connection_changed()
        self.assertEqual(len(got), 1)


class ReviewFixesJobsTest(unittest.TestCase):
    def test_flatpak_polkit_cancel(self):
        self.assertEqual(J.classify_failure(1, "error: Flatpak system operation Deploy not allowed for user"), "cancelled")

    def test_cancel_ignored_when_process_succeeds(self):
        q = J.JobQueue()
        a = q.submit("a", ["sh", "-c", "trap '' TERM; sleep 0.4; exit 0"], "rpm")
        wait(lambda: a.state == "running")
        q.cancel(a)
        wait(lambda: not a.active)
        self.assertEqual(a.state, "done")

    def test_pkexec_not_cancellable_while_running(self):
        job = J.Job("t", ["pkexec", "dnf5", "x"], "rpm")
        self.assertFalse(job.cancellable)
        self.assertTrue(J.Job("t", ["pkcon", "update"], "rpm").cancellable)

if __name__ == "__main__":
    unittest.main()


class LockTest(unittest.TestCase):
    """pkcon finto: ogni avvio consuma una riga del copione (codice di uscita)."""
    LOCK = 'Errore irreversibile: Failed to acquire system repo lock for reading, lock located at "/var/lib/dnf/system-repo.lock"'

    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.addCleanup(self.d.cleanup)
        f = os.path.join(self.d.name, "pkcon")
        with open(f, "w") as h:
            h.write("#!/bin/sh\necho x >> %s/avvii\nn=$(wc -l < %s/avvii)\n"
                    "c=$(sed -n ${n}p %s/copione)\n[ \"$c\" = 1 ] && echo '%s'\nexit $c\n"
                    % (self.d.name, self.d.name, self.d.name, self.LOCK))
        os.chmod(f, 0o755)
        p = mock.patch.dict(os.environ, PATH=self.d.name + ":" + os.environ["PATH"])
        p.start(); self.addCleanup(p.stop)
        self.q = J.JobQueue()
        self.q.LOCK_WAIT_MS = 150

    def script(self, *codes):
        with open(os.path.join(self.d.name, "copione"), "w") as h:
            h.write("".join("%d\n" % c for c in codes))

    def runs(self):
        with open(os.path.join(self.d.name, "avvii")) as h:
            return len(h.readlines())

    def test_lock_after_success_becomes_done(self):
        self.script(1, 5)
        job = self.q.submit("t", ["pkcon", "-y", "--plain", "update"], "rpm")
        wait(lambda: job.holding)
        self.assertEqual((job.state, job.message), ("queued", J.LOCK_MESSAGE))
        wait(lambda: not job.active)
        self.assertEqual((job.state, self.runs()), ("done", 2))

    def test_lock_gives_up(self):
        self.script(*[1] * 9)
        job = self.q.submit("t", ["pkcon", "-y", "--plain", "update"], "rpm")
        wait(lambda: not job.active)
        self.assertEqual((job.state, self.runs()), ("failed", 1 + self.q.LOCK_MAX))

    def test_cancel_while_holding(self):
        self.script(1, 0)
        job = self.q.submit("t", ["pkcon", "-y", "--plain", "update"], "rpm")
        wait(lambda: job.holding)
        self.q.cancel(job)
        wait(lambda: False, 400)
        self.assertEqual((job.state, self.runs()), ("cancelled", 1))

    def test_next_job_waits_for_held_one(self):
        self.script(1, 0)
        a = self.q.submit("a", ["pkcon", "-y", "--plain", "update"], "rpm")
        wait(lambda: a.holding)
        b = self.q.submit("b", ["sh", "-c", "true"], "rpm")
        self.assertEqual((a.state, b.state), ("queued", "queued"))
        wait(lambda: not b.active)
        self.assertEqual((a.state, b.state), ("done", "done"))

    def test_other_errors_and_install_do_not_retry(self):
        self.script(4)
        a = self.q.submit("a", ["pkcon", "-y", "--plain", "update"], "rpm")
        wait(lambda: not a.active)
        self.assertEqual((a.state, self.runs()), ("failed", 1))
        self.script(4, 1)
        b = self.q.submit("b", ["pkcon", "-y", "--plain", "install", "vlc"], "rpm")
        wait(lambda: not b.active)
        self.assertEqual((b.state, self.runs()), ("failed", 2))
