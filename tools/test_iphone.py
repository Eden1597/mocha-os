"""Prove di «Foto dell'iPhone» con un telefono finto."""
import os
import shutil
import sys
import tempfile
_PROVE = tempfile.TemporaryDirectory(prefix="mocha-prove-"); tempfile.tempdir = _PROVE.name      # si svuota da sola alla fine
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools import iphone as I  # noqa: E402

G = time.mktime((2026, 12, 20, 12, 0, 0, 0, 0, -1))


class Finto:
    ident = "abc"

    def __init__(self, foto, stacca=None):
        self.foto, self.stacca = foto, stacca

    def elenco(self):
        return [{"p": p, "peso": len(b), "quando": t} for p, (b, t) in self.foto.items()]

    def leggi(self, p):
        b = self.foto[p][0]
        yield b[:3]
        if p == self.stacca:
            raise I.Staccato("L'iPhone si è scollegato")
        yield b[3:]


class Prove(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.t, True)
        I.STATO = os.path.join(self.t, "stato/importate.json")
        self.r = os.path.join(self.t, "Immagini")
        self.foto = {"/DCIM/100APPLE/IMG_0001.HEIC": (b"prima foto", G), "/DCIM/100APPLE/IMG_0002.MOV": (b"un video!", G + 5),
                     "/DCIM/101APPLE/IMG_0001.HEIC": (b"stesso nome, altra", G + 9), "/DCIM/100APPLE/IMG_0003.JPG": (b"novembre", G - 30 * 86400)}

    def test_giro(self):
        f = Finto(self.foto)
        lst = I.nuove(f.elenco(), I.memoria("abc"))
        self.assertEqual(lst[0]["p"][-12:], "IMG_0003.JPG")
        out = I.importa(f, lst, self.r)
        self.assertEqual(len(out), 4)
        d = os.path.join(self.r, "iPhone/2026/12 dicembre")
        self.assertEqual(sorted(os.listdir(d)), ["IMG_0001 (2).HEIC", "IMG_0001.HEIC", "IMG_0002.MOV"])
        self.assertEqual(os.listdir(os.path.join(self.r, "iPhone/2026/11 novembre")), ["IMG_0003.JPG"])
        self.assertEqual(int(os.path.getmtime(d + "/IMG_0002.MOV")), int(G + 5))
        # cancellata sul PC: resta «già importata», non torna
        os.remove(d + "/IMG_0002.MOV")
        self.assertEqual(I.nuove(f.elenco(), I.memoria("abc")), [])
        self.foto["/DCIM/101APPLE/IMG_0009.HEIC"] = (b"nuova", G + 99)
        self.assertEqual(len(I.nuove(f.elenco(), I.memoria("abc"))), 1)

    def test_cavo_staccato(self):
        f = Finto(self.foto, "/DCIM/100APPLE/IMG_0002.MOV")
        self.assertRaises(I.Staccato, I.importa, f, I.nuove(f.elenco(), set()), self.r)
        tutti = [x for _a, _b, ff in os.walk(self.r) for x in ff]
        self.assertEqual(sorted(tutti), ["IMG_0001.HEIC", "IMG_0003.JPG"])        # niente mezze foto
        f.stacca = None
        self.assertEqual(len(I.nuove(f.elenco(), I.memoria("abc"))), 2)              # si riprende da lì

    def test_memoria_persa(self):
        f = Finto(self.foto)
        I.importa(f, f.elenco(), self.r)
        os.remove(I.STATO)
        self.assertEqual(I.importa(f, f.elenco(), self.r), [])                       # i file ci sono: nessun doppione

    def test_senza_telefono(self):
        self.assertRaises((I.Staccato, I.Attesa), I.Cavo)


if __name__ == "__main__":
    unittest.main()
