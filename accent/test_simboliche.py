"""Le sagome del tema di base non devono finire coperte dalle tessere (vedi shapes.simboliche)."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shapes


class Simboliche(unittest.TestCase):
    def test_solo_le_coperte(self):
        with tempfile.TemporaryDirectory() as t:
            tema, base = os.path.join(t, "Mocha"), os.path.join(t, "Base/apps/symbolic")
            for d in (tema + "/apps/mocha", tema + "/apps/symbolic", base):
                os.makedirs(d)
            for f in (tema + "/apps/mocha/preferences-system.svg", base + "/preferences-system-power-symbolic.svg",
                      base + "/preferences-system-symbolic.svg", base + "/go-next-symbolic.svg"):
                open(f, "w").close()
            self.assertEqual(shapes.simboliche("Base", tema, (t,)), 2)
            self.assertEqual(sorted(os.listdir(tema + "/apps/symbolic")),
                             ["preferences-system-power-symbolic.svg", "preferences-system-symbolic.svg"])
            self.assertEqual(shapes.simboliche("Base", tema, (t,)), 0)         # rifarlo non cambia niente


if __name__ == "__main__":
    unittest.main()
