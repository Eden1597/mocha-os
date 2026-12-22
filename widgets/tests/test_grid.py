import importlib.util, os, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("grid", os.path.join(ROOT, "desktopgrid", "grid.py"))
G = importlib.util.module_from_spec(spec); spec.loader.exec_module(G)

SAMPLE = """        ContainmentLayoutManager.AppletsLayout {
            id: appletsLayout
            anchors.fill: parent
            minimumItemWidth: Kirigami.Units.gridUnit * 3
            cellWidth: Kirigami.Units.iconSizes.small
            cellHeight: cellWidth
            defaultItemWidth: cellWidth * 6
        }
"""


class GridPatchTest(unittest.TestCase):
    def test_patch_sets_cell_and_adds_overlay_before_layout(self):
        out = G.patch(SAMPLE, cell=64)
        self.assertIn("cellWidth: 64 // Mocha OS", out)
        self.assertNotIn("iconSizes.small", out)
        self.assertLess(out.index("MochaGlassGrid"), out.index("ContainmentLayoutManager.AppletsLayout {"))
        self.assertIn("appletsLayout.editMode", out)

    def test_patch_is_idempotent(self):
        once = G.patch(SAMPLE, cell=64)
        self.assertEqual(G.patch(once, cell=64), once)

    def test_patch_refuses_unknown_layout(self):
        with self.assertRaises(G.PatchError):
            G.patch("Item {}\n", cell=64)

    def test_needs_update_follows_source_hash(self):
        self.assertTrue(G.needs_update({}, "abc", 64))
        self.assertFalse(G.needs_update({"source": "abc", "cell": 64, "version": G.VERSION}, "abc", 64))
        self.assertTrue(G.needs_update({"source": "abc", "cell": 64, "version": G.VERSION}, "abd", 64))
        self.assertTrue(G.needs_update({"source": "abc", "cell": 48, "version": G.VERSION}, "abc", 64))


if __name__ == "__main__":
    unittest.main()
