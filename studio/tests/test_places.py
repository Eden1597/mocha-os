import os, sys, unittest
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import places_qt  # noqa: E402


class PlacesTest(unittest.TestCase):
    def test_short_text_no_search(self):
        self.assertEqual(places_qt.search("a", run=lambda *a, **k: 1 / 0), [])

    def test_parses_results_and_survives_errors(self):
        out = '[{"label": "Milano, Lombardia, Italia", "value": "Milano, Lombardia, Italia|45.46|9.19"}]'
        self.assertEqual(places_qt.search("Mil", run=lambda *a, **k: SimpleNamespace(stdout=out))[0]["label"],
                         "Milano, Lombardia, Italia")
        self.assertEqual(places_qt.search("Mil", run=lambda *a, **k: SimpleNamespace(stdout="boh")), [])


if __name__ == "__main__":
    unittest.main()
