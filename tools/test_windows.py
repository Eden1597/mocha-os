"""Prove di «Programmi Windows»: elenco, cartelle permesse, voci di menu, file sospetti. Niente Wine e niente rete: una home finta."""
import os
import struct
import sys
import tempfile
import unittest
import zipfile
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools import windows  # noqa: E402

REG = r'''WINE REGISTRY Version 2
[Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\Prova archiver] 1798117859
#time=1dd93a837ec8c66
"DisplayIcon"="C:\\Program Files\\Prova\\Prova.exe"
"DisplayName"="Prova 7.30 beta 2 (x64)"
"DisplayVersion"="7.30.2"
"InstallLocation"="C:\\Program Files\\Prova"
"Publisher"="Societ\x00e0 \"Prova\""
"EstimatedSize"=dword:00000400
"UninstallString"="C:\\Program Files\\Prova\\uninstall.exe"

[Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\{844FFFE4-801E-5614-B230-1A47C6191569}] 1
"DisplayName"="Wine Mono Windows Support"
"UninstallString"="MsiExec.exe /x"

[Software\\Altro] 1
"DisplayName"="non c'entra"
'''


class Windows(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(dir=os.path.expanduser("~/.cache"))
        self.casa = os.path.realpath(self.t.name)
        self.vecchia = {k: os.environ.get(k) for k in ("HOME", "XDG_CONFIG_HOME")}
        os.environ["HOME"] = self.casa
        os.environ.pop("XDG_CONFIG_HOME", None)
        self.w = windows.motore()
        w = self.w
        w.subprocess = type("Finto", (), {"run": staticmethod(lambda *a, **k: None), "Popen": staticmethod(lambda *a, **k: None), "DEVNULL": -3})
        for d in ("Scrivania", "Documenti", "Scaricati", ".ssh", ".config"):
            os.makedirs(os.path.join(self.casa, d))
        with open(os.path.join(self.casa, ".config/user-dirs.dirs"), "w") as f:
            f.write('XDG_DESKTOP_DIR="$HOME/Scrivania"\nXDG_DOCUMENTS_DIR="$HOME/Documenti"\nXDG_DOWNLOAD_DIR="$HOME/Scaricati"\nXDG_MUSIC_DIR="$HOME/"\n')
        self.prog = os.path.join(w.DISCO_C, "Program Files/Prova")
        os.makedirs(self.prog)
        open(os.path.join(self.prog, "uninstall.exe"), "w").close()
        with open(os.path.join(w.PREFIX, "system.reg"), "w") as f:
            f.write(REG)

    def tearDown(self):
        for k, v in self.vecchia.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
        self.t.cleanup()

    def voce(self, nome, exe="Prova.exe"):
        d = os.path.join(self.w.CASA, ".local/share/applications/wine/Programs/Prova")
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, nome + ".desktop"), "w") as f:
            f.write('[Desktop Entry]\nName=%s\nExec=env "WINEPREFIX=/x" wine "C:\\\\\\\\ProgramData\\\\\\\\%s.lnk"\nIcon=../../fuori\n' % (nome, nome))

    def test_registro(self):
        r = self.w.registro()
        v = r["HKLM|Prova archiver"]
        self.assertEqual((v["displayname"], v["publisher"], v["estimatedsize"]), ("Prova 7.30 beta 2 (x64)", 'Società "Prova"', 1024))
        self.assertEqual(len(r), 2)

    def test_elenco(self):
        self.voce("Prova")
        self.voce("Guida a Prova")
        p, = self.w.programmi()
        self.assertEqual((p["nome"], p["voce"], p["cartella"], p["icona"]), ("Prova", "mochawin-Prova-Prova", self.prog, ""))
        self.assertEqual(len(p["voci"]), 2)

    def test_menu(self):
        self.voce("Prova")
        self.voce("Guida a Prova")
        self.w.sincronizza()
        self.assertEqual([f for f in os.listdir(self.w.APPS) if f.startswith("mochawin")], ["mochawin-Prova-Prova.desktop"])
        t = open(os.path.join(self.w.APPS, "mochawin-Prova-Prova.desktop")).read()
        self.assertIn("Actions=cartella;disinstalla;", t)
        self.assertNotIn("MimeType", t)
        self.assertEqual(sorted(os.listdir(self.w.VISTA)), ["Disco C", "Prova"])
        self.assertEqual(self.w.carica(self.w.F_VOCI, {})["mochawin-Prova-Prova"]["comando"], ["wine", "C:\\ProgramData\\Prova.lnk"])
        os.remove(os.path.join(self.w.CASA, ".local/share/applications/wine/Programs/Prova/Prova.desktop"))
        self.w.sincronizza()
        self.assertEqual([f for f in os.listdir(self.w.APPS) if f.startswith("mochawin")], [])

    def test_trasloco(self):
        """Quello che Wine aveva messo nel sistema va nella home finta; il resto non si tocca."""
        w = self.w
        os.makedirs(w.APPS)
        for n, p in (("wine-extension-iso", w.PREFIX), ("wine-extension-altro", "/altrove")):
            with open(os.path.join(w.APPS, n + ".desktop"), "w") as f:
                f.write('[Desktop Entry]\nExec=env "WINEPREFIX=%s" wine start\nIcon=AB_x.0\n' % p)
        w.trasloca()
        self.assertEqual(os.listdir(w.APPS), ["wine-extension-altro.desktop"])
        self.assertTrue(os.path.exists(os.path.join(w.CASA, ".local/share/applications/wine-extension-iso.desktop")))

    def test_cartelle(self):
        w = self.w
        self.assertEqual([x["nome"] for x in w.cartelle()], ["Scrivania", "Scaricati", "Documenti"])      # la musica è la home intera: fuori
        for p in (self.casa, "/", "/home", "/etc", os.path.join(self.casa, ".ssh"), "/niente"):
            self.assertTrue(w.vietata(p), p)
        f = os.path.join(self.casa, "Documenti/a.exe")
        open(f, "w").close()
        self.assertTrue(w.visibile(f))
        w.cambia_cartella("DOCUMENTS", False)
        self.assertFalse(w.visibile(f))
        self.assertFalse(w.visibile(os.path.join(self.casa, ".ssh/chiave")))
        a = w.recinto()
        self.assertNotIn(self.casa, [a[i + 1] for i, x in enumerate(a) if x.startswith("--bind") or x.startswith("--ro-bind")])
        i = a.index(os.path.join(self.casa, "Documenti"))
        self.assertEqual(a[i - 1], "--tmpfs")
        self.assertFalse([x for x in a if "bus" in x.split("/") or "uinput" in x])
        with self.assertRaises(w.Errore):
            w.aggiungi_cartella(self.casa)

    def test_collegamento_verso_fuori(self):
        """Una cartella permessa con dentro un collegamento alla chiave non la rende visibile."""
        os.symlink(os.path.join(self.casa, ".ssh"), os.path.join(self.casa, "Documenti/x"))
        self.assertFalse(self.w.visibile(os.path.join(self.casa, "Documenti/x/chiave")))

    def test_cestino(self):
        for p in (self.w.DISCO_C, os.path.dirname(self.prog), os.path.join(self.w.DISCO_C, "windows"), self.casa, self.w.PORTATILI):
            with self.assertRaises(self.w.Errore):
                self.w.cestina(p)

    def test_scheda(self):
        d = os.path.join(self.casa, "Scaricati")
        p = os.path.join(d, "WinRAR-x64-730.exe")
        with open(p, "wb") as f:
            f.write(b"MZ" + b"\0" * 60 + "CompanyName\0\0win.rar GmbH\0".encode("utf-16-le") + b"Nullsoft.NSIS")
        s = self.w.scheda(p)
        self.assertEqual((s["tipo"], s["dice"], s["installa"], s["visibile"]), ("exe", "win.rar GmbH", True, True))
        self.assertIn("Ark", s["alternativa"])
        with open(os.path.join(d, "pagina.exe"), "w") as f:
            f.write("<html>")
        self.assertIn("errore", self.w.scheda(os.path.join(d, "pagina.exe")))
        self.assertIn("errore", self.w.scheda(os.path.join(d, "manca.exe")))
        self.assertFalse(self.w.fidato(p))
        self.w.fidati(p)
        self.assertTrue(self.w.fidato(p))
        with open(p, "ab") as f:
            f.write(b"cambiato")
        self.assertFalse(self.w.fidato(p))

    def test_zip(self):
        z = os.path.join(self.casa, "Scaricati/prova-1.2.zip")
        with zipfile.ZipFile(z, "w") as f:
            f.writestr("prova/Prova.exe", "MZ")
            f.writestr("prova/unins000.exe", "MZ")
        p = self.w.aggiungi_zip(z)
        self.assertEqual((p["nome"], os.path.basename(p["avvio"]), p["tipo"]), ("prova", "Prova.exe", "portatile"))
        with zipfile.ZipFile(z, "w") as f:
            f.writestr("../../fuori.exe", "MZ")
        with self.assertRaises(self.w.Errore):
            self.w.aggiungi_zip(z)

    def test_barra_laterale(self):
        f = os.path.join(self.casa, ".local/share/user-places.xbel")
        with open(f, "w") as h:
            h.write('<?xml version="1.0"?>\n<xbel>\n</xbel>\n')
        self.w.segnalibro()
        t = open(f).read()
        self.assertEqual(t.count("Programmi%20Windows"), 1)
        with open(f, "w") as h:
            h.write('<?xml version="1.0"?>\n<xbel>\n</xbel>\n')
        self.w.segnalibro()                                       # tolta a mano: resta tolta
        self.assertNotIn("Programmi%20Windows", open(f).read())

    def test_nomi(self):
        for a, b in (("npp.8.8.9.Installer.x64.exe", "npp"), ("WinRAR-x64-730b2it.exe", "WinRAR"), ("7z2501-x64.exe", "7z2501"), ("setup.exe", "setup.exe")):
            self.assertEqual(self.w.nome_da_file(a), b)

    def test_lnk(self):
        p = os.path.join(self.casa, "a.lnk")
        testo = "C:\\Program Files\\Prova\\Prova.exe".encode() + b"\0"
        with open(p, "wb") as f:
            f.write(b"L\0\0\0" + b"\0" * 16 + struct.pack("<I", 2) + b"\0" * 52 + struct.pack("<IIIIIII", 28 + len(testo), 28, 1, 28, 28, 0, 0) + testo)
        self.assertEqual(self.w.meta_lnk(p), "C:\\Program Files\\Prova\\Prova.exe")

    def test_dnf(self):
        self.assertEqual(windows.avanzamento("[ 12/345] wine-core-0:11 100% |"), (12, 345))
        self.assertIsNone(windows.avanzamento("Transazione completata"))


    def test_disco_delle_cartelle(self):
        """D: nelle finestre Apri di Windows: solo le cartelle permesse, e si aggiorna senza toccare i file."""
        w = self.w
        for n in ("Scrivania", "Scaricati"):
            os.makedirs(os.path.join(self.casa, n), exist_ok=True)
        nomi = w._nomi_cartelle()
        self.assertEqual(nomi["Scaricati"], os.path.join(self.casa, "Scaricati"))
        dove = os.path.join(self.casa, "tue")
        os.makedirs(dove)
        with open(os.path.join(dove, "mio.txt"), "w"):
            pass
        w._collega(dove, nomi)
        w.cambia_cartella("DOWNLOAD", False)
        self.assertNotIn("Scaricati", w._nomi_cartelle())
        w._collega(dove, w._nomi_cartelle())
        self.assertFalse(os.path.lexists(os.path.join(dove, "Scaricati")))
        self.assertTrue(os.path.exists(os.path.join(dove, "mio.txt")) and os.path.lexists(os.path.join(dove, "Scrivania")))

    def test_icona_con_segni_nel_nome(self):
        """Notepad++: il «+» nel nome dell'icona non deve farla sparire."""
        w = self.w
        with tempfile.TemporaryDirectory() as d, mock.patch.object(w, "CASA", d), mock.patch.object(w, "ICONE", os.path.join(d, "icone")):
            a = os.path.join(d, ".local/share/icons/hicolor/48x48/apps")
            os.makedirs(a)
            with open(os.path.join(a, "7ABC_notepad++.0.png"), "wb") as f:
                f.write(b"x")
            self.assertTrue(os.path.exists(w.prendi_icona("7ABC_notepad++.0", "mochawin-Notepad")))
            self.assertEqual(w.prendi_icona("../../apps/7ABC_notepad++.0", "x"), "")


if __name__ == "__main__":
    unittest.main()
