"""L'orecchio della dettatura con suoni inventati: niente microfono."""
import array, math, os, random, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import voce


def pezzo(voce_=0, ventola=0, rumore=0, guadagno=1.0, i=0, r=random.Random(1)):
    out = array.array("h")
    for n in range(1600):
        t = (i * 1600 + n) / 16000
        x = ventola * math.sin(2 * math.pi * 120 * t) + r.gauss(0, rumore) + voce_ * (math.sin(2 * math.pi * 500 * t) + math.sin(2 * math.pi * 1300 * t))
        out.append(int(max(-32768, min(32767, x * guadagno))))
    return out


class Prova(unittest.TestCase):
    def senti(self, voci, **k):
        o = voce.Orecchio(); return o, [o.senti(pezzo(v, i=i, **k))[1] for i, v in enumerate(voci)]

    def test_solo_ventola(self):
        self.assertFalse(any(self.senti([0] * 60, ventola=1500, rumore=60)[1]))

    def test_chi_parla_dopo(self):
        s = self.senti([0] * 10 + [1500] * 8 + [0] * 8, ventola=1500, rumore=60)[1]
        self.assertTrue(all(s[10:18])); self.assertFalse(any(s[20:]))

    def test_chi_parla_subito(self):
        # con pause fra le parole, come si parla davvero
        s = self.senti(([1500] * 4 + [0] * 2) * 4, ventola=1500, rumore=60)[1]
        self.assertGreater(sum(s), 8)

    def test_troppo_alto_e_muto(self):
        self.assertGreaterEqual(self.senti([1500] * 5, rumore=300, guadagno=60)[0].alti, 3)
        self.assertEqual(self.senti([1500] * 5, rumore=60)[0].alti, 0)
        self.assertEqual(self.senti([0] * 30)[0].muti, 30)

    def test_fine_premuto(self):
        self.assertTrue(self.senti([0] * 6 + [330] * 4, rumore=150)[0].qualcosa()); self.assertFalse(self.senti([0] * 20, rumore=60)[0].qualcosa())


if __name__ == "__main__":
    unittest.main()
