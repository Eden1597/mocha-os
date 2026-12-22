import os, sys, tempfile, unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from store import Schema, Store  # noqa: E402


class DraftTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.schema = Schema.load()
        self.st = Store(self.schema, root=self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_pending_after_set(self):
        self.assertEqual(self.st.pending_ids(), [])
        self.st.set("lock.clock.size", 150)
        self.assertEqual(self.st.pending_ids(), ["lock.clock.size"])

    def test_mark_applied_clears(self):
        self.st.set("lock.clock.size", 150)
        self.st.set("qt.columns", 3)
        self.st.mark_applied(["qt.columns"])
        self.assertEqual(self.st.pending_ids(), ["lock.clock.size"])
        self.st.mark_applied()
        self.assertEqual(self.st.pending_ids(), [])
        self.assertEqual(self.st.applied()["lock.clock.size"], 150)

    def test_replace_back_to_applied(self):
        self.st.set("lock.clock.size", 150)
        changed = self.st.replace(self.st.applied())
        self.assertEqual(changed, ["lock.clock.size"])
        self.assertEqual(self.st.pending_ids(), [])
        self.st.undo()
        self.assertEqual(self.st.get("lock.clock.size"), 150)

    def test_applied_persisted(self):
        self.st.set("lock.clock.size", 150)
        st2 = Store(self.schema, root=self.tmp.name)
        self.assertEqual(st2.pending_ids(), ["lock.clock.size"])
        self.st.mark_applied()
        st3 = Store(self.schema, root=self.tmp.name)
        self.assertEqual(st3.pending_ids(), [])


if __name__ == "__main__":
    unittest.main()
