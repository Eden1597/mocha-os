import os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools import rename as R


class T(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.d = self.t.name
    def tearDown(self):
        os.chmod(self.d, 0o700); self.t.cleanup()
    def crea(self, *nomi):
        out = []
        for n in nomi:
            p = os.path.join(self.d, n); open(p, "w").write(n); out.append(p)
        return out
    def leggi(self):
        return {n: open(os.path.join(self.d, n)).read() for n in os.listdir(self.d)}

    def test_barra_nel_nome(self):
        ps = self.crea("a.txt", "b.txt")
        self.assertEqual(R.esegui(R.plan(ps, "numera", "Mare 12/8")), 2)
        self.assertEqual(self.leggi(), {"Mare 12-8 01.txt": "a.txt", "Mare 12-8 02.txt": "b.txt"})
    def test_rinumerare_i_gia_numerati(self):
        ps = self.crea("File 01.txt", "File 02.txt", "File 03.txt")
        self.assertEqual(R.esegui(R.plan(ps, "numera", "File", 2)), 3)
        self.assertEqual(self.leggi(), {"File 02.txt": "File 01.txt", "File 03.txt": "File 02.txt", "File 04.txt": "File 03.txt"})
    def test_non_copre_un_file_non_scelto(self):
        self.crea("File 01.txt"); ps = self.crea("x.txt")
        R.esegui(R.plan(ps, "numera"))
        self.assertEqual(self.leggi(), {"File 01.txt": "File 01.txt", "File 01 (2).txt": "x.txt"})
    def test_chi_tiene_il_nome_non_viene_coperto(self):
        ps = self.crea("b.txt", "a.txt")
        R.esegui(R.plan(ps, "sostituisci", find="b", repl="a"))
        self.assertEqual(self.leggi(), {"a.txt": "a.txt", "a (2).txt": "b.txt"})
    def test_nome_vuoto_o_lungo(self):
        ps = self.crea("abc.jpg")
        self.assertEqual(R.plan(ps, "sostituisci", find="abc", repl="")[0][1], "abc.jpg")
        self.assertLessEqual(len(R.plan(ps, "numera", "è" * 300)[0][1].encode()), 255)
    def test_se_fallisce_torna_tutto(self):
        ps = self.crea("a.txt", "b.txt"); pl = R.plan(ps, "numera")
        self.crea("File 02.txt")                       # comparso nel frattempo
        self.assertEqual(R.esegui(pl), -1)
        self.assertEqual(self.leggi(), {"a.txt": "a.txt", "b.txt": "b.txt", "File 02.txt": "File 02.txt"})
    def test_cartella_protetta(self):
        ps = self.crea("a.txt"); os.chmod(self.d, 0o500)
        self.assertEqual(R.esegui(R.plan(ps, "numera")), -1)
        self.assertEqual(list(self.leggi()), ["a.txt"])


if __name__ == "__main__":
    unittest.main()
