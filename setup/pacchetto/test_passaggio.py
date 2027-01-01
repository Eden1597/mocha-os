"""Il passaggio dalla 1.0 alla 1.1 su una scrivania finta: node fa girare lo stesso codice che riceve Plasma."""
import importlib.machinery
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.dont_write_bytecode = True
_l = importlib.machinery.SourceFileLoader("agg", os.path.join(os.path.dirname(os.path.abspath(__file__)), "mochaos-aggiorna"))
_s = importlib.util.spec_from_loader("agg", _l)
agg = importlib.util.module_from_spec(_s)
_l.exec_module(agg)

FINTA = """
function W(t, c) { this.type = t; this.c = c; }
W.prototype.readConfig = function (k, d) { return k in this.c ? this.c[k] : d; };
W.prototype.writeConfig = function (k, v) { this.c[k] = v; };
function P(l, h, w) { this.location = l; this.height = h; this.hiding = l == "top" ? "none" : "dodgewindows"; this.screen = 0; this.w = w; this.widgets = function (t) { return this.w.filter(function (x) { return x.type == t; }); }; }
function vetro(acceso, a, bordo, r) { return JSON.stringify({panel: {normal: {backgroundColor: {enabled: acceso, alpha: a, sourceType: 1, custom: "#013eff"},
    border: {enabled: bordo > 0, width: bordo, color: {enabled: true, sourceType: 0, alpha: 0.1}},
    radius: {corner: {topLeft: r, topRight: r, bottomRight: r, bottomLeft: r}}}}}); }
var C = "luisbocanegra.panel.colorizer", O = "org.cristiano.";
var PP = [new P("top", 46, [new W(C, {globalSettings: vetro(false, 0.44, 0, 17)}), new W(O + "mochahover", {studioStyle: '{"fieldHeight":80,"fontSize":25,"iconSize":49}'}),
                            new W(O + "quicktoggles", {studioStyle: '{"compactSpacing":20}'})]),
          new P("bottom", ALTO, [new W(C, {globalSettings: vetro(true, 0.32, 1, 34)}), new W("io.github.daydve.fancytasksng", {iconSizePx: "84"})])];
function panels() { return PP; } function screenGeometry() { return {width: 1920}; }
var uscita = []; function print(x) { uscita.push(x); }
"""


