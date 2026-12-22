import json, os, sys, tempfile, unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from store import Schema  # noqa: E402
from targets import lockscreen  # noqa: E402


class LockscreenTest(unittest.TestCase):
    def test_render_is_valid_js_library(self):
        vals = Schema.load().defaults()
        vals["lock.pw.placeholder"] = 'ciao "</script>\n riga'
        text = lockscreen.render(vals)
        self.assertTrue(text.startswith(".pragma library\n"))
        body = text.split("var s = ", 1)[1].rstrip().rstrip(";")
        data = json.loads(body)
        self.assertEqual(data["clock_size"], 196)
        self.assertEqual(data["sep_style"], "dots")
        self.assertEqual(data["logout_clockSize"], 112)
        self.assertEqual(data["pw_placeholder"], 'ciao "</script>\n riga')
        self.assertNotIn(" ", text)

    def test_apply_writes_both_dirs_and_skips_missing(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            self.assertEqual(lockscreen.apply(Schema.load().defaults(), dirs=(a, b, b + "/manca")), "ok")
            self.assertTrue(os.path.exists(os.path.join(a, "MochaStyleData.js")))
            self.assertTrue(os.path.exists(os.path.join(b, "MochaStyleData.js")))
        self.assertTrue(lockscreen.apply({}, dirs=("/non/esiste",)).startswith("saltato"))


if __name__ == "__main__":
    unittest.main()
