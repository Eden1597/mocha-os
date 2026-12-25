"""Il tuo Mocha in un file: andata e ritorno in due case finte, niente segreti, niente scritture fuori elenco."""
import json, os, sys, tempfile, unittest, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools import tuomocha as M


def casa(d):
    M.HOME = d; M.PRIMA = os.path.join(d, ".local/state/mochaos/prima-di-riprendere"); M.core.ACCENT_DIR = os.path.join(d, ".local/share/mochaglass-accent")


def scrivi(d, rel, t):
    p = os.path.join(d, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "wb").write(t if isinstance(t, bytes) else t.encode()); return p


def testo(d, rel):
    return open(os.path.join(d, rel), encoding="utf-8").read()


AP = ".config/plasma-org.kde.plasma.desktop-appletsrc"


class Prova(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.a, self.b = os.path.join(self.t.name, "anna"), os.path.join(self.t.name, "bruno")
        os.makedirs(self.a); os.makedirs(self.b); casa(self.a)
        foto = scrivi(self.a, "Immagini/mare.jpg", b"MARE"); span = scrivi(self.a, ".local/share/mochaglass-accent/span/x.png", b"SPAN")
        scrivi(self.a, AP, "[C]\nImage=file://%s\nImg2=%s\napiKey=ABC123\nplugin=mg\n" % (foto, span))
        scrivi(self.a, ".config/kdeglobals", "[General]\nTerminalApplication=cattivo\nfont=Inter,12\n[KFileDialog Settings]\nx=1\n[KDE]\ny=2\n")
        scrivi(self.a, ".config/mochaglass/widgets.json", json.dumps({"units": "c", "token": "SEGRETO", "l": [{"password": "SEGRETO", "ok": 1}]}))
        scrivi(self.a, ".config/mochaglass/studio/accent.env", "MG_MODE=auto\nMG_COLOR='#80d7f0'\nMG_X=$(rm -rf x)\nrm -rf y\n")
        for f in ("tmdb.key", "ai.json", "ponte.json", "promemoria.json", "testi.json", "ponte-https.pem"):
            scrivi(self.a, ".config/mochaglass/" + f, "SEGRETO")
        scrivi(self.a, ".local/share/mochaglass-temi/mio/tema.json", '{"nome": "Mio"}')
        self.f = os.path.join(self.t.name, "x.mocha")

    def tearDown(self):
        self.t.cleanup()

    def test_niente_segreti(self):
        M.salva(self.f)
        with zipfile.ZipFile(self.f) as z:
            tutto = b"\n".join(z.read(n) for n in z.namelist()) + "\n".join(z.namelist()).encode()
        for x in (b"SEGRETO", b"ABC123", b"tmdb", b"cattivo", b"rm -rf", self.a.encode()):
            self.assertNotIn(x, tutto)

    def test_andata_e_ritorno(self):
        M.salva(self.f); casa(self.b); scrivi(self.b, AP, "[C]\nplugin=vecchio\n")
        r = M.riprendi(self.f, servizi=False); t = testo(self.b, AP)
        self.assertIn("plugin=mg", t); self.assertNotIn(M.CASA, t); self.assertNotIn(self.a, t)
        self.assertIn("file://%s/%s/mare.jpg" % (self.b, M.RIPRESI), t)
        self.assertEqual(testo(self.b, M.RIPRESI + "/mare.jpg"), "MARE")
        self.assertEqual(testo(self.b, ".local/share/mochaglass-accent/span/x.png"), "SPAN")
        self.assertIn("Inter,12", testo(self.b, ".config/kdeglobals"))
        self.assertEqual(json.loads(testo(self.b, ".local/share/mochaglass-temi/mio/tema.json"))["nome"], "Mio")
        self.assertEqual(M.ultima_copia(), r["copia"])
        M.riprendi(r["copia"], servizi=False); self.assertIn("plugin=vecchio", testo(self.b, AP))      # e si torna a prima

    def test_scrivania_su_un_altro_pc(self):
        a, b = "a" * 8 + "-1111-1111-1111-" + "a" * 12, "b" * 8 + "-2222-2222-2222-" + "b" * 12
        scrivi(self.a, AP, "[C][1]\nactivityId=\n[C][2]\nactivityId=%s\n[C][3]\nactivityId=%s\n[G]\nlaunchers=applications:qui.desktop,applications:manca.desktop,preferred://browser\n" % (a, a))
        M.salva(self.f); casa(self.b)
        scrivi(self.b, ".config/kactivitymanagerdrc", "[activities]\n%s=Predefinita\n" % b); scrivi(self.b, ".local/share/applications/qui.desktop", "x")
        scrivi(self.b, AP, "[C]\n"); M.riprendi(self.f, servizi=False)
        t = testo(self.b, AP)
        self.assertEqual(t.count("activityId=" + b), 2); self.assertNotIn(a, t); self.assertIn("activityId=\n", t)
        self.assertIn("launchers=applications:qui.desktop,preferred://browser\n", t)

    def test_foto_diversa_non_si_sovrascrive(self):
        M.salva(self.f); casa(self.b); scrivi(self.b, AP, "[C]\n"); scrivi(self.b, M.RIPRESI + "/mare.jpg", b"ALTRA")
        M.riprendi(self.f, servizi=False)
        self.assertEqual(testo(self.b, M.RIPRESI + "/mare.jpg"), "ALTRA"); self.assertIn("mare-ripreso.jpg", testo(self.b, AP))

    def test_file_ostile(self):
        with zipfile.ZipFile(self.f, "w") as z:
            z.writestr("mocha.json", json.dumps({"formato": 1, "sfondi": {"sfondi/0.jpg": M.CASA + "/.config/autostart/x.desktop", "sfondi/1.jpg": M.CASA + "/../../etc/y.jpg"}}))
            z.writestr("kde/kdeglobals", "[General]\nTerminalApplication=male\nfont=a\n"); z.writestr("kde/../../.bashrc", "male"); z.writestr("../fuori", "male")
            z.writestr("temi/../../x/tema.json", "{}"); z.writestr("mocha/ai.json", "{}"); z.writestr("sfondi/0.jpg", b"J"); z.writestr("sfondi/1.jpg", b"K")
            z.writestr("mocha/studio/accent.env", "MG_MODE=auto; male\nMG_HUE=3\n")
        casa(self.b); scrivi(self.b, AP, "[C]\n"); M.riprendi(self.f, servizi=False)
        trovati = sorted(os.path.relpath(os.path.join(r, f), self.b) for r, _, ff in os.walk(self.b) for f in ff if not f.endswith(".mocha"))
        self.assertEqual(trovati, sorted([AP, ".config/kdeglobals", ".config/mochaglass/studio/accent.env", M.RIPRESI + "/x.desktop.jpg", M.RIPRESI + "/y.jpg"]))
        self.assertNotIn("male", testo(self.b, ".config/kdeglobals")); self.assertEqual(testo(self.b, ".config/mochaglass/studio/accent.env").strip(), "MG_HUE=3")

    def test_file_sbagliato(self):
        scrivi(self.t.name, "x.mocha", "ciao")
        with self.assertRaises(M.Errore): M.leggi(self.f)
        with zipfile.ZipFile(self.f, "w") as z: z.writestr("mocha.json", '{"formato": 99}')
        with self.assertRaisesRegex(M.Errore, "più nuovo"): M.leggi(self.f)
        with self.assertRaises(M.Errore): M.leggi(os.path.join(self.t.name, "manca"))

    def test_scorciatoie(self):
        vecchio = "[kwin]\n_k_friendly_name=KWin\nChiudi=Alt+F4,Alt+F4,Chiudi, subito\nUguale=Meta+A,none,U\n[services][x.desktop]\n_launch=Meta+E\n"
        nuovo = "[kwin]\nChiudi=Meta+Q\\tAlt+F4,Alt+F4,Chiudi\nUguale=Meta+A,none,U\nIgnota=Meta+I,none,I\n[services][x.desktop]\n_launch=none\n"
        fatte = []; self.assertEqual(M.tasti(nuovo, vecchio, lambda *a: fatte.append(a[2])), 2)
        self.assertEqual([len(k) for _, k in fatte], [0, 0, 2, 0]); self.assertEqual(fatte[2][0][:2], ["kwin", "Chiudi"])
        self.assertEqual(fatte[2][1][0][0][0], 0x10000000 | ord("Q"))


if __name__ == "__main__":
    unittest.main()
