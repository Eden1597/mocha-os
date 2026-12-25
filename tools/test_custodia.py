"""Prove di Custodia: copie e ritorni veri, in una cartella temporanea."""
import json
import os
import shutil
import sys
import tempfile
_PROVE = tempfile.TemporaryDirectory(prefix="mocha-prove-"); tempfile.tempdir = _PROVE.name      # si svuota da sola alla fine
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools import custodia as C  # noqa: E402


def scrivi(p, t):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as fh:
        fh.write(t)


class Logica(unittest.TestCase):
    def test_chiave(self):
        k = C.nuova_chiave()
        self.assertEqual(len(k), 39)
        self.assertEqual(C.pulisci_chiave(" " + k.lower().replace("-", " ")), k)
        self.assertNotEqual(k, C.nuova_chiave())

    def test_dischi(self):
        t = json.dumps({"blockdevices": [
            {"name": "nvme0n1", "tran": "nvme", "children": [{"name": "p1", "uuid": "a", "mountpoints": ["/home"]}]},
            {"name": "sda", "tran": "usb", "model": "Samsung T7 ", "children": [
                {"name": "sda1", "uuid": "b", "mountpoints": ["/run/media/u/T7"], "fsavail": "5", "fssize": 9},
                {"name": "sda2", "uuid": "c", "mountpoints": [None]},
                {"name": "sda3", "path": "/dev/sda3", "uuid": "e", "label": "Copie", "fstype": "exfat", "mountpoints": [None]},
                {"name": "sda4", "uuid": "f", "fstype": "vfat", "parttype": C.EFI, "mountpoints": [None]},
                {"name": "sda5", "uuid": "g", "fstype": "crypto_LUKS", "mountpoints": [None]}]},
            {"name": "sdc", "tran": "sata", "hotplug": True, "uuid": "h", "fstype": "ntfs", "mountpoints": [None]},
            {"name": "sdb", "tran": "usb", "uuid": "d", "ro": True, "mountpoints": ["/run/media/u/X"]}]})
        self.assertEqual([(d["uuid"], d["nome"], d["libero"], d["dove"]) for d in C.leggi_dischi(t)],
                         [("b", "Samsung T7", 5, "/run/media/u/T7"), ("e", "Copie", 0, "")])
        self.assertEqual(C.leggi_dischi("rotto"), [])


@unittest.skipUnless(shutil.which("restic"), "serve restic")
class Vero(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.t, True)
        os.environ["RESTIC_CACHE_DIR"] = os.path.join(self.t, "cache")
        self.casa = os.path.join(self.t, "casa/Documenti")
        self.k = C.nuova_chiave()
        self.d = C.Deposito(os.path.join(self.t, "disco/Custodia Mocha"), self.k)
        scrivi(self.casa + "/tesi.txt", "uno")
        scrivi(self.casa + "/strani [a]*?.txt", "jolly")
        scrivi(self.casa + "/strani a.txt", "altro")
        scrivi(self.casa + "/sotto/più giù/è.txt", "accenti")
        scrivi(self.casa + "/node_modules/x.js", "no")
        self.d.crea()

    def test_giro_completo(self):
        passi = []
        r = self.d.copia([self.casa], passi.append)
        self.assertTrue(r["completa"])
        self.assertEqual(r["nuovi"], 4)
        scrivi(self.casa + "/tesi.txt", "due, più lungo")
        r2 = self.d.copia([self.casa, "/non/esiste"])
        self.assertEqual((r2["nuovi"], r2["cambiati"]), (0, 1))
        self.assertEqual(len(self.d.giorni()), 2)
        v = self.d.versioni(self.casa + "/tesi.txt")
        self.assertEqual([x["peso"] for x in v], [15, 3])
        self.assertEqual(len(self.d.versioni(self.casa + "/strani a.txt")), 1)
        # riprendere non sovrascrive mai
        p = self.d.riprendi(v[1]["id"], self.casa + "/tesi.txt")
        self.assertEqual(os.path.basename(p), "tesi (ripreso).txt")
        self.assertEqual((open(p).read(), open(self.casa + "/tesi.txt").read()), ("uno", "due, più lungo"))
        # nomi con caratteri jolly: torna quello giusto e solo quello
        os.remove(self.casa + "/strani [a]*?.txt")
        p = self.d.riprendi(r["id"], self.casa + "/strani [a]*?.txt")
        self.assertEqual((p, open(p).read()), (self.casa + "/strani [a]*?.txt", "jolly"))
        # una cartella intera sparita
        shutil.rmtree(self.casa + "/sotto")
        p = self.d.riprendi(r["id"], self.casa + "/sotto")
        self.assertEqual(open(p + "/più giù/è.txt").read(), "accenti")
        nomi = [x["nome"] for x in self.d.dentro(r["id"], self.casa)]
        self.assertEqual(nomi[0], "sotto")
        self.assertNotIn("node_modules", nomi)
        self.assertFalse([x for x in os.listdir(self.casa) if x.startswith(".custodia-")])
        self.d.sfoltisci()
        self.d.controlla()
        self.assertGreaterEqual(len(self.d.giorni()), 1)

    def test_errori(self):
        self.assertRaisesRegex(C.Errore, "chiave", C.Deposito(self.d.dove, "SBAGLIATA").giorni)
        self.assertRaisesRegex(C.Errore, "già", self.d.crea)
        self.assertRaisesRegex(C.Errore, "non c'è", C.Deposito(self.t + "/vuoto", self.k).giorni)
        r = self.d.copia([self.casa])
        self.assertRaisesRegex(C.Errore, "non c'era", self.d.riprendi, r["id"], self.casa + "/mai.txt")

    @unittest.skipIf(os.geteuid() == 0, "da amministratore si legge tutto")
    def test_file_illeggibile(self):
        os.chmod(self.casa + "/tesi.txt", 0)
        r = self.d.copia([self.casa])
        self.assertFalse(r["completa"])
        self.assertGreaterEqual(r["saltati"], 1)

    def test_danno(self):
        """Un pezzo di copia rovinato si scopre."""
        self.d.copia([self.casa])
        for radice, _c, ff in os.walk(self.d.dove + "/data"):
            for f in ff:
                p = os.path.join(radice, f)
                os.chmod(p, 0o600)
                with open(p, "r+b") as fh:
                    fh.write(b"\0" * 40)
        self.assertRaises(C.Errore, lambda: self.d._fai("check", "--read-data"))


if __name__ == "__main__":
    unittest.main()
