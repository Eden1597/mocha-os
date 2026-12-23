"""Pagine di Impostazioni: ogni comando scrive e la pagina, riletta, mostra il valore nuovo.

Tutto in una cartella di preferenze finta. D-Bus e i comandi che toccano il PC vero sono finti: si annota solo la chiamata."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

FINTA = tempfile.mkdtemp(prefix="mocha-pagine-")
for k in ("CONFIG", "DATA", "CACHE"):
    os.environ["XDG_%s_HOME" % k] = os.path.join(FINTA, k.lower())
    os.makedirs(os.environ["XDG_%s_HOME" % k])
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["DBUS_SESSION_BUS_ADDRESS"] = "unix:path=/nessuno"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools.pagine import PAGINE, Costruttore, Errore, app, aspetto, base, energia, finestre, ingresso, rete, schermi, sistema, dispositivi  # noqa: E402
from tools import settings  # noqa: E402

LEGGONO = {"kwriteconfig6", "fc-list", "fc-scan", "locale", "xdg-mime"}
vero = subprocess.run
chiamate = []


def finto_run(cmd, *a, **k):
    if os.path.basename(cmd[0]) in LEGGONO:
        return vero(cmd, *a, **k)
    chiamate.append(list(cmd))
    return subprocess.CompletedProcess(cmd, 0, "", "")


def finto_bus(*a, **k):
    chiamate.append(["bus"] + [str(x) for x in a])
    return None


def setUpModule():
    subprocess.run = finto_run
    for m in (app, aspetto, base, energia, finestre, ingresso, rete, schermi, sistema, dispositivi):
        for n in ("bus",):
            if hasattr(m, n):
                setattr(m, n, finto_bus)
        for n in ("segnale", "metti"):
            if hasattr(m, n):
                setattr(m, n, lambda *a, **k: None)
        if hasattr(m, "proprieta"):
            m.proprieta = lambda *a, **k: {}
    sistema.subprocess = type("S", (), {"Popen": staticmethod(lambda *a, **k: chiamate.append(a[0])), "DEVNULL": None})


def tearDownModule():
    subprocess.run = vero
    shutil.rmtree(FINTA, ignore_errors=True)


def leggi(ident, cerca=""):
    b = Costruttore(cerca)
    PAGINE[ident]["f"](b)
    return b, {r["id"]: r for s in b.sezioni for r in s["righe"] if r["id"]}


DA_FILE = ["kcm_kwinoptions", "kcm_kwintabbox", "kcm_workspace", "kcm_animations", "kcm_kwin_effects", "kcm_kwinxwayland", "kcm_kwinscreenedges", "kcm_keyboard",
           "kcm_powerdevilprofilesconfig", "kcm_screenlocker", "kcm_smserver", "kcm_feedback", "kcm_kwallet", "kcm_notifications", "kcm_spellchecking", "kcm_plasmasearch",
           "kcm_soundtheme", "kcm_cursortheme", "kcm_nightlight", "kcm_recentFiles", "kcm_proxy", "kcm_device_automounter", "kcm_fonts", "kcm_regionandlang",
           "kcm_componentchooser", "kcm_filetypes", "kcm_autostart", "kcm_webshortcuts"]
SALTA = {"agg", "let"}          # aggiunte (non hanno un valore) e ciò che vive solo in D-Bus


class Rilettura(unittest.TestCase):
    def test_ogni_comando_si_rilegge(self):
        provati = 0
        for ident in DA_FILE:
            _, righe = leggi(ident)
            for rid in list(righe):
                b, ora = leggi(ident)               # le righe dipendono dai valori: si riparte da quelle di adesso
                r = ora.get(rid)
                if not r or rid in SALTA or r["tipo"] not in ("interruttore", "scelta", "cursore"):
                    continue
                if r["tipo"] == "interruttore":
                    nuovo = not r["valore"]
                elif r["tipo"] == "cursore":
                    nuovo = r["min"] + r["passo"] if r["valore"] != r["min"] + r["passo"] else r["min"] + 2 * r["passo"]
                else:
                    altri = [o["v"] for o in r["opzioni"] if o["v"] != r["valore"] and not o["t"].startswith(("Personalizzato", "Non scelt"))]
                    if not altri:
                        continue
                    nuovo = altri[-1]
                with self.subTest(pagina=ident, riga=rid, nuovo=nuovo):
                    b.az[rid](nuovo)
                    dopo = leggi(ident)[1].get(rid)
                    self.assertIsNotNone(dopo)
                    self.assertEqual(dopo["valore"], nuovo)
                    provati += 1
                    if r["tipo"] == "interruttore":     # e indietro
                        leggi(ident)[0].az[rid](not nuovo)
                        self.assertEqual(leggi(ident)[1][rid]["valore"], not nuovo)
        self.assertGreater(provati, 120)
        print("comandi provati:", provati)

    def test_tutte_le_pagine_si_leggono_e_hanno_un_posto(self):
        nel_menu = {i["id"] for c in settings.CATEGORIES for i in c["items"] if i["kind"] == "kcm"}
        for ident, p in PAGINE.items():
            leggi(ident)
            self.assertIn(ident, nel_menu, "%s non si raggiunge da nessuna categoria" % ident)
            self.assertTrue(p["titolo"] and p["sotto"])


class Pezzi(unittest.TestCase):
    def test_nmcli(self):
        self.assertEqual(rete.campi(r"*:Casa\:5G:70:WPA2:5180 MHz"), ["*", "Casa:5G", "70", "WPA2", "5180 MHz"])
        r = rete.reti_vicine([["", "Casa", "40", "WPA2", ""], ["*", "Casa", "30", "WPA2", ""], ["", "Bar", "90", "", ""], ["", "", "99", "", ""]])
        self.assertEqual([(x[0], x[1], x[3]) for x in r], [("Casa", 30, True), ("Bar", 90, False)])
        self.assertIn("Password sbagliata", rete.errore_nm("Error: Secrets were required, but not provided."))

    def test_password_mai_negli_argomenti(self):
        with self.assertRaises(Errore):
            rete.collega_nuova("Casa", "corta", "WPA2", "wlan0")
        for f in ("rete.py",):
            t = open(os.path.join(os.path.dirname(base.__file__), f)).read()
            self.assertNotRegex(t, r'nmcli\([^)]*"(password|802-11-wireless-security\.psk)", v')

    def test_password_hotspot(self):
        p = rete.password_nuova()
        self.assertRegex(p, r"^[a-km-np-z2-9]{4}(-[a-km-np-z2-9]{4}){2}$")

    def test_ini(self):
        g = base.leggi_ini("[A][B]\nk[$e]=$HOME/x\nk[it]=no\nn=1\\s2\n[C]\nz[$d]\n")
        self.assertEqual(g[("A", "B")], {"k": os.path.expanduser("~") + "/x", "n": "1 2"})

    def test_schermi(self):
        def o(n, x, w, acceso=True):
            return {"name": n, "enabled": acceso, "currentModeId": "1", "scale": 1, "rotation": 1, "priority": 1, "pos": {"x": x, "y": 0},
                    "modes": [{"id": "1", "size": {"width": w, "height": 1440}}]}
        a, z = o("A", 0, 2560), o("B", 2560, 2560)
        self.assertEqual(schermi.riaccosta([a, z], a, 1280), ["output.B.position.1280,0"])
        self.assertEqual(schermi.riaccosta([a, z], z, 1280), [])
        r = schermi.comandi_ritorno([a, dict(z, enabled=False)])
        self.assertIn("output.A.position.0,0", r)
        self.assertIn("output.B.disable", r)
        self.assertNotIn("output.B.enable", r)

    def test_scorciatoie(self):
        self.assertEqual(ingresso.scorciatoia_da({"key": 0x4A, "mod": 0x10000000}), 0x1000004A)
        self.assertEqual(ingresso.scorciatoia_da({"key": 0x01000031, "mod": 0}), 0x01000031)          # F2 da sola va bene
        for k, m in ((0x4A, 0), (0x4A, 0x02000000), (0x01000022, 0x10000000)):
            with self.assertRaises(Errore):
                ingresso.scorciatoia_da({"key": k, "mod": m})

    def test_avvio_automatico_non_cancella(self):
        d = os.path.join(os.environ["XDG_CONFIG_HOME"], "autostart")
        os.makedirs(d, exist_ok=True)
        f = os.path.join(d, "prova.desktop")
        open(f, "w").write("[Desktop Entry]\nType=Application\nName=Prova\nExec=true\n")
        app.imposta_avvio("prova.desktop", False)
        self.assertIn("Hidden=true", open(f).read())
        app.imposta_avvio("prova.desktop", True)
        t = open(f).read()
        self.assertNotIn("Hidden", t)
        self.assertIn("Exec=true", t)

    def test_ora(self):
        self.assertEqual(schermi.ora_valida("7.05"), "07:05:00")
        for v in ("25:00", "ieri", "7:5"):
            with self.assertRaises(Errore):
                schermi.ora_valida(v)

    def test_caratteri(self):
        self.assertEqual(aspetto.leggi_font("Inter,10,-1,5"), ("Inter", 10.0, ["-1", "5"]))
        self.assertTrue(aspetto.scrivi_font("Inter", 11.0, []).startswith("Inter,11,-1,5,400"))


if __name__ == "__main__":
    unittest.main()
