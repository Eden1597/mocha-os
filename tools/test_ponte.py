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
        js = open(os.path.join(QUI, "telefono/cifra.js")).read()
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

    def test_webcam(self):
        """La pagina della webcam sta in https sulla stessa porta; il suo codice non crea un secondo telefono; niente webcam per gli ospiti."""
        import ssl
        from tools import webcam as W
        vecchio, P.CERTO = P.CERTO, os.path.join(self.d, "c.pem")
        disp, W.dispositivo = W.dispositivo, lambda: "/dev/finto"
        popen, segno = P.subprocess.Popen, P.segno_webcam
        P.segno_webcam = lambda: os.path.join(self.d, "segno")
        try:
            tel, _ = self.telefono()
            url = self.p.codice_webcam(tel[0])
            self.assertTrue(url.startswith("https://prova.local:%d/webcam#a=" % P.PORTA))
            c = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            c.check_hostname, c.verify_mode = False, ssl.CERT_NONE
            h = http.client.HTTPSConnection(IP, P.PORTA, timeout=10, context=c)
            for via in ("/webcam", "/webcam.js", "/cifra.js"):                      # più richieste sulla stessa connessione
                h.request("GET", via)
                r = h.getresponse()
                self.assertEqual((r.status, bool(r.read())), (200, True))
            self.assertEqual(self.http("GET", "/")[0], 200)
            self.assertEqual(os.stat(P.CERTO).st_mode & 0o777, 0o600)
            self.assertTrue(P.certificato_vale(open(P.CERTO, "rb").read(), "prova.local"))
            self.assertFalse(P.certificato_vale(open(P.CERTO, "rb").read(), "altro.local"))
            i, k = url.split("#a=")[1].split(".")
            r, _ = self.chiedi((i, P.unb64(k)), {"op": "abbina", "chi": "x"})
            self.assertEqual(len(self.p.conf["dispositivi"]), 1)
            self.assertNotEqual((r["id"], P.unb64(r["k"])), (tel[0], tel[1]))        # una chiave sua, che apre solo la webcam
            pag = [r["id"], P.unb64(r["k"])]
            pag.append(self.chiedi(pag, {"op": "ciao"})[0]["s"])
            for op in ("testo", "guarda", "file", "prendi", "condividi", "icona", "comando", "tv", "webcam-accesso"):
                self.assertEqual(self.op(pag, op=op), 403)
            self.assertEqual(self.op(tel, op="webcam-accesso")[0], {"id": r["id"], "k": r["k"]})
            self.assertEqual(self.p.codice_webcam(pag[0]), "")
            intero, tel = tel, pag
            self.assertEqual(self.chiedi((i, P.unb64(k)), {"op": "abbina", "chi": "y"}), 410)
            self.assertEqual(self.p.codice_webcam("inventato"), "")
            finto = ("import sys, json\nfor r in sys.stdin:\n m = json.loads(r)\n if 'sdp' in m: print(json.dumps({'sdp': 'R' + m['sdp']}), flush=True); "
                     "print(json.dumps({'stato': 'immagini'}), flush=True)\n if m.get('fine'): break\n")
            P.subprocess.Popen = lambda a, **k: popen([sys.executable, "-c", finto], **k) if "webcam-motore" in a else popen(a, **k)
            self.p._codec = "VP8"
            self.assertEqual(self.op(tel, op="webcam", fa="inizia", pagina="p", sdp="O")[0], {"sdp": "RO"})
            for _ in range(50):
                s = self.op(tel, op="webcam", fa="stato", pagina="p")[0]
                if s["vivo"]:
                    break
                time.sleep(0.05)
            self.assertTrue(s["mia"] and s["vivo"])
            self.assertEqual(self.eventi[-1]["tipo"], "webcam")
            self.assertFalse(self.op(tel, op="webcam", fa="stato", pagina="altra")[0]["mia"])
            s = self.op(tel, op="webcam", fa="scegli", pagina="p", camera="anteriore", sfoca=True)[0]
            self.assertEqual((s["camera"], s["sfoca"]), ("anteriore", True))
            self.op(tel, op="webcam", fa="scegli", pagina="p", camera="../x", sfoca="si")
            self.assertEqual(self.p.webcam_scelte(), {"camera": "anteriore", "sfoca": True})
            p = self.p.cam["p"]
            self.assertTrue(os.path.exists(P.segno_webcam()))
            self.p.togli(intero[0])                                               # telefono tolto: smette subito di fare da webcam
            self.assertIsNotNone(p.poll())
            self.assertIsNone(self.p.cam)
            self.assertFalse(os.path.exists(P.segno_webcam()))
            self.assertEqual(self.op(tel, op="webcam", fa="stato"), 410)

            class Tv:
                def manda(self, m):
                    return True
            self.p.tv_cambia(Tv(), {})
            osp, _ = self.telefono(True)
            self.assertEqual(self.op(osp, op="webcam", fa="inizia", sdp="O"), 403)
        finally:
            P.CERTO, W.dispositivo, P.subprocess.Popen = vecchio, disp, popen
            self.p.webcam_ferma()
            P.segno_webcam = segno

    def test_webcam_solo_in_casa(self):
        from tools import webcam as W
        s = "v=0\r\na=candidate:1 1 UDP 1 192.168.1.5 5000 typ host\r\na=candidate:2 1 UDP 1 8.8.8.8 5000 typ srflx raddr 0.0.0.0 rport 0\r\na=candidate:3 1 udp 1 8.8.8.8 5 typ host\r\na=candidate:4 1 udp 1 x.local 5 typ host\r\n"
        self.assertEqual([r.split()[0][-1] for r in W.candidati_utili(s).split("\r\n") if "candidate" in r], ["1", "4"])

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
        for nome in ("Lista è #1 100%.md", "strano.qwxyz"):                      # estensioni che il sistema può non riconoscere
            f = os.path.join(self.d, nome)
            open(f, "wb").write(b"# ciao")
            self.p.offri([f])
            m = self.op(tel, op="guarda", solo=True)[0]["mandati"]
            self.assertEqual([x["nome"] for x in m], [nome])
            self.assertEqual(self.op(tel, op="prendi", file=m[0]["id"], da=0)[1], b"# ciao")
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


