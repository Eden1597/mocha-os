import os
import tempfile
import unittest

import pronte


class Pronte(unittest.TestCase):
    def test_dock(self):
        t = "[x]\nlaunchers=applications:org.telegram.desktop.desktop,applications:Flow Beta.desktop,preferred://browser\n"
        self.assertEqual(pronte.app_della_dock(t), ["org.telegram.desktop", "Flow Beta"])

    def test_processo(self):
        f = pronte.app_del_processo
        self.assertEqual(f("0::/user.slice/app.slice/app-org.mozilla.firefox@56aab9.service\n"), "org.mozilla.firefox")
        self.assertEqual(f("0::/a/app-flatpak-org.telegram.desktop-2207700992.scope"), "org.telegram.desktop")
        self.assertEqual(f("0::/a/app-Flow\\x20Beta@1.service"), "Flow Beta")
        self.assertIsNone(f("0::/user.slice/session-2.scope"))

    def test_flatpak(self):
        i = {"app-path": "/var/lib/flatpak/app/A/files", "runtime-path": "/var/lib/flatpak/runtime/R/files"}
        self.assertEqual(pronte.fuori_dal_recinto("/app/bin/T", i), "/var/lib/flatpak/app/A/files/bin/T")
        self.assertEqual(pronte.fuori_dal_recinto("/usr/lib/x", i), "/var/lib/flatpak/runtime/R/files/lib/x")
        self.assertEqual(pronte.fuori_dal_recinto("/home/me/foto", i), "")

    def test_tetto_doppioni_e_dati(self):
        with tempfile.TemporaryDirectory() as d:
            vecchi, pronte.PROGRAMMI = pronte.PROGRAMMI, (d + "/p/",)
            try:
                os.mkdir(d + "/p")
                for n, mb in (("p/a", 2), ("p/b", 2), ("dato", 1)):
                    with open(f"{d}/{n}", "wb") as fh:
                        fh.truncate(mb << 20)
                os.link(d + "/p/a", d + "/p/c")
                e = {"x": [d + "/p/a", d + "/p/c", d + "/manca", d + "/dato"], "y": [d + "/p/b"]}
                self.assertEqual([f for f, _ in pronte.da_leggere(e, 10)], [d + "/p/a", d + "/p/b"])
                self.assertEqual([f for f, _ in pronte.da_leggere(e, 3)], [d + "/p/a"])
                self.assertEqual([f for f, _ in pronte.da_leggere(e, 10, 1)], [])
            finally:
                pronte.PROGRAMMI = vecchi

    def test_telegram_spento_di_serie(self):
        with tempfile.TemporaryDirectory() as d:
            vero, pronte.TELEGRAM = pronte.TELEGRAM, d + "/a/t.desktop"
            try:
                pronte.telegram(True)
                self.assertIn("-startintray", open(pronte.TELEGRAM).read())
                pronte.telegram(False)
                pronte.telegram(False)
                self.assertFalse(os.path.exists(pronte.TELEGRAM))
            finally:
                pronte.TELEGRAM = vero


if __name__ == "__main__":
    unittest.main()
