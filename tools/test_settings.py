import datetime as dt
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools import cercare, settings as S, voci  # noqa: E402


class SettingsTest(unittest.TestCase):
    def test_search_ignores_accents_and_ranks_titles(self):
        r = S.search("luminosita", S.CATEGORIES)
        self.assertTrue(any(x["title"] == "Schermi" or x["cat"] == "Schermi" for x in r))
        r = S.search("wifi", S.CATEGORIES)
        self.assertEqual(r[0]["cat"], "Rete e Internet")
        r = S.search("blu", S.CATEGORIES)
        self.assertEqual(r[0]["title"], "Bluetooth")          # titolo che inizia cosi' prima di tutto
        self.assertEqual(S.search("   ", S.CATEGORIES), [])

    def test_search_come_scrivono_le_persone(self):
        for q, titolo in (("cambiare password", "Utente"), ("aggiungere stampante", "Stampanti"), ("Wi-Fi", "Wi-Fi"), ("wi fi", "Wi-Fi"),
                          ("luminosità schermo", "Luminosità"), ("tema scuro", "Mocha Studio"), ("batteria", "Risparmio energetico"),
                          ("scorrimento naturale", "Mouse"), ("disinstallare", "Mocha Store"), ("nome del pc", "Informazioni sul PC"),
                          ("cambiare sfondo", "Mocha Studio"), ("disco", "Dischi"), ("stam", "Stampanti")):
            self.assertEqual((S.search(q, S.CATEGORIES) or [{"title": None}])[0]["title"], titolo, q)
        self.assertEqual(S.search("zzzz", S.CATEGORIES), [])
        self.assertEqual(S.search("!?", S.CATEGORIES), [])
        tutte = {i["id"] for c in S.CATEGORIES for i in c["items"]} | {k for c in S.CATEGORIES for k in c["quick"]}
        self.assertEqual((set(voci.SINONIMI) | set(voci.PRIMA.values())) - tutte, set())
        self.assertEqual({k for c in S.CATEGORIES for k in c["quick"]} - set(voci.QUICK_NAMES), set())      # ogni comando ha un nome da mostrare

    def test_parse_volume(self):
        self.assertEqual(S.parse_volume("Volume: 0.25"), (25, False))
        self.assertEqual(S.parse_volume("Volume: 1.00 [MUTED]"), (100, True))
        self.assertEqual(S.parse_volume(""), (0, False))

    def test_dnd_active(self):
        now = dt.datetime(2026, 12, 14, 10, 0)
        self.assertTrue(S.dnd_active("2099,12,31,23,59,0", now))
        self.assertFalse(S.dnd_active("2026,12,14,9,0,0", now))
        self.assertFalse(S.dnd_active("", now))

    def test_available_drops_missing_kde_pages(self):
        items = [voci.P("kcm_a", "A", "", ""), voci.P("kcm_b", "B", "", ""), voci.T("mixer", "M", "", "")]
        self.assertEqual([i["title"] for i in S.available(items, {"kcm_a"})], ["A", "M"])

    def test_every_tool_has_a_command(self):
        for c in S.CATEGORIES:
            for it in c["items"]:
                if it["kind"] == "cmd":
                    self.assertIn(it["id"], S.TOOLS)
            for q in c["quick"]:
                self.assertIn(q, ("wifi", "bt", "volume", "mic", "bright", "night", "screens", "accent", "modes",
                                  "dnd", "profile", "keys", "browser", "user", "about", "grafica", "ai", "vivi", "profili", "pronte", "isola"))


if __name__ == "__main__":
    unittest.main()
