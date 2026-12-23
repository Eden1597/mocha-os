import importlib.util, json, os, sys, tempfile, unittest
_PROVE = tempfile.TemporaryDirectory(prefix="mocha-prove-"); tempfile.tempdir = _PROVE.name      # si svuota da sola alla fine

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from store import Schema  # noqa: E402
from targets import modes  # noqa: E402

spec = importlib.util.spec_from_file_location("mgmodes", os.path.expanduser("~/.local/share/mochaglass-modes/modes.py"))


class ModesTargetTest(unittest.TestCase):
    def test_defaults_match_modes_base(self):
        vals = Schema.load().defaults()
        cfg = modes.config(vals)
        self.assertEqual(sorted(cfg), ["concentrazione", "gioco", "presentazione", "relax"])
        if spec and os.path.exists(spec.origin):
            M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M)
            strip = lambda m: {k: v for k, v in m.items() if k in M.KEYS}
            self.assertEqual({k: strip(v) for k, v in M.configure(M.BASE, cfg).items()},
                             {k: strip(v) for k, v in M.configure(M.BASE, {}).items()})

    def test_apply_writes_json(self):
        vals = Schema.load().defaults()
        vals["mode.gioco.dnd"] = False
        path = os.path.join(tempfile.mkdtemp(), "modes.json")
        self.assertEqual(modes.apply(vals, path=path), "ok")
        self.assertFalse(json.load(open(path))["gioco"]["dnd"])


if __name__ == "__main__":
    unittest.main()
