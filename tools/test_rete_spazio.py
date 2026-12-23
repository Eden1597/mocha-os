"""Prove di «Chi usa la rete» e «Cosa occupa spazio»."""
import os
import shutil
import sys
import tempfile
_PROVE = tempfile.TemporaryDirectory(prefix="mocha-prove-"); tempfile.tempdir = _PROVE.name      # si svuota da sola alla fine
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools import rete as R, spazio as S  # noqa: E402

SS = '''ESTAB 0 0 192.168.1.7:33068 1.2.3.4:443 users:(("firefox",pid=10,fd=25)) cubic bytes_sent:603 bytes_acked:%d bytes_received:%d segs_out:7
ESTAB 0 0 127.0.0.1:5000 127.0.0.1:631 users:(("x",pid=11,fd=3)) cubic bytes_acked:9 bytes_received:9
ESTAB 0 0 [2001::1]:40 [2001::2]:443 cubic bytes_received:50
LISTEN 0 0 0.0.0.0:22 0.0.0.0:*
'''


class Rete(unittest.TestCase):
    def test_ss(self):
        a, b = R.leggi_ss(SS % (100, 1000)), R.leggi_ss(SS % (300, 5000))
        self.assertEqual(len(a), 2)
        v = R.somma(a, b, 2.0)
        self.assertEqual((v[10]["giu"], v[10]["su"], v[10]["comm"]), (2000.0, 100.0, "firefox"))
        self.assertEqual(v[0]["giu"], 0)
        self.assertEqual(R.somma({}, b, 1.0)[10]["giu"], 5000)       # connessione nata nel frattempo
        self.assertEqual(R.somma(b, a, 1.0)[10]["giu"], 1000)        # stessa porta riusata: niente numeri negativi

    def test_schede(self):
        rotte = "Iface Destination Gateway Flags RefCnt Use Metric Mask MTU\nwlan0 00000000 0101A8C0 0003 0 0 600 00000000 0\nwlan0 0001A8C0 0 1 0 0 600 0 0\nvirbr0 007AA8C0 0 1 0 0 0 0 0\n"
        dev = "Inter-| R\n face |b\n    lo: 5 0 0 0 0 0 0 0 5 0\n wlan0: 700 1 0 0 0 0 0 0 90 1 0\nvirbr0: 9 0 0 0 0 0 0 0 9 0\n"
        self.assertEqual(R.schede(rotte, dev), (700, 90))

    def test_frase(self):
        a = {"name": "Steam", "giu": 5e6, "su": 1e3}
        self.assertEqual(R.frase([a], 5e6, 1e3), "Steam sta scaricando")
        self.assertEqual(R.frase([], 10, 10), "La rete è tranquilla")
        self.assertIn("non so", R.frase([dict(a, altro=True)], 5e6, 1))

    def test_dal_vivo(self):
        c = R.Contatore()
        self.assertIsNone(c.leggi())
        self.assertIn("apps", c.leggi())


class Spazio(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.t, True)

    def f(self, p, mb):
        p = os.path.join(self.t, p)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as fh:
            fh.write(os.urandom(int(mb * 1e6)))
            os.fsync(fh.fileno())
        return p

    def test_albero(self):
        a = self.f("video/film.mkv", 6)
        self.f("video/serie/uno.mkv", 3)
        self.f("piccoli/x", 0.01)
        os.link(a, os.path.join(self.t, "video/doppio-nome.mkv"))
        os.symlink("/", os.path.join(self.t, "giro"))
        n = S.leggi(self.t)
        self.assertAlmostEqual(n["s"], 9.01e6, delta=0.2e6)           # il file con due nomi conta una volta
        v = S.trova(n, self.t, self.t + "/video/serie")
        self.assertEqual(v["f"][0][0], "uno.mkv")
        self.assertIsNone(S.trova(n, self.t, self.t + "/mai"))
        self.assertEqual([x["nome"] for x in S.voci(n)][0], "video")
        self.assertEqual(sum(x["peso"] for x in S.voci(n)), n["s"])

    def test_fermo(self):
        self.assertRaises(S.Fermato, S.leggi, self.t, fermo=lambda: True)

    def test_riquadri(self):
        pesi = [5, 60, 20, 10, 5, 0]
        r = S.riquadri(pesi, 800, 500)
        for p, (x, y, w, h) in zip(pesi, r):
            self.assertAlmostEqual(w * h, p / 100 * 400000, delta=1)
            self.assertTrue(x >= -.01 and y >= -.01 and x + w <= 800.01 and y + h <= 500.01)
        for i in range(5):
            for j in range(i):
                a, b = r[i], r[j]
                self.assertFalse(a[0] + .01 < b[0] + b[2] and b[0] + .01 < a[0] + a[2] and a[1] + .01 < b[1] + b[3] and b[1] + .01 < a[1] + a[3])
        self.assertEqual(S.riquadri([], 10, 10), [])


if __name__ == "__main__":
    unittest.main()