# Apre la finestra «Telefono» vera, fuori schermo e con un servizio finto, e ci lascia sopra dei file come fa Dolphin. Stampa ciò che arriva al servizio.
LASCIA = r"""
import json, os, sys
sys.path.insert(0, sys.argv[1])
from PySide6.QtCore import QObject, QTimer, QMimeData, QUrl, QPointF, QPoint, Qt, QCoreApplication, QEvent, Signal, Slot
from PySide6.QtGui import QDragEnterEvent, QDragMoveEvent, QDropEvent, QGuiApplication, QMouseEvent
from tools import ponte as P, telefono
come, file = sys.argv[2], sys.argv[3:]
KC = {"id": "", "nome": "", "tipo": "", "qui": False, "batteria": -1, "carica": False, "android": False}
T = {"motore": True, "puoInstallare": True, "abbinato": True, "nome": "iPhone", "qui": True, "batteria": 82, "messaggi": True, "contatti": True, "permesso": True,
     "audio": "pc", "bloccato": False, "acceso": True, "schermo": True, "aperto": False, "scrcpy": True, "kc": KC}
class Tel(QObject):
    stato = Signal("QVariantMap"); conversazioni = Signal("QVariantList"); contatti = Signal("QVariantList"); esito = Signal(str, bool)
    mandato = Signal(bool); abbina = Signal("QVariantMap"); android = Signal("QVariantMap"); apri = Signal(str, str)
    @Slot()
    def pronta(self): QTimer.singleShot(100, lambda: self.stato.emit(T))
    @Slot()
    def aggiorna(self): pass
    def chiudi(self): pass
STATO = {"op": "stato", "attivo": True, "reti": ["Casa"], "porta": True, "rete": "Casa", "scelta": True, "qui": True, "usa": "", "mandati": 0, "telecomando": True,
         "chiede": False, "dispositivi": [{"id": "a", "nome": "iPhone", "mandati": 0, "quando": "20/12", "condividi": True, "comanda": True, "fermo": False, "qui": True}]}
def guasto(*e): sys.__excepthook__(*e); os._exit(1)
sys.excepthook = guasto
def cerca(i, che):
    if che(i) and i.isVisible(): return i
    for c in i.childItems():
        r = cerca(c, che)
        if r: return r
def dillo(m): print(json.dumps(m, ensure_ascii=False), flush=True)
def prova():
    w = next(w for w in QGuiApplication.topLevelWindows() if w.isVisible())
    i = cerca(w.contentItem(), lambda i: i.property("text") == "Trascina qui un file")
    p = i.mapToScene(QPointF(i.width() / 2, i.height() / 2))
    L, N = Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier
    if come == "trascina":
        m = QMimeData(); m.setUrls([QUrl.fromLocalFile(f) for f in file])
        for e in (QDragEnterEvent(p.toPoint(), Qt.CopyAction, m, L, N), QDragMoveEvent(p.toPoint(), Qt.CopyAction, m, L, N), QDropEvent(p, Qt.CopyAction, m, L, N)):
            QCoreApplication.sendEvent(w, e)
    else:
        for t in (QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonRelease):
            QCoreApplication.sendEvent(w, QMouseEvent(t, p, p, L, L, N))
    def fine():
        t = [x for x in ("File pronto", "File pronti", "Posso mandare solo file", "Non trovo") if cerca(w.contentItem(), lambda i: str(i.property("text") or "").startswith(x))]
        dillo({"op": "scritta", "testo": t}); os._exit(0)
    QTimer.singleShot(1500, fine)
class Filo:
    def __init__(self, riceve, all_inizio=()): self.riceve, self.via = riceve, False
    def manda(self, m):
        if m["op"] == "stato":
            self.riceve(STATO)
            if not self.via: self.via = True; QTimer.singleShot(1200, prova)
        else: dillo(m)
P.Filo, telefono.gia_aperta, telefono.crea = Filo, lambda *a: False, lambda *a: Tel()
P.finestra()
"""


