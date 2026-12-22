import unittest
from PySide6.QtCore import QCoreApplication
from mochastore import catalog as C
from mochastore.backend import Backend, CATEGORIES
from tests.test_catalog import VLC_FH, VLC_FED, KRITA, comp

app = QCoreApplication.instance() or QCoreApplication([])


def backend():
    b = Backend(autoload=False, run_jobs=False)  # nessun processo reale nei test
    b.set_apps(C.merge([VLC_FH, VLC_FED, KRITA,
                        comp("org.game.x", "Xonotic", "flatpak", "flatpak",
                             ref="app/org.game.x/x86_64/stable", cats=("Game",))]))
    return b


class BackendTest(unittest.TestCase):
    def test_search_dicts(self):
        res = backend().search("vlc")
        self.assertEqual(len(res), 1)
        self.assertEqual(set(res[0]) >= {"key", "name", "summary", "icon", "sources", "installed"}, True)
        self.assertEqual(res[0]["sources"], ["flathub", "fedora"])

    def test_by_category(self):
        b = backend()
        self.assertEqual([a["name"] for a in b.byCategory("games")], ["Xonotic"])
        self.assertEqual([a["name"] for a in b.byCategory("graphics")], ["Krita"])
        self.assertEqual(b.byCategory("nope"), [])
        self.assertIn("games", [c["key"] for c in CATEGORIES])

    def test_app_detail(self):
        d = backend().app("org.videolan.vlc")
        self.assertEqual(d["recommended"], "flathub")
        self.assertEqual([o["source"] for o in d["offers"]], ["flathub", "fedora"])
        self.assertEqual(backend().app("missing"), {})

    def test_install_submits_job(self):
        b = backend()
        b.install("org.videolan.vlc", "fedora")
        self.assertEqual(b._queue.jobs[-1].argv, ["pkcon", "-y", "--plain", "install", "vlc"])
        b._queue.cancel(b._queue.jobs[-1])
        b.install("missing", "fedora")
        b.install("org.videolan.vlc", "snap")
        self.assertEqual(len(b._queue.jobs), 1)

    def test_add_copr_validation(self):
        b = backend()
        self.assertFalse(b.addCopr("bad name;"))
        self.assertTrue(b.addCopr("owner/proj"))
        job = b._queue.jobs[-1]
        self.assertEqual(job.argv[-1], "owner/proj")
        b._queue.cancel(job)


class ReviewFixesBackendTest(unittest.TestCase):
    def test_updates_failure_is_reported(self):
        b = backend()
        b._set_updates_result([], ["pkcon"])
        self.assertTrue(b.updatesError)
        b._set_updates_result([], [])
        self.assertEqual(b.updatesError, "")

    def test_flathub_missing_notice(self):
        b = Backend(autoload=False, run_jobs=False)
        b.set_apps(C.merge([VLC_FED, KRITA]))
        self.assertTrue(b.flathubMissing)
        self.assertFalse(backend().flathubMissing)

if __name__ == "__main__":
    unittest.main()
