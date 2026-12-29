"""Prove della finestra «Telefono»: niente telefono vero, niente BlueFerry vero."""
import json
import os
import stat
import subprocess
import sys
import tempfile
_PROVE = tempfile.TemporaryDirectory(prefix="mocha-prove-"); tempfile.tempdir = _PROVE.name      # si svuota da sola alla fine
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools import telefono as T  # noqa: E402

FINTO_ADB = '''#!/bin/bash
D="$FINTO"
case "$1 $2" in
  "mdns services") echo "List of discovered mdns services"; cat "$D/servizi" 2>/dev/null ;;
  "pair "*) [ "$3" = "$(cat "$D/chiave")" ] && { echo "Successfully paired to $2"; printf 'adb-X\\t_adb-tls-connect._tcp\\t192.168.1.9:41000\\n' > "$D/servizi"; } || echo "Failed" ;;
  "connect "*) echo "$2" > "$D/collegato"; echo "connected to $2" ;;
  "devices "*) echo "List of devices attached"; [ -f "$D/permesso" ] && printf 'USB1\\tunauthorized\\n'; [ -f "$D/collegato" ] && printf '%s\\tdevice\\n' "$(cat "$D/collegato")" ;;
esac
'''
FINTO_BF = '''#!/usr/bin/env python3
import json, os, sys
def di(**k): print(json.dumps(k), flush=True)
D = os.environ["FINTO"]
def c(n): return os.path.exists(D + "/" + n)
if sys.argv[1] == "pairing-devices-json":
    if c("tolto") and not c("lontano"): os.remove(D + "/tolto")          # una ricerca nuova lo ritrova
    print(json.dumps([] if c("tolto") else [{"mac": "AA:BB:CC:DD:EE:FF", "name": "iPhone di Prova"}])); sys.exit()
open(D + "/argomenti", "a").write(" ".join(sys.argv[1:]) + "\\n")
if sys.argv[1] == "pairing-forget":
    di(event="confirmation", purpose="forget")
    if sys.stdin.readline().strip() != "yes": sys.exit(2)
    open(D + "/tolto", "w").close(); di(ok=True); sys.exit()
if "--replace-saved-mac" in sys.argv and sys.argv[sys.argv.index("--replace-saved-mac") + 1] == sys.argv[2]: open(D + "/tolto", "w").close()
di(event="confirmation", passkey="", purpose="bind")
if sys.stdin.readline().strip() != "yes": di(ok=False, error="x"); sys.exit(2)
if c("tolto"): di(ok=False, error="no longer available; scan again"); sys.exit(2)
di(event="confirmation", passkey="012345")
si = sys.stdin.readline().strip() == "yes"
di(ok=si, **({} if si else {"error": "x"})); sys.exit(0 if si else 2)
'''


def filo(chiave="a", **k):
    return dict({"key": chiave, "name": "Anna", "is_group": False, "reply_ready": True, "unread": True,
                 "messages": [{"handle": "h1", "address": "+39000", "body": "Ciao\n  come va", "timestamp": "2026-12-23T08:00:00+01:00", "outgoing": False, "sender": ""}]}, **k)


