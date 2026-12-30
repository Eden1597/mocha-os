import json, os, tempfile, unittest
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
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(buf):
            K.main(run=self.fake({}), file=os.path.join(d, "c"))
        self.assertEqual(set(json.loads(buf.getvalue())), {"rpm", "flatpak", "offline", "error"})

    def test_si_ricorda(self):
        with tempfile.TemporaryDirectory() as d:
            spia, f, giri, ora = os.path.join(d, "db"), os.path.join(d, "c"), [], [1000.0]
            open(spia, "w").close()
            buono = self.fake({"get-updates": (True, PKCON), "remote-ls": (True, FLATPAK)})

            def run(cmd, env=None):
                giri.append(cmd)
                return buono(cmd, env)

            def chiedi(**k):
                n = len(giri)
                r = K.ricordati(k.pop("run", run), file=f, spie=(spia,), ora=lambda: ora[0], **k)
                return r["rpm"], len(giri) > n
            self.assertEqual(chiedi(), (3, True))
            self.assertEqual(chiedi(), (3, False))                  # ricordato
            self.assertEqual(chiedi(subito=True), (3, True))        # «Controlla ora»
            os.utime(spia, (5, 5))
            self.assertEqual(chiedi(), (3, True))                   # installato o tolto qualcosa
            ora[0] += K.DURA + 1
            self.assertEqual(chiedi(), (3, True))                   # troppo vecchio
            ora[0] += K.DURA + 1
            K.ricordati(self.fake({}), file=f, spie=(spia,), ora=lambda: ora[0])
            self.assertEqual(chiedi(), (3, True))                   # un errore non si ricorda


if __name__ == "__main__":
    unittest.main()
