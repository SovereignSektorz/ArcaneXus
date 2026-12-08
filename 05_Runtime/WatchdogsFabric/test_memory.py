import tempfile, unittest
from pathlib import Path
from .memory import MemoryStore
from .fabric import Fabric

class MemoryStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "memory.sqlite3"
        self.store = MemoryStore(self.db)

    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()

    def test_add_and_search_with_provenance(self):
        result = self.store.add("decision", "Keep execution disabled", "human-review")
        rows = self.store.search("execution")
        self.assertEqual(rows[0]["memory_id"], result["memory_id"])
        self.assertEqual(rows[0]["source"], "human-review")
        self.assertEqual(len(result["digest"]), 64)

    def test_restricted_hidden_by_default(self):
        self.store.add("private", "restricted record", "operator", sensitivity="RESTRICTED")
        self.assertEqual(self.store.search("restricted"), [])
        self.assertEqual(len(self.store.search("restricted", include_restricted=True)), 1)

    def test_supersede_is_explicit_and_search_hides_old(self):
        old = self.store.add("plan", "first version", "operator")
        new = self.store.add("plan", "second version", "operator",
                             supersedes_id=old["memory_id"])
        self.assertEqual(self.store.get(old["memory_id"])["status"], "SUPERSEDED")
        self.assertEqual(self.store.search("version")[0]["memory_id"], new["memory_id"])

    def test_rejects_invalid_confidence_and_oversize(self):
        with self.assertRaises(ValueError):
            self.store.add("x", "content", "test", confidence=2)
        with self.assertRaises(ValueError):
            self.store.add("x", "z" * 20001, "test")

    def test_memory_add_is_audited(self):
        self.store.add("fact", "audited content", "test")
        f = Fabric(self.db)
        try:
            self.assertTrue(f.verify_events()["valid"])
            self.assertEqual(f.verify_events()["events"], 1)
        finally:
            f.close()

if __name__ == "__main__":
    unittest.main()
