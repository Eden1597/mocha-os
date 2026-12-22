import importlib.util, os, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("runner", os.path.join(HERE, "runner.py"))
R = importlib.util.module_from_spec(spec); spec.loader.exec_module(R)


class RunnerMatchTest(unittest.TestCase):
    def test_keyword_prefix(self):
        m = R.matches("gio", current="")
        self.assertEqual([x["id"] for x in m], ["gioco"])
        self.assertEqual(m[0]["text"], "Accendi la modalità Gioco")
        self.assertIn("GameMode", m[0]["subtext"])

    def test_synonyms_and_case(self):
        self.assertEqual([x["id"] for x in R.matches("Focus", current="")], ["concentrazione"])
        self.assertEqual([x["id"] for x in R.matches("riunione", current="")], ["presentazione"])

    def test_active_mode_offers_off(self):
        m = R.matches("relax", current="relax")
        self.assertEqual(m[0]["text"], "Spegni la modalità Relax")
        self.assertIn("com'era", m[0]["subtext"])

    def test_word_modalita_lists_all(self):
        self.assertEqual(len(R.matches("modalità", current="")), 4)
        self.assertEqual(len(R.matches("modalita", current="")), 4)

    def test_short_or_unrelated(self):
        self.assertEqual(R.matches("g", current=""), [])
        self.assertEqual(R.matches("firefox", current=""), [])

    def test_exact_scores_higher(self):
        self.assertGreater(R.matches("gioco", current="")[0]["relevance"], R.matches("gio", current="")[0]["relevance"])


if __name__ == "__main__":
    unittest.main()
