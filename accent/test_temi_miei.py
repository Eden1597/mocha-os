import json, os, subprocess, tempfile, types, unittest
import colorazioni as c, temi, temi_miei as m


def immagine(f, colore, misura="1920x1080"):
    subprocess.run(["magick", "-size", misura, "xc:" + colore, f], check=True)
    return f


class Base(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        d, self.vecchi = self.t.name, []
        for mod, nome, v in ((m, "CARTELLA", "miei"), (m, "BOZZE", "bozze"), (temi, "ANTEPRIME", "foto"), (temi, "IMMAGINI", "img"),
                             (temi, "STATO", "stato.json"), (temi, "COPPIA", "coppia.json")):
            self.addCleanup(setattr, mod, nome, getattr(mod, nome))
            setattr(mod, nome, os.path.join(d, v))
        self.addCleanup(setattr, m, "accento", m.accento)
        m.accento = lambda t, a, b: ["#112233", "#445566"]
        self.d = d

    def bozza(self, **k):
        return dict({"nome": "Prova", "sfondo": "Crema", "colore": "oceano", "forma": "goccia", "suoni": "onda"}, **k)


class Miei(Base):
    def test_salvare_ritrovare_modificare_eliminare(self):
        i = temi.salva(self.bozza())
        t = temi.temi()[0]
        self.assertEqual((t["id"], t["nome"], t["forma"], t["mio"]), (i, "Prova", "goccia", True))
        self.assertEqual(len(temi.temi()), len(temi.pronti()) + 1)
        self.assertEqual(temi.salva(self.bozza(id=i, nome="Prova bis", forma="arco")), i)
        self.assertEqual([(x["nome"], x["forma"]) for x in m.tutti()], [("Prova bis", "arco")])
        temi.elimina(i)
        self.assertEqual((m.tutti(), os.listdir(m.CARTELLA)), ([], []))

    def test_nomi(self):
        temi.salva(self.bozza())
        for n in ("", "   ", "prova", "MOCHA"):
            with self.assertRaises(ValueError):
                temi.salva(self.bozza(nome=n))

    def test_i_temi_pronti_non_si_toccano(self):
        for i in ("mocha", "../mocha", "mio-00000000", ""):
            with self.assertRaises(ValueError):
                temi.elimina(i)
        with self.assertRaises(ValueError):
            temi.salva(self.bozza(id="mocha"))

    def test_valori_sbagliati(self):
        for k in ({"forma": "x"}, {"colore": "x"}, {"suoni": "../x"}, {"fisso": "rosso"}, {"sfondo": "x"}, {"sfondo": "", "foto": "/nessuna.jpg"}):
            with self.assertRaises(ValueError):
                temi.salva(self.bozza(**k))

    def test_un_tema_rovinato_non_ferma_gli_altri(self):
        temi.salva(self.bozza())
        for n, testo in (("mio-aaaaaaaa", "{"), ("mio-bbbbbbbb", "[]"), ("mio-cccccccc", '{"nome":"x","sfondo":[]}'), ("altro", "{}")):
            os.makedirs(os.path.join(m.CARTELLA, n))
            with open(os.path.join(m.CARTELLA, n, "tema.json"), "w") as fh:
                fh.write(testo)
        self.assertEqual([t["nome"] for t in m.tutti()], ["Prova"])

    def test_foto(self):
        chiara = m.importa(immagine(self.d + "/a.png", "#e8d8c0"))
        scura = m.importa(immagine(self.d + "/b.png", "#101018", "800x600"))
        self.assertEqual((chiara["momento"], scura["momento"], chiara["avviso"]), ("giorno", "notte", ""))
        self.assertIn("800×600", scura["avviso"])
        i = temi.salva(self.bozza(sfondo="", foto=chiara["file"], momento="giorno", colore="originale"))
        casa = os.path.join(m.CARTELLA, i)
        for f in (chiara["file"], self.d + "/a.png"):     # la foto di partenza puo' sparire
            os.remove(f)
        t = m.tutti()[0]
        g, n = m.crea(t, "giorno", uscita=self.d + "/u"), m.crea(t, "notte", uscita=self.d + "/u")
        self.assertGreater(m.luce_media(g), .8)
        self.assertLess(m.luce_media(n), .5)
        self.assertNotEqual(g, t["foto"])                 # il desktop usa una copia: eliminando il tema non si svuota
        prima = m.revisione(t)
        temi.salva(dict(self.bozza(id=i, sfondo="", momento="giorno", colore="originale"), foto=t["foto"], altra=scura["file"]))
        t = m.tutti()[0]
        self.assertLess(m.luce_media(m.crea(t, "notte", uscita=self.d + "/u")), .3)
        self.assertNotEqual(prima, m.revisione(t))
        self.assertEqual(len([f for f in os.listdir(casa) if f.endswith(".jpg")]), 2)
        temi.salva(self.bozza(id=i))                      # torna a uno sfondo nostro: niente foto dimenticate
        self.assertEqual(os.listdir(casa), ["tema.json"])

    def test_una_foto_rovinata_non_ferma_le_miniature(self):
        f = m.importa(immagine(self.d + "/a.png", "#e8d8c0"))["file"]
        temi.salva(self.bozza(sfondo="", foto=f, momento="giorno"))
        t = m.tutti()[0]
        with open(t["foto"], "w") as fh:
            fh.write("rotta")
        self.assertEqual(temi._miniatura((t, "notte"))["file"], "")

    def test_foto_che_non_e_una_foto(self):
        with open(self.d + "/x.jpg", "w") as fh:
            fh.write("ciao")
        with self.assertRaises(ValueError):
            m.importa(self.d + "/x.jpg")

    def test_una_foto_non_si_stira_su_due_monitor(self):
        due = {0: "esteso", 1: "esteso"}
        a, b = immagine(self.d + "/a.jpg", "gray"), immagine(self.d + "/b.jpg", "gray", "3840x1080")
        self.assertEqual(m.formati({"foto": a, "altra": ""}, due), {0: "normale", 1: "normale"})
        self.assertEqual(m.formati({"foto": b, "altra": ""}, due), due)
        self.assertEqual(m.formati({"foto": b, "altra": a}, due), {0: "normale", 1: "normale"})
        self.assertEqual(m.formati({"foto": ""}, due), due)

    def test_niente_salti_di_colore(self):
        passo = lambda h, **k: c._rgb_lin(*m.trasforma(.6, .12, h, **k))
        for k in ({"verso": "notte"}, {"verso": "giorno"}, {"tinta": 250, "dominante": 40}, {"tinta": 12, "dominante": 200, "verso": "notte"}):
            for h in range(0, 360, 2):
                self.assertLess(max(abs(x - y) for x, y in zip(passo(h, **k), passo(h + 2, **k))), .04, (k, h))


class Applicare(Base):
    """Il giro completo di temi.applica con un Plasma finto: niente tocca il desktop."""

    def setUp(self):
        super().setUp()
        self.schermi = [{"id": i, "x": i * 2560, "y": 0, "w": 2560, "h": 1440, "image": "/mio.jpg"} for i in (0, 1)]
        self.visti = []

        def cambia(scena, sfondi, schermi, salva, valori, suoni, lucchetto, colore="", icone=None):
            salva()
            for s in self.schermi:
                s["image"] = sfondi.get(str(s["id"]), s["image"])
            self.visti.append((dict(sfondi), valori(), suoni, colore))
        import contextlib
        veri = temi._walls()
        finti = types.SimpleNamespace(screens=lambda: [dict(s) for s in self.schermi], make_span=veri.make_span, SPAN_DIR=self.d + "/span")
        ora = {"accent.mode": "auto", "accent.color": "#80d7f0", "icone.adatta": "mancanti", "icone.forma": "squircle", "icone.raggio": 24}
        for nome, v in (("_walls", lambda: finti), ("_cambia", cambia), ("_scalda", lambda v: None), ("Scena", lambda t: types.SimpleNamespace(close=lambda: None)),
                        ("_accento_libero", lambda: contextlib.nullcontext()), ("_colore_in_arrivo", lambda s: "#abcdef"), ("_vetro", lambda p: {}),
                        ("_valori", lambda quali=temi.VALORI: {k: ora[k] for k in quali if k in ora}),
                        ("_ricorda", lambda a: {"sfondi": a, "valori": {"accent.mode": "auto"}, "suoni": "", "rotazione": False}),
                        ("prepara", lambda t, s, d=None: ({x: y for x, y, _ in map(temi._prepara, [(t, q, s, temi.IMMAGINI) for q in temi.MOMENTI])}, {"giorno": 0, "notte": 0}))):
            self.addCleanup(setattr, temi, nome, getattr(temi, nome))
            setattr(temi, nome, v)

    def test_applica_accento_scelto_e_poi_un_tema_pronto(self):
        f = m.importa(immagine(self.d + "/a.png", "#e8d8c0"))["file"]
        i = temi.salva(self.bozza(sfondo="", foto=f, momento="giorno", fisso="#202060"))
        temi.applica(i, lambda x: None)
        sfondi, valori, suoni, colore = self.visti[-1]
        self.assertEqual((valori["accent.mode"], valori["accent.color"], valori["icone.forma"], suoni), ("fixed", "#202060", "goccia", "mochaglass-onda"))
        self.assertEqual(colore, m.leggibile("#202060"))
        self.assertTrue(all(map(os.path.isfile, sfondi.values())))
        self.assertEqual(temi.leggi()["prima"]["valori"]["accent.color"], "#80d7f0")      # «Torna a com'era» lo rimette
        with self.assertRaises(ValueError):
            temi.elimina(i)                               # in uso
        temi.salva(self.bozza(id=i, sfondo="", foto=m.tutti()[0]["foto"], momento="notte"))
        self.assertTrue(all(map(os.path.isfile, sfondi.values())))      # modificato: il desktop ha ancora le sue immagini
        temi.applica(i, lambda x: None)
        self.assertEqual(self.visti[-1][1]["accent.mode"], "auto")
        self.assertEqual(os.listdir(os.path.join(temi.IMMAGINI, i)), [m.revisione(m.tutti()[0])])
        self.schermi[0]["image"] = "/mio.jpg"             # sfondo cambiato a mano su un monitor solo: l'altro lo mostra ancora
        with self.assertRaises(ValueError):
            temi.elimina(i)
        temi.applica("mocha", lambda x: None)
        self.assertEqual(self.visti[-1][1]["accent.mode"], "auto")
        temi.elimina(i)
        self.assertFalse(os.path.exists(os.path.join(temi.IMMAGINI, i)))
        self.assertEqual(temi.leggi()["tema"], "mocha")

    def test_due_preparazioni_insieme(self):
        """Applica e scorta sullo stesso tema nuovo: chi finisce dopo non deve togliere le immagini a chi ha finito prima."""
        foto = m.importa(immagine(self.d + "/larga.png", "#e8d8c0", "3000x900"))["file"]
        for mod, k in ((c, {}), (m, dict(sfondo="", foto=foto, momento="giorno"))):
            i = temi.salva(self.bozza(nome="Prova %d" % len(k), **k))
            t = next(x for x in temi.temi() if x["id"] == i)
            vera, prime = mod._tabella if mod is m else mod.tabella, []

            def insieme(*a):
                if not prime:
                    prime.append(None)
                    prime[0] = temi._prepara((t, "notte", self.schermi, temi.IMMAGINI))[1]
                return vera(*a)
            nome = "_tabella" if mod is m else "tabella"
            setattr(mod, nome, insieme)
            try:
                dopo = temi._prepara((t, "notte", self.schermi, temi.IMMAGINI))[1]
            finally:
                setattr(mod, nome, vera)
            self.assertEqual(prime[0], dopo)
            self.assertTrue(all(map(os.path.isfile, dopo.values())))

    def test_immagini_sparite_si_rifanno(self):
        for nome, v in (("_giornata", lambda: (None, {"enabled": True}, "notte")), ("_barra", lambda p: None)):
            self.addCleanup(setattr, temi, nome, getattr(temi, nome))
            setattr(temi, nome, v)
        messi = []
        temi._walls().apply = lambda modo, sfondi, schermi: messi.append(sfondi)
        temi.applica(temi.salva(self.bozza()), lambda x: None)
        self.assertFalse(temi.aggiorna())                 # tutto a posto: non si tocca niente
        for f in temi.leggi()["sfondi"]["notte"].values():
            os.remove(f)
        self.assertTrue(temi.aggiorna())
        self.assertTrue(all(map(os.path.isfile, messi[-1].values())))
        self.assertFalse(temi.aggiorna())

    def test_torna_a_com_era_anche_senza_le_copie(self):
        self.addCleanup(setattr, temi, "PRIMA", temi.PRIMA)
        temi.PRIMA = self.d + "/span/prima"
        os.makedirs(self.d + "/span")
        with open(self.d + "/span/span-x-0.jpg", "w") as fh:
            fh.write("x")
        detto = []
        for prima, atteso, frase in ((self.d + "/span/prima/span-x-0.jpg", self.d + "/span/span-x-0.jpg", "del tema"), ("/sparito.jpg", None, "non c'è più")):
            temi.applica("mocha", lambda x: None)
            st = temi.leggi()
            st["prima"]["sfondi"] = {"0": prima}
            temi.scrivi(st)
            self.assertTrue(temi.togli(detto.append))
            self.assertEqual(self.visti[-1][0], {"0": atteso} if atteso else {})
            self.assertIn(frase, detto[-1])


if __name__ == "__main__":
    unittest.main()
