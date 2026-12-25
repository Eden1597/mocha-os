"""Prove di «Appunti»: cronologia di Klipper, ricerca, forme, e la scelta del telefono per «Manda al telefono»."""
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools import appunti as A  # noqa: E402
from tools import incolla, ponte, screens  # noqa: E402

FRASI = [{"code": ";mail", "text": "io@example.com", "note": "posta"}, {"code": ";vuota", "text": "", "note": ""}]


class Appunti(unittest.TestCase):
    def test_cronologia(self):
        self.assertEqual(A.cronologia("(['ora', 'uno', '  ', 'uno', \"l'altro\\nè\"],)\n", "ora"), ["uno", "l'altro\nè"])
        for storta in ("", "Error: x", "(3,)", "([1, 2],)", "(["):
            self.assertEqual(A.cronologia(storta), [])
        self.assertEqual(len(A.cronologia(repr((["c%d" % i for i in range(99)],)))), A.QUANTE)

    def test_righe(self):
        copie = ["Copia %d" % i for i in range(9)] + ["Perché no"]
        r = A.righe("", copie, FRASI)
        self.assertEqual([x["tipo"] for x in r], ["copia"] * 3 + ["frase"] * 2)
        self.assertEqual([(x["tipo"], x["n"]) for x in A.righe("perché", copie, FRASI)], [("copia", 9)])        # il posto resta quello vero
        self.assertEqual([(x["tipo"], x["n"]) for x in A.righe("POSTA", copie, FRASI)], [("frase", 0)])
        self.assertEqual(A.righe("zzz", copie, FRASI), [])

    def test_forma(self):
        d = {"forme": [{"nome": "x", "testo": "ciao"}, {"nome": "y", "testo": "", "ocr": True}]}
        with mock.patch("tools.snippets.paste") as p, mock.patch.object(incolla, "testo_immagine", return_value="letto"):
            incolla.incolla_forma(d, 0)
            incolla.incolla_forma(d, 1)
            self.assertEqual([c.args[0] for c in p.call_args_list], ["ciao", "letto"])
        with mock.patch.object(incolla.subprocess, "Popen") as p:
            incolla.incolla_forma(d, 2)
            self.assertEqual(p.call_args.args[0][-3:], ["chiedi", "--appunti", "traduci"])


class Manda(unittest.TestCase):
    S = {"attivo": True, "qui": True, "porta": True, "dispositivi": [{"id": "a", "nome": "iPhone"}]}
    DUE = dict(S, dispositivi=S["dispositivi"] + [{"id": "b", "nome": "Android"}])

    def manda(self, s, risposta="", file=None):
        ordini, avvisi = [], []

        def run(c, **k):
            (avvisi if c[0] == "notify-send" else []).append(c)
            return subprocess.CompletedProcess(c, 0, stdout=risposta, stderr="")
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "Lista è.md")
            open(f, "w").close()
            with mock.patch.object(ponte, "chiedi_stato", return_value=s), mock.patch.object(ponte.subprocess, "run", run), \
                 mock.patch.object(ponte, "ordina", lambda m: ordini.append(m) or 0):
                e = ponte.manda_file([d] if file == "cartella" else [f, d])
            return e, [(os.path.basename(m["file"][0]), len(m["file"]), m["a"]) for m in ordini], [c[5] for c in avvisi]

    def test_manda(self):
        self.assertEqual(self.manda(self.S), (0, [("Lista è.md", 1, "a")], ["File pronto"]))
        self.assertEqual(self.manda(self.DUE, "b\n"), (0, [("Lista è.md", 1, "b")], ["File pronto"]))
        self.assertEqual(self.manda(self.DUE, ""), (0, [], []))                              # annullato: non parte niente
        self.assertEqual(self.manda({}), (1, [], ["File non mandati"]))
        self.assertEqual(self.manda(self.S, file="cartella"), (1, [], ["File non mandati"]))


class Schermi(unittest.TestCase):
    def test_disposizioni(self):
        o = [{"name": "A", "enabled": True, "pos": {"x": 0, "y": 0}}, {"name": "B", "enabled": True, "pos": {"x": 10, "y": 0}}]
        self.assertEqual(screens.layout_cmds("principale", o, {}), ["output.A.enable", "output.B.disable"])
        self.assertEqual(screens.layout_cmds("principale", o[:1], {}), [])
        self.assertEqual(screens.current(o), "entrambi")


if __name__ == "__main__":
    unittest.main()