@unittest.skipUnless(shutil.which("node"), "manca node")
class Passaggio(unittest.TestCase):
    def gira(self, alto, volte=1):
        js = FINTA.replace("ALTO", str(alto)) + ("(function(){" + agg.PASSAGGIO_JS.replace("DATI", json.dumps(agg.PASSAGGIO), 1) + "})();") * volte
        js += "console.log(JSON.stringify([JSON.parse(uscita[uscita.length-1]), PP.map(function(p){return [p.height, p.w.map(function(w){return w.c}), p.hiding]})]))"
        r = subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True)
        return json.loads(r.stdout)

    def test_mai_toccata(self):
        for volte in (1, 2):                                   # la seconda volta non deve cambiare niente
            esito, (sopra, sotto) = self.gira(112, volte)
            self.assertTrue(all(v > 0 for v in esito.values()), esito)
            n = json.loads(sopra[1][0]["globalSettings"])["panel"]["normal"]
            self.assertEqual((sopra[0], n["backgroundColor"]["enabled"], n["backgroundColor"]["custom"], n["backgroundColor"]["sourceType"]), (36, True, "#06060a", 0))
            self.assertEqual((n["border"]["color"]["systemColor"], n["border"]["color"]["systemColorSet"], n["border"]["width"]), ("highlightColor", "View", 1))
            self.assertEqual(sopra[2], "dodgewindows")
            self.assertIs(sotto[1][1]["unhideOnAttention"], False)
            self.assertEqual(json.loads(sopra[1][1]["studioStyle"])["fieldHeight"], 64)
            d = json.loads(sotto[1][0]["globalSettings"])["panel"]["normal"]
            self.assertEqual((sotto[0], sotto[1][1]["iconSizePx"], d["backgroundColor"]["alpha"], d["radius"]["corner"]["topLeft"]), (76, 56, 0.22, 23))

    def test_dock_personalizzato(self):
        esito, (sopra, sotto) = self.gira(96)
        self.assertLess(esito["dock"], 0)
        self.assertEqual((sopra[0], sotto[0], sotto[1][1]["iconSizePx"]), (36, 96, "84"))

    def test_dalla_11_solo_le_pillole(self):
        self.assertEqual(list(agg.gruppi_da_passare("1.3\n1.2\n")), ["pillole", "attenzione"])
        for segno in ("1.3\n1.0\n", "1.1\n"):                    # il secondo è un segnaposto lasciato dalla 1.1
            self.assertEqual(agg.gruppi_da_passare(segno), agg.PASSAGGIO)

    def test_dalla_13_solo_la_posta(self):
        for segno in ("1.4\n1.3\n", "1.4.1\n1.3\n", "1.4.1\n1.4\n", "1.5\n1.4.1\n"):
            self.assertEqual(agg.gruppi_da_passare(segno), {})
        self.assertEqual(list(agg.gruppi_da_passare("1.4.1\n1.1\n")), ["pillole", "attenzione"])
        with tempfile.TemporaryDirectory() as casa, mock.patch.object(agg, "HOME", casa), mock.patch.object(agg, "sh") as sh, mock.patch.object(agg.time, "sleep"):
            os.makedirs(os.path.join(casa, ".local/share/akonadi"))
            self.assertFalse(agg.senza_posta(agg.time.time() + 3600, segna=False))     # dati di prima: non si tocca niente
            self.assertFalse(os.path.exists(os.path.join(casa, ".config/mochaglass/promemoria")))
            sh.assert_not_called()
            self.assertTrue(agg.senza_posta(segna=False))                              # Merkuro appena arrivato

    def test_testata_una_volta_sola(self):
        for ora, accesa in (("org.kde.darkly", True), ("", True), ("org.kde.breeze", False)):
            with tempfile.TemporaryDirectory() as casa, mock.patch.object(agg, "STATO_DIR", casa), mock.patch.object(agg, "sh") as sh, \
                    mock.patch.object(agg, "TESTATA", __file__), \
                    mock.patch.object(agg.subprocess, "run", return_value=mock.Mock(stdout=ora + "\n")):
                self.assertEqual(agg.testata(), accesa)
                self.assertEqual(sh.call_count, 2 if accesa else 0)
                self.assertFalse(agg.testata())                    # chi poi torna alla barra di prima se la tiene
        with tempfile.TemporaryDirectory() as casa, mock.patch.object(agg, "STATO_DIR", casa), mock.patch.object(agg, "TESTATA", "/non-c-e"):
            self.assertFalse(agg.testata())
            self.assertEqual(os.listdir(casa), [])                 # senza il pacchetto si riprova al prossimo accesso

    def test_contatti_via_dal_vassoio(self):
        js = """var c = {extraItems: ["org.kde.kscreen", "org.kde.merkuro.contact.applet", "org.kde.plasma.volume"]}, letti = 0, uscita = [];
        function print(x) { uscita.push(x); }
        var w = {readConfig: function (k) { return c[k]; }, writeConfig: function (k, v) { c[k] = v; }, reloadConfig: function () { letti++; }};
        function panels() { return [{widgets: function () { return [w]; }}]; }
        """ + agg.CONTATTI_JS * 2 + "console.log(JSON.stringify([c.extraItems, letti]))"
        r = subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(r.stdout), [["org.kde.kscreen", "org.kde.plasma.volume"], 1])

    def test_posta_gia_usata_non_si_tocca(self):
        with tempfile.TemporaryDirectory() as casa, mock.patch.object(agg, "HOME", casa), mock.patch.object(agg, "sh") as sh, \
                mock.patch.object(agg.time, "sleep"):
            os.makedirs(os.path.join(casa, ".local/share/akonadi"))
            with mock.patch.object(agg.time, "time", return_value=agg.time.time() + 3600):      # nata un'ora fa: c'era già
                self.assertFalse(agg.senza_posta())
            self.assertFalse(agg.senza_posta(agg.time.time() + 3600))
            sh.assert_not_called()
            segno = os.path.join(casa, ".config/mochaglass/promemoria")
            self.assertTrue(os.path.exists(segno))
            os.remove(segno)
            self.assertTrue(agg.senza_posta())                                                    # appena nata: si spegne
            self.assertEqual(sh.call_args_list[-1].args, ("akonadictl", "stop"))

    def test_kdeconnect_solo_wifi(self):
        with tempfile.TemporaryDirectory() as casa, mock.patch.object(agg, "HOME", casa), \
                mock.patch.object(agg, "STATO_DIR", os.path.join(casa, "stato")):
            conf = os.path.join(casa, ".config/kdeconnect/config")
            os.makedirs(os.path.dirname(conf))
            with open(conf, "w") as f:
                f.write("[General]\ndisabled_providers_v2=loopback\nname=pc\n")
            self.assertTrue(agg.kdeconnect_solo_wifi())
            with open(conf) as f:
                self.assertEqual(f.read(), "[General]\ndisabled_providers_v2=loopback, bluetooth\nname=pc\n")
            with open(conf, "w") as f:                       # riacceso da chi usa il PC: non si tocca più
                f.write("[General]\ndisabled_providers_v2=loopback\n")
            self.assertFalse(agg.kdeconnect_solo_wifi())
            os.remove(conf)
            os.remove(os.path.join(casa, "stato/kdeconnect-wifi"))
            self.assertTrue(agg.kdeconnect_solo_wifi())      # mai usato: parte già solo col Wi-Fi


