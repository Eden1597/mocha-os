"""Prove delle piattaforme aggiunte con un link (senza rete)."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools import piattaforme as P  # noqa: E402


class Piattaforme(unittest.TestCase):
    def test_normalizza(self):
        self.assertEqual(P.normalizza("crunchyroll.com"), "https://crunchyroll.com/")
        self.assertEqual(P.normalizza("192.168.1.20:8096/web"), "http://192.168.1.20:8096/web")
        self.assertEqual(P.normalizza("jellyfin.local"), "http://jellyfin.local/")
        self.assertEqual(P.normalizza("HTTPS://Play.Max.com"), "https://play.max.com/")
        self.assertEqual(P.normalizza("ftp://x.com"), "")
        self.assertEqual(P.normalizza("  "), "")

    def test_html(self):
        page = ('<html><head><title>Guarda anime online | Crunchyroll</title>'
                '<meta name="theme-color" content="#F47521"><meta property="og:image" content="/img/c.jpg"></head></html>')
        r = P.analizza_html(page, "https://www.crunchyroll.com/it")
        self.assertEqual(r["name"], "Crunchyroll")
        self.assertEqual(r["tint"], "#f47521")
        self.assertEqual(r["image"], "https://www.crunchyroll.com/img/c.jpg")
        r = P.analizza_html('<meta content="HBO Max" property="og:site_name">', "https://www.hbomax.com/")
        self.assertEqual(r["name"], "HBO Max")
        r = P.analizza_html("", "http://192.168.1.5:8096/")
        self.assertEqual(r["name"], "192.168.1.5")
        self.assertTrue(r["tint"].startswith("#"))

    def test_salva_e_rimuovi(self):
        with tempfile.TemporaryDirectory() as d:
            old = P.FILE
            P.FILE = os.path.join(d, "p.json")
            try:
                P.salva({"id": "https://a.tv/", "name": "A"})
                P.salva({"id": "https://a.tv/", "name": "A"}, nome="Mia TV")
                self.assertEqual([x["name"] for x in P.elenco()], ["Mia TV"])
                P.rimuovi("https://a.tv/")
                self.assertEqual(P.elenco(), [])
            finally:
                P.FILE = old


if __name__ == "__main__":
    unittest.main()
