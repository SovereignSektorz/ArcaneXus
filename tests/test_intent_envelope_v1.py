import copy
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from intent_envelope_v1 import (
    IntentValidationError,
    canonical_sha256,
    validate_intent,
)

NOW = datetime(2026, 12, 8, 15, 0, tzinfo=timezone.utc)


def timestamp(value):
    return value.isoformat().replace("+00:00", "Z")


def valid_envelope():
    return {
        "schema": "anx.intent.v1",
        "intent_id": "intent_20261208_001",
        "issuer": "SOV-MS-001",
        "action": "inventory.inspect",
        "target": "repository",
        "args": {"depth": 3, "include_hashes": True},
        "capabilities": ["repository.read"],
        "requested_at": timestamp(NOW - timedelta(seconds=10)),
        "expires_at": timestamp(NOW + timedelta(seconds=120)),
        "human_approval": {
            "principal": "SOV-MS-001",
            "confirmed": True,
            "confirmed_at": timestamp(NOW - timedelta(seconds=5)),
        },
    }


class IntentEnvelopeTests(unittest.TestCase):
    def test_valid_intent(self):
        result = validate_intent(valid_envelope(), now=NOW)
        self.assertTrue(result["valid"])
        self.assertEqual(result["execution"], "NOT_PERFORMED")
        self.assertEqual(result["authorization"], "NOT_GRANTED")

    def test_rejects_expired_intent(self):
        item = valid_envelope()
        item["expires_at"] = timestamp(NOW)
        with self.assertRaises(IntentValidationError):
            validate_intent(item, now=NOW)

    def test_rejects_lease_over_300_seconds(self):
        item = valid_envelope()
        item["expires_at"] = timestamp(NOW + timedelta(seconds=400))
        with self.assertRaises(IntentValidationError):
            validate_intent(item, now=NOW)

    def test_rejects_missing_confirmation(self):
        item = valid_envelope()
        item["human_approval"]["confirmed"] = False
        with self.assertRaises(IntentValidationError):
            validate_intent(item, now=NOW)

    def test_rejects_wrong_principal(self):
        item = valid_envelope()
        item["issuer"] = "untrusted-agent"
        with self.assertRaises(IntentValidationError):
            validate_intent(item, now=NOW)

    def test_rejects_raw_shell_command_field(self):
        item = valid_envelope()
        item["args"]["command"] = "rm -rf /"
        with self.assertRaises(IntentValidationError):
            validate_intent(item, now=NOW)

    def test_rejects_unknown_fields(self):
        item = valid_envelope()
        item["execute_now"] = True
        with self.assertRaises(IntentValidationError):
            validate_intent(item, now=NOW)

    def test_rejects_naive_timestamp(self):
        item = valid_envelope()
        item["requested_at"] = "2026-12-08T14:59:00"
        with self.assertRaises(IntentValidationError):
            validate_intent(item, now=NOW)

    def test_rejects_duplicate_capabilities(self):
        item = valid_envelope()
        item["capabilities"] = ["repository.read", "repository.read"]
        with self.assertRaises(IntentValidationError):
            validate_intent(item, now=NOW)

    def test_canonical_hash_is_stable(self):
        item = valid_envelope()
        reordered = dict(reversed(list(item.items())))
        self.assertEqual(canonical_sha256(item), canonical_sha256(reordered))

    def test_validation_does_not_mutate_input(self):
        item = valid_envelope()
        original = copy.deepcopy(item)
        validate_intent(item, now=NOW)
        self.assertEqual(item, original)


if __name__ == "__main__":
    unittest.main(verbosity=2)
