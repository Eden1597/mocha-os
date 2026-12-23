import json, math, os, unittest
import colorazioni as c, forme, temi

QUI = os.path.dirname(os.path.abspath(__file__))


class Temi(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(QUI, "temi.json")) as fh:
            self.d = json.load(fh)

    def test_ogni_tema_usa_cose_che_esistono(self):
        ids = [t["id"] for t in self.d["temi"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertIn(self.d["predefinito"], ids)
        for t in self.d["temi"]:
            self.assertIn(t["forma"], forme.FORME)
            self.assertIn(t["colore"], c.COLORI)
            self.assertIn(t["sfondo"], c.LUCI)            # solo immagini che sanno passare dal giorno alla notte
            for f in c.FORMATI:
                self.assertTrue(c.sorgente(t["sfondo"], f), (t["id"], f))


class Forme(unittest.TestCase):
    def test_stanno_nel_quadrato_e_lo_toccano(self):
        for n in forme.FORME:
            v = forme.raggi(n)
            self.assertEqual(len(v), forme.PUNTI)
            m = max(max(abs(x - 50), abs(y - 50)) for x, y in forme.punti(v, 100, 0))
            self.assertAlmostEqual(m, 50, places=5, msg=n)
            self.assertGreater(min(v), 0.5, n)

    def test_il_passaggio_parte_e_arriva_giusto(self):
        a, b = forme.raggi("squircle"), forme.raggi("goccia")
        self.assertEqual(forme.mezza(a, b, 0), a)
        self.assertTrue(all(math.isclose(p, q) for p, q in zip(forme.mezza(a, b, 1), b)))


class Colori(unittest.TestCase):
    def test_andata_e_ritorno(self):
        for rgb in ((0, 0, 0), (1, 1, 1), (.94, .68, .5), (.1, .3, .8)):
            for x, y in zip(rgb, c.in_rgb(*c.in_oklch(*rgb))):
                self.assertAlmostEqual(x, y, places=2)

    def test_cambia_la_tinta_non_la_luce(self):
        L, C, h = c.trasforma(.7, .1, 60, 60, 250)
        self.assertEqual((L, round(h)), (.7, 250))

    def test_la_notte_e_piu_scura_ma_la_luna_resta_accesa(self):
        _, curva, extra = c.LUCI["Colline al tramonto"]
        n = lambda L: c.trasforma(L, .02, 60, 60, None, 1, curva, extra["astro"], True)[0]
        self.assertLess(n(.8), .45)
        self.assertGreater(n(1.0), .9)

    def test_ogni_sfondo_ha_le_due_luci(self):
        for nome, (momento, curva, _) in c.LUCI.items():
            self.assertEqual((curva[0][0], momento in ("giorno", "notte")), (0, True), nome)
            self.assertEqual([p[0] for p in curva], sorted(p[0] for p in curva), nome)
            media = sum(c._curva(i / 100, curva) for i in range(20, 90)) / 70
            (self.assertLess if momento == "giorno" else self.assertGreater)(media, .54, nome)


def monitor(i, x, y, w, h):
    return {"id": i, "x": x, "y": y, "w": w, "h": h, "image": ""}


class Motore(unittest.TestCase):
    def test_momento(self):
        acceso = {"enabled": True}
        self.assertEqual([temi.momento(acceso, f) for f in ("alba", "giorno", "tramonto", "notte")], ["giorno"] * 3 + ["notte"])
        self.assertEqual(temi.momento({"enabled": False, "glass": "chiaro"}, "notte"), "giorno")
        self.assertEqual(temi.momento({"enabled": False}, "giorno"), "notte")

    def test_formato_per_schermo(self):
        self.assertEqual(temi.formati([monitor(0, 0, 0, 2560, 1440)]), {0: "normale"})
        self.assertEqual(temi.formati([monitor(0, 0, 0, 2560, 1440), monitor(1, 2560, 0, 2560, 1440)]), {0: "esteso", 1: "esteso"})
        self.assertEqual(temi.formati([monitor(0, 0, 0, 1920, 1080), monitor(1, 1920, 0, 1080, 1920)]), {0: "normale", 1: "verticale"})

    def test_sfondo_scelto_a_mano(self):
        st = {"momento": "notte", "sfondi": {"giorno": {"0": "/g.jpg"}, "notte": {"0": "/n.jpg"}}}
        self.assertFalse(temi.cambiato_a_mano(st, {"0": "/n.jpg"}))
        self.assertFalse(temi.cambiato_a_mano(st, {"0": "/n.jpg", "1": "/altro.jpg"}))    # monitor nuovo
        self.assertTrue(temi.cambiato_a_mano(st, {"0": "/mio.jpg"}))

    def test_lo_sfondo_di_prima_non_si_perde(self):
        import tempfile, types
        with tempfile.TemporaryDirectory() as d:
            span = os.path.join(d, "span"); os.makedirs(span)
            f = os.path.join(span, "span-x-0.jpg"); open(f, "w").write("mio")
            vecchi = temi.PRIMA, temi._walls
            temi.PRIMA, temi._walls = os.path.join(span, "prima"), lambda: types.SimpleNamespace(SPAN_DIR=span)
            try:
                a = temi._copia_sfondi({"0": f, "1": "/altro.png"})
                os.remove(f)                              # walls.py butta i pezzi vecchi
                b = temi._copia_sfondi(a)                 # secondo tema, dopo «togli»
            finally:
                temi.PRIMA, temi._walls = vecchi
            self.assertEqual(a, b)
            self.assertEqual((open(b["0"]).read(), b["1"]), ("mio", "/altro.png"))

    def test_una_scelta_a_mano_ferma_la_coppia(self):
        c = {"momento": "notte", "sfondi": {"giorno": {"0": "/g"}, "notte": {"0": "/n"}}}
        self.assertFalse(temi.cambiato_a_mano(c, {"0": "/n"}))
        self.assertFalse(temi.cambiato_a_mano(c, {"0": "/g"}))
        self.assertTrue(temi.cambiato_a_mano(c, {"0": "/altro"}))

    def test_nome_dei_suoni(self):
        self.assertEqual([temi.tema_suoni("vetro"), temi.tema_suoni("legno"), temi.tema_suoni("legno", True)],
                         ["mochaglass", "mochaglass-legno", "mochaglass-legno-notte"])


if __name__ == "__main__":
    unittest.main()
