import json, unittest
from mochastore import count as K
from tests.test_backends import PKCON, FLATPAK


class CountTest(unittest.TestCase):
    def fake(self, outputs):
        def run(cmd, env=None):
            for key, val in outputs.items():
                if key in cmd:
                    return val
            return (False, "")
        return run

    def test_counts(self):
        run = self.fake({"get-updates": (True, PKCON), "remote-ls": (True, FLATPAK),
                         "offline-get-prepared": (False, "No offline updates have been prepared")})
        self.assertEqual(K.counts(run), dict(rpm=3, flatpak=2, offline=0, error=""))

    def test_errors_reported(self):
        run = self.fake({"get-updates": (False, ""), "remote-ls": (True, ""),
                         "offline-get-prepared": (True, "kernel-7.3.9-300.fc45.x86_64\n")})
        self.assertEqual(K.counts(run), dict(rpm=0, flatpak=0, offline=1, error="rpm"))

    def test_main_prints_json(self):
        import io, contextlib
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            K.main(run=self.fake({}))
        self.assertEqual(set(json.loads(buf.getvalue())), {"rpm", "flatpak", "offline", "error"})


if __name__ == "__main__":
    unittest.main()