class Base(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.addCleanup(__import__("shutil").rmtree, self.d)
        for n, t in (("adb", FINTO_ADB), ("blueferry", FINTO_BF)):
            p = os.path.join(self.d, n)
            with open(p, "w") as f:
                f.write(t)
            os.chmod(p, os.stat(p).st_mode | stat.S_IXUSR)
        m = mock.patch.dict(os.environ, {"PATH": self.d + ":" + os.environ["PATH"], "FINTO": self.d, "XDG_CONFIG_HOME": self.d + "/conf"})
        m.start()
        self.addCleanup(m.stop)

    def scrivi(self, nome, testo):
        p = os.path.join(self.d, nome)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as f:
            f.write(testo)


class Messaggi(Base):
    def test_conversazioni(self):
        g = filo("g", is_group=True, name="", messages=[dict(filo()["messages"][0], outgoing=True, handle="h2")])
        with mock.patch.object(T, "bf", return_value=json.dumps([filo(), g, filo("v", messages=[])])):
            a, b, c = T.conversazioni()
        self.assertEqual((a["ultimo"], a["nuovi"], a["risponde"], a["messaggi"][0]["segno"]), ("Ciao come va", True, True, "h1"))
        self.assertEqual((b["nome"], b["ultimo"], b["risponde"]), ("Sconosciuto", "Tu: Ciao come va", False))      # ai gruppi non si risponde da qui
        self.assertEqual(c["ultimo"], "")

    def test_frasi(self):
        self.assertIn("Non so se è partito", T.frase(T.Guasto("SendOutcomeUnknown")))
        self.assertIn("Riprova", T.frase(T.Guasto("Failed")))
        for t in ("", "NoReply", "Disconnected"):              # tempo scaduto o BlueFerry caduto: può essere partito
            self.assertIn("Non so se è partito", T.frase(T.Guasto(t)))

    def test_riassunto_su_una_riga(self):
        """Un nome o un messaggio a capo non deve inventare altre voci nelle Impostazioni rapide."""
        i = {"motore": True, "abbinato": True, "nome": "iPhone\nwifi=x", "qui": True, "batteria": 80, "messaggi": True}
        with mock.patch.object(T, "iphone", return_value=i), mock.patch.object(T, "kdeconnect", return_value={"id": "", "nome": "", "tipo": "", "qui": False, "batteria": -1, "carica": False, "android": False}), \
                mock.patch.object(T, "bf", return_value=json.dumps([filo(name="A\nbt=off")])):
            r = T.riassunto()
        self.assertFalse([v for v in r.values() if "\n" in str(v)])
        self.assertEqual((r["telnuovi"], r["telbat"], r["teltesto"]), (1, 80, "Ciao come va"))


class Iphone(Base):
    def test_mai_abbinato(self):
        with mock.patch.object(T, "bf", side_effect=AssertionError("non deve chiamare")):
            self.assertFalse(T.iphone()["abbinato"])

    def test_stato(self):
        self.scrivi("conf/blueferry/local.env", "BLUEFERRY_MAC=AA:BB:CC:DD:EE:FF\n")
        s = {"bredr": True, "map": False, "pbap": True, "phone_battery_level": 55, "storage_state": "ready", "verified_iphone_setup": ["message-notifications"], "phone_audio_route": "pc"}
        with mock.patch.object(T, "bf", return_value=json.dumps(s)), mock.patch.object(T, "_nome_bluetooth", return_value="iPhone"):
            i = T.iphone()
            self.assertTrue(i["qui"] and i["contatti"] and i["permesso"] and not i["messaggi"] and i["batteria"] == 55 and not i["bloccato"])
        with mock.patch.object(T, "bf", side_effect=T.Guasto("ServiceUnknown")), mock.patch.object(T, "_nome_bluetooth", return_value="iPhone"):
            i = T.iphone()
            self.assertTrue(i["abbinato"] and not i["qui"] and i["batteria"] == -1)


class Android(Base):
    def test_solo_il_codice_mostrato(self):
        """Si abbina solo il telefono che ha inquadrato questo codice, non un altro nella rete."""
        nome, chiave, url = T.codice_adb()
        self.assertEqual(url, "WIFI:T:ADB;S:%s;P:%s;;" % (nome, chiave))
        self.scrivi("chiave", chiave)
        self.scrivi("servizi", "altro\t_adb-tls-pairing._tcp\t192.168.1.8:40000\n")
        self.assertEqual(T.aspetta_adb(nome, chiave, lambda: False, 0.05, 0.4), "")
        self.assertFalse(os.path.exists(self.d + "/collegato"))
        self.scrivi("servizi", nome + "\t_adb-tls-pairing._tcp\t192.168.1.9:40000\n")
        self.assertEqual(T.aspetta_adb(nome, chiave, lambda: False, 0.05, 5), "192.168.1.9:41000")

    def test_fermo_e_permesso(self):
        self.assertEqual(T.aspetta_adb("a", "b", lambda: True, 0.05, 5), "")
        self.scrivi("permesso", "")
        self.assertEqual(T.collega_adb()[0], "")
        self.assertIn("Consenti", T.collega_adb()[1])

    def test_righe_strane(self):
        self.assertEqual(T.servizi_adb("x\nnome _adb-tls-pairing._tcp ;rm\nn _adb-tls-pairing._tcp 1.2.3.4:5", "_adb-tls-pairing"), [("n", "1.2.3.4:5")])


class Finestra(Base):
    def setUp(self):
        super().setUp()
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
        from PySide6.QtCore import QCoreApplication
        self.app = QCoreApplication.instance() or QCoreApplication([])
        with mock.patch("threading.Thread"):
            self.t = T.crea()
        self.t._stato = lambda: None

    def aspetta(self, f):
        fine = time.monotonic() + 8
        while not f() and time.monotonic() < fine:
            self.app.processEvents()
            time.sleep(0.01)
        self.assertTrue(f())

    def fasi(self):
        v = []
        self.t.abbina.connect(lambda m: v.append(m))
        return v

    def test_abbinamento(self):
        self.scrivi("conf/blueferry/local.env", "BLUEFERRY_MAC=11:22:33:44:55:66\n")
        v = self.fasi()
        self.t.cercaTelefoni()
        self.aspetta(lambda: v and v[-1]["fase"] == "trovati")
        self.t.abbinaTelefono(v[-1]["telefoni"][0]["mac"])
        self.aspetta(lambda: v[-1]["fase"] == "codice")
        self.assertEqual(v[-1]["codice"], "012345")
        self.t.conferma(True)
        self.aspetta(lambda: v[-1]["fase"] == "permessi")
        self.assertIn("--replace-saved-mac 11:22:33:44:55:66", open(self.d + "/argomenti").read())

    def _riabbina(self, legato, salvato):
        if salvato:
            self.scrivi("conf/blueferry/local.env", "BLUEFERRY_MAC=AA:BB:CC:DD:EE:FF\n")
        v = self.fasi()
        with mock.patch.object(T, "legato", return_value=legato):
            self.t.abbinaTelefono("AA:BB:CC:DD:EE:FF")
            self.aspetta(lambda: v[-1]["fase"] in ("codice", "errore"))
        return v

    def test_lo_stesso_iphone_di_nuovo(self):
        """25/12/2026: riabbinare lo stesso iPhone lo cancellava e poi non lo trovava più."""
        for legato, salvato in ((True, True), (True, False), (False, True)):
            v = self._riabbina(legato, salvato)
            self.assertEqual(v[-1]["fase"], "codice", (legato, salvato))
            self.t.conferma(True)
            self.aspetta(lambda: v[-1]["fase"] == "permessi")
        self.assertNotIn("--replace-saved-mac", open(self.d + "/argomenti").read())

    def test_riabbinare_un_iphone_che_non_si_vede(self):
        self.scrivi("lontano", "")
        v = self._riabbina(True, True)
        self.assertEqual(v[-1]["fase"], "errore")
        self.assertIn("Dissocia", v[-1]["frase"])

    def test_avvisi_delle_app_restano_spenti(self):
        """L'abbinamento li riaccende: se la scelta è spenti, tornano spenti e il resto del file non cambia."""
        self.scrivi("conf/blueferry/local.env", "BLUEFERRY_MAC=AA:BB:CC:DD:EE:FF\nBLUEFERRY_ANCS_ENABLED=true\n")
        env = self.d + "/conf/blueferry/local.env"
        with mock.patch.object(T.subprocess, "run") as r:
            T.rispetta_avvisi()
            self.assertIn("ENABLED=true", open(env).read())
            self.scrivi("conf/mochaglass/iphone-avvisi-spenti", "")
            T.rispetta_avvisi()
            T.rispetta_avvisi()
            self.assertEqual(r.call_count, 1)                  # riavvia BlueFerry una volta sola
        self.assertEqual(open(env).read(), "BLUEFERRY_MAC=AA:BB:CC:DD:EE:FF\nBLUEFERRY_ANCS_ENABLED=false\n")

    def test_codice_diverso(self):
        v = self.fasi()
        self.t.abbinaTelefono("AA:BB:CC:DD:EE:FF")
        self.aspetta(lambda: v[-1]["fase"] == "codice")
        self.t.conferma(False)
        self.aspetta(lambda: v[-1]["fase"] == "errore")

    def test_indietro_e_di_nuovo(self):
        """Tornare indietro a metà chiude l'abbinamento, non mostra errori e si può ricominciare."""
        v = self.fasi()
        self.t.abbinaTelefono("AA:BB:CC:DD:EE:FF")
        self.aspetta(lambda: v[-1]["fase"] == "codice")
        p = self.t.aiuto
        self.t.fermaAbbina()
        self.aspetta(lambda: p.poll() is not None)
        self.t.abbinaTelefono("AA:BB:CC:DD:EE:FF")
        self.aspetta(lambda: v[-1]["fase"] == "codice" and self.t.aiuto)
        self.t.conferma(True)
        self.aspetta(lambda: v[-1]["fase"] == "permessi")
        self.assertNotIn("errore", [x["fase"] for x in v])

    def test_schermo_android_che_si_chiude(self):
        v = []
        self.t.android.connect(v.append)
        for corpo, fase in (("exit 1", "errore"), ("sleep 1", "aperto")):
            self.scrivi("scrcpy", "#!/bin/sh\n" + corpo + "\n")
            os.chmod(self.d + "/scrcpy", 0o755)
            with mock.patch.object(T, "ATTESA_SCRCPY", 0.3):
                self.t._apri_android("x")
            self.assertEqual(v[-1]["fase"], fase)

    def test_un_messaggio_non_partito_si_dice(self):
        e, m = [], []
        self.t.esito.connect(lambda f, ok: e.append((f, ok)))
        self.t.mandato.connect(m.append)
        with mock.patch.object(T, "bf", side_effect=T.Guasto("SendOutcomeUnknown")) as b:
            self.t.rispondi("k", "ciao")
            self.aspetta(lambda: e and m)
            self.assertEqual(b.call_count, 1)                 # mai due volte
        self.assertEqual((m, e[0][1]), ([False], False))


class MandaFile(unittest.TestCase):
    def test_pronti_solo_se_si_possono_prendere(self):
        from tools import ponte
        pieno = {"attivo": True, "qui": True, "porta": True, "dispositivi": [{"id": "a", "nome": "iPhone"}]}
        for s, ok in ((pieno, True), (dict(pieno, attivo=False), False), (dict(pieno, dispositivi=[]), False), ({}, False)):
            with mock.patch.object(ponte, "chiedi_stato", return_value=s), mock.patch.object(ponte, "ordina", return_value=0) as o, mock.patch.object(ponte.subprocess, "run") as r:
                self.assertEqual(ponte.manda_file([__file__]) == 0, ok)
                self.assertEqual(o.called, ok)
                self.assertEqual("File pronto" in r.call_args[0][0], ok)


class UnaSola(unittest.TestCase):
    def test_seconda_apertura_e_avviso(self):
        """Su un bus a parte: il secondo avvio e il tocco su un avviso arrivano alla finestra già aperta."""
        prova = r'''
import os, sys, time
sys.path.insert(0, %r)
from tools import telefono as T
from PySide6.QtCore import QCoreApplication
app = QCoreApplication([])
assert not T.gia_aperta("messaggi", "")
t = T.crea(); v = []
t.apri.connect(lambda a, b: v.append((a, b)))
T.conversazioni = lambda *a: [{"chiave": "k", "messaggi": [{"segno": "h1"}]}]
fine = time.monotonic() + 8
while not T.gia_aperta("collega", "") and time.monotonic() < fine: time.sleep(.05)
T.chiama(T.CLIENTE + ".Qt", "/io/weirdware/BlueFerry/Client", T.CLIENTE, "OpenMessage", "ss", ("h1", "tok"))
while len(v) < 2 and time.monotonic() < fine: app.processEvents(); time.sleep(.01)
print(sorted(v)); sys.stdout.flush(); os._exit(0)
''' % os.path.dirname(os.path.abspath(__file__))
        r = subprocess.run(["dbus-run-session", "--", sys.executable, "-c", prova], capture_output=True, text=True, timeout=40)
        self.assertEqual(r.stdout.strip(), "[('collega', ''), ('messaggi', 'k')]", r.stderr[-600:])


class Chiusura(Base):
    def test_un_lavoro_a_meta_non_tiene_vivo_il_programma(self):
        prova = "import sys, os, time; sys.path.insert(0, %r)\nfrom tools import telefono as T\nt = T.crea(); t._fai(time.sleep, 60); time.sleep(.3); t.chiudi(); os._exit(0)" % os.path.dirname(os.path.abspath(__file__))
        t = time.monotonic()
        subprocess.run(["dbus-run-session", "--", sys.executable, "-c", prova], timeout=20)
        self.assertLess(time.monotonic() - t, 10)


if __name__ == "__main__":
    unittest.main()
