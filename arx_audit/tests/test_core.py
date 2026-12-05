import unittest
from arx_audit.fingerprint import fp
from arx_audit.transitions import proposed, IllegalTransition
from arx_audit.schema import Observation
from arx_audit.db import connect, persist

class AuditTests(unittest.TestCase):
    def test_fingerprint_key_order(self):
        self.assertEqual(fp({"a": 1, "b": 2}), fp({"b": 2, "a": 1}))

    def test_illegal_transition_rejected(self):
        with self.assertRaises(IllegalTransition):
            proposed("pass", "verified")

    def test_observation_requires_evidence_and_source(self):
        with self.assertRaises(ValueError):
            Observation("x", "pass", "1", "", "test")

    def test_connect_creates_missing_parent_directory(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as td:
            db_path = Path(td) / "nested" / "state" / "audit.db"
            conn = connect(db_path)
            self.assertTrue(db_path.is_file())
            self.assertIsNotNone(conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='observation'").fetchone())
            conn.close()

    def test_dedup_identical_observation(self):
        import tempfile, os
        with tempfile.TemporaryDirectory() as td:
            conn = connect(os.path.join(td, "audit.db"))
            obs = Observation("x", "pass", "1", "evidence", "test")
            persist(conn, [obs], "2026-12-04T00:00:00+00:00")
            persist(conn, [obs], "2026-12-04T00:01:00+00:00")
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM observation").fetchone()[0], 1)
            conn.close()

if __name__ == "__main__":
    unittest.main()
