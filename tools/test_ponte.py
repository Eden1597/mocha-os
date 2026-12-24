"""Prove di «Telefono» (Ponte rapido): cifratura (Python e pagina), abbinamento, permessi, file in arrivo."""
import http.client
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
_PROVE = tempfile.TemporaryDirectory(prefix="mocha-prove-"); tempfile.tempdir = _PROVE.name      # si svuota da sola alla fine
import threading
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools import ponte as P  # noqa: E402

QUI = os.path.dirname(os.path.abspath(__file__))
IP = "127.0.0.1"


class Logica(unittest.TestCase):
    def test_cifratura(self):
        k = bytes(range(32))
        b = P.cifra(k, b"tel1", {"op": "ciao"}, b"dati")
        self.assertEqual(P.decifra(k, b"tel1", b), ({"op": "ciao"}, b"dati"))
        for storta in (b[:-1] + bytes([b[-1] ^ 1]), b[:20]):
            self.assertRaises(Exception, P.decifra, k, b"tel1", storta)
        self.assertRaises(Exception, P.decifra, k, b"tel2", b)

    @unittest.skipUnless(shutil.which("node"), "serve node")
    def test_cifratura_pagina(self):
        """La cifratura scritta a mano nella pagina dà gli stessi byte della libreria di sistema."""
        js = open(os.path.join(QUI, "telefono/ponte.js")).read()
        js = js[js.index("const Cifra"):js.index("const enc")]
        casi = []
        for i, n in enumerate([0, 1, 15, 16, 17, 63, 64, 65, 255, 1000, 70001] + list(range(100, 160))):
            k, no, ex, d = (b"\xff" * 32 if i % 5 == 0 else os.urandom(32)), os.urandom(12), os.urandom(i % 40), (b"\xff" * n if i % 3 == 0 else os.urandom(n))
            casi.append([x.hex() for x in (k, no, ex, d, P._aead(k).encrypt(no, d, ex))])
        prova = js + """
const h = s => Uint8Array.from(Buffer.from(s, 'hex')); let ok = 0;
for (const c of JSON.parse(require('fs').readFileSync(0, 'utf8'))) { const [k, n, e, d, t] = c.map(h);
  if (Buffer.from(Cifra.chiudi(k, n, e, d)).equals(Buffer.from(t)) && Buffer.from(Cifra.apri(k, n, e, t)).equals(Buffer.from(d))) ok++;
  t[t.length - 1] ^= 1; let no = false; try { Cifra.apri(k, n, e, t) } catch (x) { no = true } if (!no) ok = -1e9; }
const g = new Uint8Array(1 << 20), t0 = performance.now(); Cifra.chiudi(h('00'.repeat(32)), h('00'.repeat(12)), new Uint8Array(0), g);
console.log(ok, Math.round(performance.now() - t0));"""
        r = subprocess.run(["node", "-e", prova], input=json.dumps(casi), capture_output=True, text=True)
        self.assertEqual(r.stderr, "")
        self.assertEqual(int(r.stdout.split()[0]), len(casi))
        self.assertLess(int(r.stdout.split()[1]), 1500)             # 1 MB in fretta

    @unittest.skipUnless(shutil.which("node"), "serve node")
    def test_differenza(self):
        """Dal telefono parte solo la differenza: cancella tenuto premuto, suggerimenti, correzioni, emoji."""
        js = open(os.path.join(QUI, "telefono/ponte.js")).read()
        js = "const window = globalThis;" + js[js.index("const lettere ="):js.index("const senzaCampo")]
        casi = [["", "ciao", 0, "ciao"], ["ciao", "cia", 1, ""], ["ciao", "", 4, ""], ["caio", "ciao", 3, "iao"], ["ciao", "ciao mondo ", 0, " mondo "],
                ["a👨‍👩‍👧", "a", 1, ""], ["perche", "perché", 1, "é"], ["uguale", "uguale", 0, ""]]
        r = subprocess.run(["node", "-e", js + "console.log(JSON.stringify(%s.map(c => differenza(c[0], c[1]))))" % json.dumps(casi)], capture_output=True, text=True)
        self.assertEqual(r.stderr, "")
        self.assertEqual([[d["cancella"], d["testo"]] for d in json.loads(r.stdout)], [c[2:] for c in casi])

    def test_finestra(self):
        f = P.Finestra(8)
        self.assertTrue(f.nuovo(1) and f.nuovo(3) and f.nuovo(2))
        for no in (1, 2, 3, 0, -1, None, True, "4"):
            self.assertFalse(f.nuovo(no))
        self.assertTrue(f.nuovo(50))
        self.assertFalse(f.nuovo(42))

    def test_nomi(self):
        self.assertEqual(P.nome_sicuro("../../.bashrc"), "bashrc")
        self.assertEqual(P.nome_sicuro("C:\\x\\foto.jpg"), "foto.jpg")
        self.assertEqual(P.nome_sicuro("a\nb/.."), "")
        self.assertTrue(len(P.nome_sicuro("à" * 400 + ".jpg").encode()) <= 180 and P.nome_sicuro("à" * 400 + ".jpg").endswith(".jpg"))
        self.assertEqual(P.tipo_file(b"\0\0\0\x18ftypheic\0\0"), "heic")
        self.assertEqual(P.tipo_file(b"boh", "image/png"), "png")

    def test_link(self):
        self.assertEqual(P.solo_link(" https://a.it/x?y=1\n"), "https://a.it/x?y=1")
        self.assertEqual(P.solo_link("[InternetShortcut]\nURL=https://a.it/"), "https://a.it/")
        self.assertEqual(P.solo_link('<plist><dict><key>URL</key><string>https://a.it/?a=1&amp;b=2</string></dict></plist>'), "https://a.it/?a=1&b=2")
        self.assertEqual(P.solo_link("guarda https://a.it"), "")
        self.assertEqual(P.solo_link("javascript:alert(1)"), "")

    def test_host(self):
        ok = lambda h: P.host_ammesso(h, ["192.168.1.7"], "mocha-os.local")
        self.assertTrue(ok("192.168.1.7:47811") and ok("mocha-os.local:47811") and ok("MOCHA-OS.local.:47811"))
        self.assertFalse(ok("cattivo.it:47811") or ok("") or ok(None) or ok("192.168.1.7.cattivo.it"))

    def test_firewall(self):
        r = {"rete": "192.168.1.0/24", "dev": "wlp4s0"}
        c = P.comando_porta(r, "FedoraWorkstation")
        self.assertIn('source address="192.168.1.0/24"', c[-1])
        self.assertIn("--permanent", c[-1])
        self.assertRaises(ValueError, P.comando_porta, r, "x; rm")
        self.assertRaises(ValueError, P.comando_porta, {"rete": "x'; rm"}, "z")


