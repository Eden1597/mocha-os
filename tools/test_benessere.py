"""Prove di «Acqua e pause»: tempi, orari, pause vere, rimandi. Tutto con un orologio finto."""
import datetime
import os
import sys
import tempfile
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools import benessere as b  # noqa: E402


def alle(h, m=0, g=23):
    return datetime.datetime(2026, 12, g, h, m).timestamp()


def conf(**k):
    c = b.pulita({})
    for t in ("acqua", "pausa"):
        c[t].update(k.get(t, {}))
    return c


ACQUA = {"acqua": {"attivo": True}}
PAUSA = {"pausa": {"attivo": True}}


def cammina(m, da, minuti, **k):
    """Fa passare i minuti a passi veri; torna gli avvisi mostrati [(minuto, tipo)]."""
    out, k = [], dict({"al_pc": True}, **k)
    for i in range(1, minuti * 60 // b.PASSO + 1):
        ora = da + i * b.PASSO
        lontano = i * b.PASSO if not k["al_pc"] and not k.get("guarda") else 0
        m.passo(ora, k["al_pc"], lontano, k.get("guarda", False))
        t = m.tocca(ora)
        if t and k["al_pc"]:
            m.mostrato(t, ora)
            out.append((i * b.PASSO // 60, t))
    return out


class Benessere(unittest.TestCase):
    def test_spento_finche_non_si_accende(self):
        m = b.Motore({}, {}, alle(9))
        self.assertEqual(cammina(m, alle(9), 600), [])
        self.assertEqual(m.breve(alle(9)), "Spenti")

    def test_otto_bicchieri_in_dodici_ore(self):
        m = b.Motore(conf(**ACQUA), {}, alle(9))
        avvisi = cammina(m, alle(9), 720)
        self.assertEqual([a[0] for a in avvisi], [90, 180, 270, 360, 450, 540, 630])     # l'ottavo cade alle 21, fuori orario

    def test_acqua_di_notte_no_e_al_mattino_non_subito(self):
        m = b.Motore(conf(**ACQUA), {"acqua_da": alle(20, g=22), "salvato": alle(23, g=22)}, alle(2))
        self.assertIsNone(m.manca("acqua", alle(2)))
        self.assertEqual(m.frase("acqua", alle(2)), "Riprende alle 9")
        self.assertEqual(m.manca("acqua", alle(9)), 90 * 60)

    def test_pausa_dopo_un_ora_di_uso_vero(self):
        m = b.Motore(conf(**PAUSA), {}, alle(9))
        self.assertEqual(cammina(m, alle(9), 60), [(60, "pausa")])

    def test_ignorata_torna_dopo_mezz_ora(self):
        m = b.Motore(conf(**PAUSA), {}, alle(9))
        self.assertEqual([a[0] for a in cammina(m, alle(9), 125)], [60, 90, 120])

    def test_alzarsi_vale_come_pausa(self):
        m = b.Motore(conf(**PAUSA), {}, alle(9))
        cammina(m, alle(9), 50)
        cammina(m, alle(9, 50), 6, al_pc=False)
        self.assertEqual((m.usati, m.pause), (0, 1))
        self.assertEqual(cammina(m, alle(9, 56), 59), [])

    def test_assenza_breve_non_azzera(self):
        m = b.Motore(conf(**PAUSA), {}, alle(9))
        cammina(m, alle(9), 50)
        cammina(m, alle(9, 50), 3, al_pc=False)
        self.assertEqual(m.usati, 50 * 60)

    def test_film_non_conta_e_non_azzera(self):
        m = b.Motore(conf(**PAUSA), {}, alle(9))
        cammina(m, alle(9), 50)
        cammina(m, alle(9, 50), 90, al_pc=False, guarda=True)
        self.assertEqual((m.usati, m.pause), (50 * 60, 0))

    def test_sospensione_vale_come_pausa(self):
        m = b.Motore(conf(**PAUSA), {}, alle(9))
        cammina(m, alle(9), 50)
        m.passo(alle(11), True)
        self.assertEqual((m.usati, m.pause), (0, 1))

    def test_riavvio(self):
        s = {"usati": 3000, "salvato": alle(9), "giorno": "2026-12-23", "bicchieri": 3}
        m = b.Motore(conf(**PAUSA), s, alle(9, 2))
        self.assertEqual((m.usati, m.bicchieri), (3000, 3))
        self.assertEqual(b.Motore(conf(**PAUSA), s, alle(9, 20)).usati, 0)
        self.assertEqual(b.Motore(conf(**PAUSA), s, alle(9, g=24)).bicchieri, 0)

    def test_rimanda_e_fatto(self):
        m = b.Motore(conf(acqua={"attivo": True}, pausa={"attivo": True}), {}, alle(9))
        ora = alle(12)
        m.rimanda("acqua", ora)
        m.rimanda("pausa", ora)
        self.assertEqual(m.manca("acqua", ora), 600)
        m.usati = 7200
        self.assertEqual(m.manca("pausa", ora), 600)
        m.fatto("acqua", ora)
        m.fatto("pausa", ora)
        self.assertEqual((m.manca("acqua", ora), m.manca("pausa", ora), m.bicchieri, m.pause), (5400, 3600, 1, 1))

    def test_mai_due_insieme(self):
        m = b.Motore(conf(acqua={"attivo": True, "ogni": 60}, pausa={"attivo": True}), {}, alle(9))
        self.assertEqual(cammina(m, alle(9), 70), [(60, "pausa"), (63, "acqua")])

    def test_niente_nei_primi_minuti(self):
        m = b.Motore(conf(**ACQUA), {"acqua_da": alle(9), "salvato": alle(14)}, alle(14))
        self.assertIsNone(m.tocca(alle(14, 1)))
        self.assertEqual(m.tocca(alle(14, 6)), "acqua")

    def test_acceso_ora_parte_da_zero(self):
        m = b.Motore({}, {"acqua_da": alle(9), "salvato": alle(14)}, alle(14))
        m.configura(conf(**ACQUA), alle(15))
        self.assertEqual(m.manca("acqua", alle(15)), 5400)

    def test_riacceso_da_spento_tutto_parte_da_zero(self):
        """Tutto spento = servizio fermo: riparte leggendo lo stato vecchio, che non deve contare."""
        with tempfile.TemporaryDirectory() as d:
            vecchi = b.CONF, b.STATO, b.DIR, b.BREVE, b.subprocess.run
            b.CONF, b.STATO, b.DIR, b.BREVE = (os.path.join(d, x) for x in ("c.json", "s.json", "", "breve"))
            b.subprocess.run = lambda *a, **k: types.SimpleNamespace(returncode=0, stderr="")
            try:
                ora = b.time.time()
                b.core.save_json(b.CONF, conf())
                b.core.save_json(b.STATO, {"acqua_da": ora - 9000, "usati": 3000, "salvato": ora - 60, "bicchieri": 2, "giorno": "x"})
                b.applica(conf(**ACQUA))
                s = b.core.load_json(b.STATO, {})
                self.assertLess(ora - s["acqua_da"], 5)
                self.assertEqual((s["usati"], s["bicchieri"]), (0, 2))
                b.core.save_json(b.STATO, {"acqua_da": 7})
                b.applica(conf(acqua={"attivo": True}, pausa={"attivo": True}))      # il servizio gira: lo stato è suo
                self.assertEqual(b.core.load_json(b.STATO, {})["acqua_da"], 7)
            finally:
                b.CONF, b.STATO, b.DIR, b.BREVE, b.subprocess.run = vecchi

    def test_risveglio(self):
        m = b.Motore(conf(**ACQUA), {}, alle(9))
        cammina(m, alle(9), 30)
        m.passo(alle(14), True)
        self.assertIsNone(m.tocca(alle(14, 1)))
        self.assertEqual(m.tocca(alle(14, 6)), "acqua")

    def test_la_notte_non_e_una_pausa_di_oggi(self):
        m = b.Motore(conf(**PAUSA), {}, alle(22, g=22))
        cammina(m, alle(22, g=22), 30)
        m.passo(alle(8), True)
        self.assertEqual((m.usati, m.pause), (0, 0))

    def test_testo_dell_avviso(self):
        self.assertIn("da un minuto.", b.testo_avviso("pausa", 20))
        self.assertIn("da 60 minuti.", b.testo_avviso("pausa", 3600))

    def test_orari(self):
        self.assertEqual(b.inizio_orario(alle(3), 0, 0), 0)
        self.assertEqual(b.inizio_orario(alle(10), 9, 21), alle(9))
        self.assertIsNone(b.inizio_orario(alle(21), 9, 21))
        self.assertEqual(b.inizio_orario(alle(2), 20, 4), alle(20, g=22))
        self.assertIsNone(b.inizio_orario(alle(12), 20, 4))

    def test_orologio_indietro(self):
        m = b.Motore(conf(**ACQUA), {}, alle(12))
        m.passo(alle(10), True)
        self.assertLessEqual(m.manca("acqua", alle(10)), 5400)

    def test_configurazione_rotta(self):
        c = b.pulita({"acqua": {"ogni": 0, "dalle": "x", "attivo": "sì"}, "pausa": 3, "ultimi": 5})
        self.assertEqual((c["acqua"]["ogni"], c["acqua"]["dalle"], c["acqua"]["attivo"]), (15, 9, False))
        self.assertEqual(c["pausa"], b.PREDEFINITI["pausa"])
        self.assertEqual(b.pulita(None)["ultimi"], [])

    def test_riquadro(self):
        self.assertIsNone(b.interruttore({}))
        c = b.interruttore(conf(**ACQUA))
        self.assertEqual((b.accesi(c), c["ultimi"]), ([], ["acqua"]))
        self.assertEqual(b.accesi(b.interruttore(c)), ["acqua"])

    def test_frasi(self):
        self.assertEqual([b.tra(s) for s in (5, 61, 3600, 5400, 7200)],
                         ["tra un minuto", "tra 2 minuti", "tra un'ora", "tra un'ora e 30 min", "tra 2 ore"])
        m = b.Motore(conf(**ACQUA), {}, alle(9))
        self.assertEqual(m.breve(alle(9, 50)), "Acqua tra 40 min")
        self.assertEqual(m.frase("acqua", alle(11), "c'è un video"), "Aspetto: c'è un video")


if __name__ == "__main__":
    unittest.main()