class SuUnaFedoraGiaUsata(unittest.TestCase):
    def test_unisce_senza_perdere_le_scorciatoie(self):
        mio = "[kwin]\nOverview=Meta+W,Meta+W,Panoramica\nWindow Above Other Windows=none,none,x\n\n[mia app]\nvia=F9,none,Via\n"
        r = agg.unisci_ini(mio, "[kwin]\nWindow Above Other Windows=Meta+Shift+T,none,y\n\n[services][a.desktop]\n_launch=Alt+F2\n")
        self.assertIn("Overview=Meta+W,Meta+W,Panoramica", r)
        self.assertIn("via=F9,none,Via", r)
        self.assertIn("Window Above Other Windows=Meta+Shift+T,none,y", r)
        self.assertNotIn("none,none,x", r)
        self.assertTrue(r.endswith("[services][a.desktop]\n_launch=Alt+F2\n"))
        self.assertEqual(agg.unisci_ini(r, "[kwin]\nOverview=Meta+W,Meta+W,Panoramica\n"), r)

    def test_aspetto_messo_da_parte(self):
        with tempfile.TemporaryDirectory() as casa:
            cfg, base = os.path.join(casa, ".config"), os.path.join(casa, "base")
            segno = os.path.join(cfg, "mochaos/aspetto-di-mocha")
            os.makedirs(os.path.dirname(segno)); os.makedirs(os.path.join(base, ".config"))
            for n, t in (("kwinrc", "[A]\nb=1\n"), ("kglobalshortcutsrc", "[kwin]\na=1\n"), ("mochaos/aspetto-di-mocha", ""), ("plasma-localerc", "x")):
                open(os.path.join(cfg, n), "w").write(t)
            open(os.path.join(base, ".config/kglobalshortcutsrc"), "w").write("[kwin]\nb=2\n")
            with mock.patch.multiple(agg, HOME=casa, STATO_DIR=os.path.join(casa, "stato"), PREDEFINITI=base, ASPETTO_CHIESTO=segno):
                with mock.patch.dict(os.environ, {"MOCHAOS_DA_ACCESSO": "0"}):
                    self.assertFalse(agg.aspetto_di_mocha())                    # solo all'accesso, mai a scrivania aperta
                with mock.patch.dict(os.environ, {"MOCHAOS_DA_ACCESSO": "1"}):
                    self.assertTrue(agg.aspetto_di_mocha())
                    self.assertFalse(agg.aspetto_di_mocha())
            self.assertFalse(os.path.exists(os.path.join(cfg, "kwinrc")))
            self.assertTrue(os.path.exists(os.path.join(cfg, "plasma-localerc")))
            self.assertEqual(open(os.path.join(casa, "stato/aspetto-precedente/prima-di-mocha/.config/kwinrc")).read(), "[A]\nb=1\n")
            self.assertEqual(sorted(open(os.path.join(cfg, "kglobalshortcutsrc")).read().split()), ["[kwin]", "a=1", "b=2"])


class DatiRiscritti(unittest.TestCase):
    def test_il_colore_dell_accesso_non_e_una_modifica_a_mano(self):
        base = ".local/share/plasma/look-and-feel/org.cristiano.mochaglass/contents/splash/"
        for n, codice in (("Accent.js", False), ("Dati.js", False), ("Lingua.js", True), ("Splash.qml", True)):
            self.assertEqual(agg.e_codice(base + n), codice, n)


if __name__ == "__main__":
    unittest.main()