class Servizio(unittest.TestCase):
    """Il servizio vero, su 127.0.0.1, con appunti e isola finti e una cartella di prova."""
    def setUp(self):
        self.d = tempfile.mkdtemp()
        s = socket.socket()
        s.bind((IP, 0))
        self.vecchi = {n: getattr(P, n) for n in ("CONF", "PORTA", "cartella", "copia", "appunti", "reti", "nome_rete")}
        P.PORTA = s.getsockname()[1]
        s.close()
        P.CONF = os.path.join(self.d, "ponte.json")
        P.cartella = lambda: os.path.join(self.d, "Dal telefono")
        self.copiati, self.eventi = [], []
        P.copia = self.copiati.append
        P.appunti = lambda: {"tipo": "testo", "testo": "dal PC"}
        P.reti = lambda: [{"uuid": "casa", "nome": "Casa", "dev": "lo", "ip": IP, "rete": "127.0.0.0/8"}]
        P.nome_rete = lambda: "prova.local"
        self.p = P.Ponte()
        self.p.isola = self.eventi.append
        self.p.conf.update(attivo=True, reti=[{"uuid": "casa", "nome": "Casa"}])
        self.p.aggiorna_rete()

    def tearDown(self):
        self.p.conf["attivo"], self.p.tv = False, None
        self.p.aggiorna_rete()
        for n, v in self.vecchi.items():
            setattr(P, n, v)
        shutil.rmtree(self.d)

    def http(self, metodo, via, corpo=None, testa=None):
        c = http.client.HTTPConnection(IP, P.PORTA, timeout=10)
        c.request(metodo, via, corpo, testa or {})
        r = c.getresponse()
        return r.status, r.read()

    def chiedi(self, tel, testa, corpo=b""):
        i, k = tel[0].encode(), tel[1]
        b = P.cifra(k, b"tel" + i, testa, corpo)
        s, r = self.http("POST", "/c", i + b)
        return P.decifra(k, b"pc" + b[:12], r) if s == 200 else s

    def telefono(self, ospite=False):
        url = self.p.codice(ospite)
        i, k = url.split("#a=")[1].split(".")
        r, _ = self.chiedi((i, P.unb64(k)), {"op": "abbina"})
        tel = [r["id"], P.unb64(r["k"])]
        tel.append(self.chiedi(tel, {"op": "ciao"})[0]["s"])
        self.n = getattr(self, "n", 0)
        return tel, (i, P.unb64(k))

    def op(self, tel, _corpo=b"", **t):
        self.n += 1
        return self.chiedi(tel, dict(t, s=tel[2], n=self.n), _corpo)

    def test_abbina_e_manda(self):
        tel, codice = self.telefono()
        self.assertEqual(self.chiedi(codice, {"op": "abbina"}), 410)          # il codice vale una volta
        self.assertEqual(os.stat(P.CONF).st_mode & 0o777, 0o600)
        self.op(tel, op="testo", testo="https://a.it")
        self.assertEqual(self.copiati, ["https://a.it"])
        self.assertEqual(self.eventi[-1]["tipo"], "link")
        dati = os.urandom(2500000)
        for da in range(0, len(dati), P.PEZZO):
            r, _ = self.op(tel, dati[da:da + P.PEZZO], op="file", file="x", nome="../foto.jpg", peso=len(dati), da=da)
        self.assertEqual(open(os.path.join(P.cartella(), "foto.jpg"), "rb").read(), dati)
        self.op(tel, b"ciao", op="file", file="y", nome="foto.jpg", peso=4, da=0)
        self.assertEqual(sorted(os.listdir(P.cartella())), ["foto (2).jpg", "foto.jpg"])
        self.assertEqual(self.op(tel, op="guarda")[0]["testo"], "dal PC")

    def test_niente_ripetizioni(self):
        tel, _ = self.telefono()
        i = tel[0].encode()
        b = i + P.cifra(tel[1], b"tel" + i, {"op": "testo", "testo": "uno", "s": tel[2], "n": 5})
        self.assertEqual(self.http("POST", "/c", b)[0], 200)
        self.assertEqual(self.http("POST", "/c", b)[0], 403)
        self.assertEqual(self.copiati, ["uno"])
        self.assertEqual(self.chiedi(tel, {"op": "testo", "testo": "x", "s": "finta", "n": 9})[0], {"errore": "sessione"})

    def test_ospite(self):
        """Chi inquadra il codice della TV può solo fare da telecomando, e solo finché è aperta."""
        class Tv:
            presi = []

            def manda(self, m):
                self.presi.append(m)
                return True
        tv = Tv()
        self.p.tv_cambia(tv, {"campo": True})
        tel, _ = self.telefono(True)
        self.assertEqual(self.op(tel, op="tv", visto=0)[0]["stato"], {"campo": True})
        self.op(tel, op="comando", tasto="Up", altro="x")
        self.assertEqual(tv.presi[-1], {"op": "comando", "tasto": "Up"})
        self.op(tel, op="comando", cancella=3, testo="x")
        self.assertEqual(tv.presi[-1], {"op": "comando", "testo": "x", "cancella": 3})
        for op in ("testo", "guarda", "file", "prendi", "condividi", "icona", "chiedi"):
            self.assertEqual(self.op(tel, op=op), 403)
        self.assertEqual(self.p.conf["dispositivi"], [])
        self.p.tv_cambia(None, {})
        self.assertEqual(self.op(tel, op="tv", visto=0), 410)

    def test_telecomando(self):
        """Il PC si comanda solo da un telefono abbinato, solo se acceso, e mai se la pagina crede di parlare ad altri."""
        from tools import telecomando as T
        fatti = []

        class Mani:
            chi = ""

            def esegui(self, c, chi, vale):
                fatti.append(c)
                self.chi = chi
                return {"ok": True}

            def chiudi(self):
                self.chi = ""
        self.p.mani = Mani()
        tel, _ = self.telefono()
        c = dict(op="comando", testo="ciao")
        self.assertEqual(self.op(tel, op="tv", visto=0)[0]["modo"], "spento")
        self.assertEqual(self.op(tel, per="pc", **c)[0], {"ok": False, "perche": "spento"})
        self.p.conf["telecomando"] = True
        self.assertEqual(self.op(tel, op="tv", visto=0)[0]["modo"], "pc")
        self.assertEqual(self.op(tel, **c)[0]["perche"], "cambiato")            # scritto per Mocha TV, che intanto si è chiusa
        self.assertEqual(fatti, [])
        self.op(tel, per="pc", altro="x", **c)
        self.assertEqual(fatti, [{"testo": "ciao"}])
        self.assertEqual(self.eventi[-1], {"tipo": "telecomando", "da": self.p.conf["dispositivi"][0]["nome"]})

        class Tv:
            def manda(self, m):
                return True
        self.p.tv_cambia(Tv(), {"davanti": True})
        self.assertEqual(self.op(tel, per="pc", **c)[0]["perche"], "cambiato")
        osp, _ = self.telefono(True)
        self.p.tv_cambia(self.p.tv, {"davanti": False})                         # Mocha TV coperta: l'ospite non passa al PC
        self.assertEqual(self.op(osp, op="tv", visto=0)[0]["modo"], "tv")
        self.assertEqual(self.op(osp, per="pc", **c)[0]["perche"], "cambiato")
        self.assertEqual(self.op(tel, op="tv", visto=0)[0]["modo"], "pc")
        self.assertEqual(len(fatti), 1)
        vecchio, T.GETTONE = T.GETTONE, os.path.join(self.d, "permesso")
        open(T.GETTONE, "w").close()
        self.p.telecomando(False)
        self.assertFalse(os.path.exists(T.GETTONE) or self.p.conf["telecomando"] or self.p.mani.chi)
        T.GETTONE = vecchio

    def icona(self, tel):
        i, k = self.op(tel, op="icona")[0]["codice"].split(".")
        return i, P.unb64(k)

    def test_icona_dura(self):
        """Il codice dell'icona sopravvive a un riavvio; dopo il primo uso rientra solo con «Consenti»."""
        tel, _ = self.telefono()
        c = self.icona(tel)
        self.assertEqual(self.icona(tel), c)                                    # sempre lo stesso: l'icona già aggiunta resta buona
        self.p.conf["dispositivi"] = json.loads(json.dumps(self.p.conf["dispositivi"]))
        with open(P.CONF) as f:
            self.assertEqual(json.load(f)["dispositivi"][0]["icona"]["id"], c[0])
        d = self.p.conf["dispositivi"][0]
        self.assertEqual(self.chiedi(c, {"op": "abbina"})[0]["id"], tel[0])
        self.assertLessEqual(d["icona"]["libera"] - time.time(), 120)
        d["icona"]["libera"] = 0
        self.p.consenti("icona-" + d["id"])                                     # nessuno l'ha chiesto: non apre niente
        self.assertEqual(self.chiedi(c, {"op": "abbina"})[0], {"attesa": True})
        n = len(self.eventi)
        self.chiedi(c, {"op": "abbina", "chiedi": True})
        self.chiedi(c, {"op": "abbina", "chiedi": True})
        self.assertEqual(self.eventi[n:], [{"tipo": "consenti", "da": d["nome"], "id": "icona-" + d["id"], "icona": True}])      # una scheda, non dieci
        self.p.consenti("icona-" + d["id"])
        self.assertEqual(P.unb64(self.chiedi(c, {"op": "abbina"})[0]["k"]), tel[1])
        self.p.conf["reti"] = []
        self.assertEqual(self.chiedi(c, {"op": "abbina"}), 403)                 # mai fuori dalla rete di casa

    def test_stesso_telefono(self):
        """Inquadrare di nuovo non crea un doppione; una risposta persa si può richiedere, ma solo dalla stessa pagina."""
        def codice(**k):
            i, c = self.p.codice(False, None, True, **k).split("#a=")[1].split(".")
            return i, P.unb64(c)
        tel, _ = self.telefono()
        d = self.p.conf["dispositivi"][0]
        d["fermo"] = True
        gia = {"id": d["id"], "k": d["chiave"]}
        c = codice(comanda=False)
        self.assertEqual(self.chiedi(c, {"op": "abbina", "gia": gia, "chi": "x"})[0]["id"], tel[0])
        self.assertTrue(d["fermo"] and not d["comanda"])
        self.assertEqual(self.chiedi(c, {"op": "abbina", "chi": "x"})[0]["id"], tel[0])
        self.assertEqual(self.chiedi(c, {"op": "abbina", "chi": "y"}), 410)
        self.assertEqual(self.chiedi(c, {"op": "abbina"}), 410)
        self.assertEqual(len(self.p.conf["dispositivi"]), 1)
        self.chiedi(codice(), {"op": "abbina", "gia": dict(gia, k="sbagliata"), "chi": "x"})
        self.assertEqual(len(self.p.conf["dispositivi"]), 2)                    # chi non sa la chiave è un telefono nuovo

    def test_icona(self):
        """L'icona sulla schermata Home è lo stesso telefono: stesso nome, niente doppione."""
        tel, _ = self.telefono()
        i, k = self.op(tel, op="icona")[0]["codice"].split(".")
        r, _x = self.chiedi((i, P.unb64(k)), {"op": "abbina"})
        self.assertEqual((r["id"], P.unb64(r["k"])), (tel[0], tel[1]))
        self.assertEqual(len(self.p.conf["dispositivi"]), 1)
        self.p.codice(False)                                                    # un codice nuovo per un altro telefono non lo cancella
        self.assertEqual(self.chiedi((i, P.unb64(k)), {"op": "abbina"})[0]["id"], tel[0])
        self.p.togli(tel[0])                                                    # tolto il telefono, muore anche il codice dell'icona
        self.assertEqual(self.chiedi((i, P.unb64(k)), {"op": "abbina"}), 410)

    def test_scollega(self):
        """«Scollega» ferma chi comanda finché dal PC non arriva «Consenti»; il telefono può solo chiedere."""
        class Mani:
            chi = ""

            def esegui(self, c, chi, vale):
                self.chi = chi
                return {"ok": True}

            def chiudi(self):
                self.chi = ""
        self.p.mani = Mani()
        self.p.conf["telecomando"] = True
        a, _ = self.telefono()
        b, _ = self.telefono()
        c = dict(op="comando", per="pc", tasto="Up")
        self.assertTrue(self.op(a, **c)[0]["ok"])
        self.p.scollega()
        self.assertEqual(self.op(a, **c)[0], {"ok": False, "perche": "fermo"})
        self.assertEqual(self.op(a, op="tv", visto=0)[0]["modo"], "fermo")
        self.assertTrue(self.op(b, **c)[0]["ok"])                                # l'altro non c'entra
        n = len(self.eventi)
        self.op(a, op="chiedi")
        self.op(a, op="chiedi")                                                  # insistere non riempie lo schermo
        self.assertEqual([e["tipo"] for e in self.eventi[n:]], ["consenti"])
        self.assertEqual(self.op(a, **c)[0]["perche"], "fermo")                   # chiedere non basta
        self.p.conf = json.load(open(P.CONF))                                    # nemmeno riavviare il servizio
        self.assertEqual(self.op(a, op="tv", visto=0)[0]["modo"], "fermo")
        self.p.consenti(a[0])
        self.assertTrue(self.op(a, **c)[0]["ok"])
        self.p.mani.chi = self.p.dispositivo(b[0])["nome"]                        # b sta entrando, l'ultimo comando riuscito era di a
        self.p.scollega()
        self.assertEqual([self.op(t, op="tv", visto=0)[0]["modo"] for t in (a, b)], ["pc", "fermo"])
        self.p.consenti(b[0])
        self.p.mani.chi = ""
        self.p.scollega()                                                        # nessuno in uso: si fermano tutti
        self.assertEqual([self.op(t, **c)[0]["perche"] for t in (a, b)], ["fermo", "fermo"])

    def test_chi_comanda(self):
        """Il permesso è per telefono, e accenderlo per uno non lo dà agli altri."""
        chiesto = []

        class Mani:
            chi = ""

            def permesso(self):
                chiesto.append(1)
                return True

            def esegui(self, c, chi, vale):
                return {"ok": True}

            def chiudi(self):
                self.chi = ""
        self.p.mani = Mani()
        a, _ = self.telefono()
        b, _ = self.telefono()
        modo = lambda t: self.op(t, op="tv", visto=0)[0]["modo"]
        self.p.comanda(a[0], True)
        self.assertEqual((modo(a), modo(b), len(chiesto)), ("pc", "spento", 1))
        self.assertEqual(self.op(b, op="comando", per="pc", tasto="Up")[0], {"ok": False, "perche": "spento"})
        self.p.conf["attivo"] = False                                            # a collegamento spento non cambia niente di nascosto
        self.p.comanda(b[0], True)
        self.p.conf["attivo"] = True
        self.assertEqual((modo(a), modo(b)), ("pc", "spento"))
        self.p.comanda(b[0], True)
        self.p.comanda(a[0], False)
        self.assertEqual((modo(a), modo(b), len(chiesto)), ("spento", "pc", 1))
        i, k = self.p.codice(False, comanda=False).split("#a=")[1].split(".")
        r, _x = self.chiedi((i, P.unb64(k)), {"op": "abbina"})
        self.assertFalse(self.p.dispositivo(r["id"])["comanda"])
        del self.p.dispositivo(b[0])["comanda"]                                  # i telefoni abbinati prima di «Telefono»
        self.assertEqual(modo(b), "pc")

    def test_mandati(self):
        """I file scelti sul PC aspettano il telefono e spariscono dall'attesa quando li ha presi tutti."""
        tel, _ = self.telefono()
        f = os.path.join(self.d, "vacanze.pdf")
        open(f, "wb").write(b"x" * 10)
        self.p.offri([f, f, "/non/esiste", "relativo", 3])
        self.assertEqual(self.op(tel, op="tv", visto=0)[0]["mandati"], 1)
        m = self.op(tel, op="guarda")[0]["mandati"]
        self.assertEqual([(x["nome"], x["peso"]) for x in m], [("vacanze.pdf", 10)])
        self.assertEqual(self.op(tel, op="prendi", file=m[0]["id"], da=0)[1], b"x" * 10)
        self.assertEqual(self.op(tel, op="tv", visto=0)[0]["mandati"], 0)
        P.appunti = lambda: self.fail("i file scelti arrivano da soli, gli appunti no")
        self.p.offri([f])
        r = self.op(tel, op="guarda", solo=True)[0]
        self.assertNotIn("testo", r)
        self.p.ritira()                                                          # «Annulla»: anche il codice già dato non vale più
        self.assertIn("errore", self.op(tel, op="prendi", file=r["mandati"][0]["id"], da=0)[0])
        vuoto = os.path.join(self.d, "vuoto.txt")
        open(vuoto, "w").close()
        self.p.offri([vuoto])
        k = self.op(tel, op="guarda", solo=True)[0]["mandati"][0]["id"]
        self.assertEqual(self.op(tel, op="prendi", file=k, da=0)[1], b"")
        self.assertEqual(self.p.mandati, [])

    def test_mandati_a_uno(self):
        """Un file per un telefono lo vede solo lui; se il telefono viene tolto, il file non passa a un altro."""
        a, _ = self.telefono()
        b, _ = self.telefono()
        f = os.path.join(self.d, "solo-tuo.pdf")
        open(f, "wb").write(b"x" * 10)
        self.assertTrue(self.p.offri([f], a[0]))
        self.assertEqual(self.op(b, op="tv", visto=0)[0]["mandati"], 0)
        self.assertEqual(self.op(b, op="guarda", solo=True)[0]["mandati"], [])
        m = self.op(a, op="guarda", solo=True)[0]["mandati"]
        self.assertEqual(self.op(a, op="prendi", file=m[0]["id"], da=0)[1], b"x" * 10)
        self.assertEqual(self.p.mandati, [])
        self.p.offri([f], a[0])
        self.p.togli(a[0])
        self.assertEqual(self.p.mandati, [])
        self.assertFalse(self.p.offri([f], a[0]))
        self.assertEqual(self.op(b, op="tv", visto=0)[0]["mandati"], 0)

    def test_passi(self):
        from tools import telecomando as T
        self.assertEqual(T.passi({"testo": "è€\n"}), [("tasto", 0xe8), ("tasto", 0x010020ac), ("tasto", 0x20)])      # l'a capo non preme Invio
        self.assertEqual(T.passi({"tasto": "F4", "volume": "9", "dx": True, "dy": "3", "scorri": float("nan"), "cancella": -2, "clic": 1}), [])
        self.assertEqual(len(T.passi({"cancella": 10 ** 9})), 500)
        self.assertEqual(T.passi({"dx": 1e9})[0][:2], ("muovi", 1080.0))
        self.assertEqual(T.passi({"cancella": 1, "testo": "a"}), [("tasto", T.CANCELLA), ("tasto", 97)])

    def test_segreto(self):
        tel, _ = self.telefono()
        vero, P.comando_pronto = P.comando_pronto, lambda: ""
        self.addCleanup(setattr, P, "comando_pronto", vero)
        self.assertEqual(self.op(tel, op="condividi", guarda=True)[0], {"comando": ""})
        self.assertFalse(any(d.get("segreto") for d in self.p.conf["dispositivi"]))
        s = self.op(tel, op="condividi")[0]["segreto"]
        via = "/p/" + s
        self.assertEqual(self.http("GET", via), (200, b"dal PC"))
        self.assertEqual(self.http("GET", "/p/" + "a" * 32)[0], 403)
        self.http("POST", via, b"\xff\xd8\xff\xe0foto", {"Content-Type": "image/jpeg"})
        self.assertTrue(os.listdir(P.cartella())[0].endswith(".jpg"))

        def modulo(testo, nome, corpo):
            return (b'--ZZ\r\nContent-Disposition: form-data; name="testo"\r\n\r\n' + testo + b'\r\n--ZZ\r\nContent-Disposition: form-data; name="file"; filename="'
                    + nome + b'"\r\nContent-Type: image/heic\r\n\r\n' + corpo + b"\r\n--ZZ--\r\n")
        t = {"Content-Type": "multipart/form-data; boundary=ZZ"}
        self.http("POST", via, modulo(b"IMG_1", b"IMG_1.HEIC", b"a\r\nb--"), t)
        self.assertEqual(open(os.path.join(P.cartella(), "IMG_1.HEIC"), "rb").read(), b"a\r\nb--")
        self.http("POST", via, modulo(b"https://b.it/x", b"pagina.html", b"<html>"), t)
        self.http("POST", via, modulo(b"due parole", b"due parole.txt", b"due parole"), t)
        self.assertEqual(self.copiati, ["https://b.it/x", "due parole"])
        self.assertEqual(len(os.listdir(P.cartella())), 2)
        P.appunti = lambda: {"tipo": "segreto"}
        self.assertNotIn(b"dal PC", self.http("GET", via)[1])
        self.p.togli(tel[0])
        self.assertEqual(self.http("GET", via)[0], 403)
        self.assertEqual(self.op(tel, op="guarda"), 410)

    def test_fuori_casa(self):
        tel, _ = self.telefono()
        self.assertEqual(self.http("GET", "/", None, {"Host": "cattivo.it"})[0], 403)
        self.assertEqual(self.http("GET", "/../ponte.py")[0], 404)
        self.assertEqual(self.http("GET", "/")[0], 200)
        self.p.conf["reti"] = []
        self.assertEqual(self.op(tel, op="guarda"), 403)
        self.p.aggiorna_rete()
        self.assertEqual(self.p.server, {})

    def test_spento_ma_tv(self):
        tel, _ = self.telefono()
        self.p.conf["attivo"] = False
        self.assertEqual(self.op(tel, op="guarda"), 403)
        self.assertEqual(self.op(tel, op="tv", visto=0)[0]["aperta"], False)

    def test_roba_storta(self):
        for b in (b"", b"x" * 20, os.urandom(500), b"0" * 16 + os.urandom(80)):
            self.assertIn(self.http("POST", "/c", b)[0], (403, 410))
        self.assertEqual(self.http("POST", "/c", b"x", {"Content-Length": "99999999999"})[0], 403)
        tel, _ = self.telefono()
        self.assertEqual(self.op(tel, b"12345", op="file", file="a", nome="a", peso=3, da=0), 403)
        self.assertEqual(self.http("GET", "/")[0], 200)


if __name__ == "__main__":
    unittest.main()