class Finestra(unittest.TestCase):
    """I file lasciati sulla finestra, o scelti con il clic, arrivano davvero al servizio."""
    def lascia(self, come, *file):
        d = tempfile.mkdtemp()
        os.makedirs(d + "/bin")
        with open(d + "/bin/kdialog", "w") as f:                                # la scelta dei file, già fatta
            f.write("#!/bin/sh\ncat <<'X'\n%s\nX\n" % "\n".join(file))
        os.chmod(d + "/bin/kdialog", 0o755)
        os.makedirs(d + "/run", 0o700)
        env = dict({k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY")}, HOME=d, XDG_RUNTIME_DIR=d + "/run", XDG_CONFIG_HOME=d + "/.config",
                   XDG_CACHE_HOME=d + "/.cache", XDG_DATA_HOME=d + "/.local/share", QT_QPA_PLATFORM="offscreen", MT_NOMON="1", PATH=d + "/bin:" + os.environ["PATH"],
                   DBUS_SESSION_BUS_ADDRESS="unix:path=/non/esiste")
        r = subprocess.run([sys.executable, "-c", LASCIA, QUI, come, *file], env=env, capture_output=True, text=True, timeout=20)
        m = [json.loads(x) for x in r.stdout.splitlines() if x.startswith("{")]
        self.assertTrue(m, r.stderr[-1500:])
        return m

    def nomi(self):
        d = os.path.join(tempfile.mkdtemp(), "Mocha Glass – perché è così")
        os.makedirs(d)
        ff = [os.path.join(d, n) for n in ("appunti.md", "Lista è #1 100%.md", "strano.qwxyz", "senza estensione")]
        for f in ff:
            with open(f, "w") as fh:
                fh.write("ciao")
        return d, ff

    def test_trascina(self):
        d, ff = self.nomi()
        m = self.lascia("trascina", *ff, d)                                     # la cartella in mezzo si salta
        self.assertEqual(m[0], {"op": "offri", "file": ff, "a": "a"})
        self.assertEqual(m[-1]["testo"], ["File pronti"])
        self.assertEqual(self.lascia("trascina", ff[0])[-1]["testo"], ["File pronto"])

    def test_trascina_cartella(self):
        d, _ = self.nomi()
        self.assertEqual(self.lascia("trascina", d), [{"op": "scritta", "testo": ["Posso mandare solo file"]}])
        self.assertEqual(self.lascia("trascina", d + "/sparito.md"), [{"op": "scritta", "testo": ["Non trovo"]}])

    def test_clic(self):
        _, ff = self.nomi()
        m = self.lascia("clic", *ff)
        self.assertEqual(m[0], {"op": "offri", "file": ff, "a": "a"})


if __name__ == "__main__":
    unittest.main()
