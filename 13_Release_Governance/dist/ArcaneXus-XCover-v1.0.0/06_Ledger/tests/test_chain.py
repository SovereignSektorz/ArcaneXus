import json
import tempfile
import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from chain import append_event, append_event_if_head, digest, verify_chain


class LedgerChainTests(unittest.TestCase):
    def test_empty_ledger(self):
        with tempfile.TemporaryDirectory() as td:
            self.assertTrue(verify_chain(Path(td) / "events.jsonl")["ok"])

    def test_legacy_record_verifies(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "events.jsonl"
            rec = {"time": "2026-01-01T00:00:00+00:00", "event": "OLD", "details": {}}
            rec["sha256"] = digest(rec)
            path.write_text(json.dumps(rec) + "\n")
            result = verify_chain(path)
            self.assertTrue(result["ok"])
            self.assertEqual(result["mode"], "legacy-sha256")

    def test_append_builds_chain(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "events.jsonl"
            first = append_event("ONE", {}, path)
            second = append_event("TWO", {"n": 2}, path)
            result = verify_chain(path)
            self.assertTrue(result["ok"])
            self.assertEqual(result["count"], 2)
            self.assertEqual(second["prev"], first["sha256"])

    def test_tamper_detected(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "events.jsonl"
            append_event("ONE", {}, path)
            rec = json.loads(path.read_text())
            rec["event"] = "ALTERED"
            path.write_text(json.dumps(rec) + "\n")
            self.assertFalse(verify_chain(path)["ok"])

    def test_append_refuses_broken_chain(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "events.jsonl"
            path.write_text('{"bad":true}\n')
            with self.assertRaises(RuntimeError):
                append_event("NO", {}, path)

    def test_conditional_append_advances_exactly_one_record(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "events.jsonl"
            first = append_event("BASE", {}, path)
            result = append_event_if_head("T0T7_COMMIT", {"x": 1}, first["sha256"], path, "tx-1")
            verified = verify_chain(path)
            self.assertTrue(verified["ok"])
            self.assertEqual(verified["count"], 2)
            self.assertEqual(result["prev"], first["sha256"])
            self.assertEqual(verified["head"], result["sha256"])

    def test_conditional_append_rejects_changed_head(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "events.jsonl"
            append_event("BASE", {}, path)
            append_event("RACER", {}, path)
            with self.assertRaisesRegex(RuntimeError, "head changed"):
                append_event_if_head("COMMIT", {}, "stale-head", path)

    def test_conditional_append_rejects_duplicate_key(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "events.jsonl"
            first = append_event("BASE", {}, path)
            append_event_if_head("COMMIT", {}, first["sha256"], path, "same-tx")
            head = verify_chain(path)["head"]
            with self.assertRaisesRegex(RuntimeError, "duplicate"):
                append_event_if_head("COMMIT", {}, head, path, "same-tx")
            self.assertEqual(verify_chain(path)["count"], 2)

    def test_conditional_append_rejects_legacy_chain(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "events.jsonl"
            rec = {"time": "2026-01-01T00:00:00+00:00", "event": "OLD", "details": {}}
            rec["sha256"] = digest(rec)
            path.write_text(json.dumps(rec) + "\n")
            with self.assertRaisesRegex(RuntimeError, "chain-v2"):
                append_event_if_head("COMMIT", {}, rec["sha256"], path)


if __name__ == "__main__":
    unittest.main()
