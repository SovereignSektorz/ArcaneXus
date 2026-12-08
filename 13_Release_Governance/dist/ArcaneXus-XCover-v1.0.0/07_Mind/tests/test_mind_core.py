import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from mind_core import (
    calibration, calibration_lock, check_identity, dedupe, dream_gate,
    drive_energy, identity_digest, initialize_identity, prune_semantic,
    salience, semantic_candidates,
)

class MindCoreTests(unittest.TestCase):
    def test_salience_weights_and_bounds(self):
        now = datetime.now(timezone.utc)
        rec = {"t": now.isoformat(), "p": {"err": 1, "reuse": 1}, "k": 1}
        self.assertAlmostEqual(salience(rec, now), 1.0)

    def test_old_low_salience(self):
        now = datetime.now(timezone.utc)
        rec = {"t": (now - timedelta(days=90)).isoformat(), "p": {"err": 0, "reuse": 0}, "k": 0}
        self.assertLess(salience(rec, now), 0.01)

    def test_candidate_threshold_and_limit(self):
        now = datetime.now(timezone.utc)
        rows = [{"f": f"fact conceptalpha{i}", "t": now.isoformat(), "p": {"err": 1, "reuse": 1}, "k": 1} for i in range(8)]
        self.assertEqual(len(semantic_candidates(rows, now, limit=5)), 5)

    def test_dedupe(self):
        rows = [{"f": "ArcaneXus runtime ledger verification"},
                {"f": "ArcaneXus runtime ledger verification"},
                {"f": "unrelated thermal sensor evidence"}]
        self.assertEqual(len(dedupe(rows)), 2)

    def test_semantic_expiry(self):
        now = datetime.now(timezone.utc)
        rows = [{"f": "stale", "t": (now-timedelta(days=15)).isoformat(), "sal": 0.1},
                {"f": "important", "t": (now-timedelta(days=15)).isoformat(), "sal": 0.9}]
        self.assertEqual([x["f"] for x in prune_semantic(rows, now)], ["important"])

    def test_calibration_brier_and_signed_bias(self):
        result = calibration([
            {"tool": "probe", "conf": 0.9, "outcome": False},
            {"tool": "probe", "conf": 0.9, "outcome": True},
        ])
        self.assertAlmostEqual(result["brier"], 0.41)
        self.assertAlmostEqual(result["bias"]["probe"], 0.4)

    def test_calibration_lock(self):
        self.assertEqual(calibration_lock(0.2501), 20)
        self.assertEqual(calibration_lock(0.25), 0)

    def test_drive_weights(self):
        self.assertAlmostEqual(drive_energy(1, 1, 1, 1), 1.0)
        self.assertAlmostEqual(drive_energy(0, 0, 0, 0), 0.0)

    def test_identity_is_unambiguous(self):
        self.assertNotEqual(identity_digest(b"ab", b"c", "d"), identity_digest(b"a", b"bc", "d"))

    def test_identity_initialize_and_match(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "identity.json"
            initialize_identity(path, b"charter", b"seed")
            self.assertEqual(check_identity(path, b"charter", b"seed", "GENESIS")["status"], "MATCH")

    def test_identity_edit_detects_fork(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "identity.json"
            initialize_identity(path, b"charter", b"seed")
            result = check_identity(path, b"edited charter", b"seed", "GENESIS")
            self.assertEqual(result["status"], "FORK_DETECTED")
            self.assertTrue(json.loads(path.read_text())["fork"])

    def test_identity_refuses_reset(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "identity.json"
            initialize_identity(path, b"charter", b"seed")
            with self.assertRaises(FileExistsError):
                initialize_identity(path, b"other", b"seed")

    def test_dream_requires_lower_energy(self):
        self.assertTrue(dream_gate(0.5, 0.49))
        self.assertFalse(dream_gate(0.5, 0.5))
        self.assertFalse(dream_gate(0.5, 0.6))

if __name__ == "__main__":
    unittest.main()
