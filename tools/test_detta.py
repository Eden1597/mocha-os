"""Detta ovunque: il testo sistemato e il tasto giusto per ogni app. Non tocca microfono, tastiera o appunti veri."""
import subprocess
import unittest
from unittest import mock

from tools import detta, snippets


class Detta(unittest.TestCase):
    def test_testo(self):
        for detto, scritto in (("Ciao Marco, a capo, ci vediamo domani.", "Ciao Marco\nCi vediamo domani."), ("Vado a capo della fila.", "Vado a capo della fila."),
                               ("Prima parte. Nuovo paragrafo. Seconda parte.", "Prima parte.\n\nSeconda parte."), ("  due   spazi ", "due spazi")):
            with mock.patch.object(detta, "A_CAPO", detta.comando(detta.PAROLE["it"][0])), mock.patch.object(detta, "PARAGRAFO", detta.comando(detta.PAROLE["it"][1])):
                self.assertEqual(detta.sistema(detto), scritto)

    def test_terminale(self):
        for uscita, vero in (('s "kitty"', True), ('s "org.kde.konsole"', True), ('s "firefox"', False), ("", False)):
            with mock.patch.object(subprocess, "run", return_value=mock.Mock(stdout=uscita)):
                self.assertEqual(detta.nel_terminale(), vero)

    def test_tasti(self):
        for term, maiusc in ((False, False), (True, True)):
            with mock.patch.object(subprocess, "run") as r, mock.patch("shutil.which", return_value="x"), mock.patch("os.path.exists", return_value=True):
                self.assertTrue(snippets.ctrl_v(term))
                self.assertEqual("42:1" in r.call_args[0][0], maiusc)


if __name__ == "__main__":
    unittest.main()
