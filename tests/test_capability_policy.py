import copy
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from capability_policy import (
    POLICY_VERSION,
    PolicyEvaluationError,
    evaluate_policy,
    policy_digest,
)

NOW = datetime(2026, 12, 8, 15, 0, tzinfo=timezone.utc)


def stamp(value):
    return value.isoformat().replace("+00:00", "Z")


def intent():
    return {
        "schema": "anx.intent.v1",
        "intent_id": "intent_20261208_002",
        "issuer": "SOV-MS-001",
        "action": "inventory.inspect",
        "target": "repository",
        "args": {"depth": 2},
        "capabilities": ["repository.read"],
        "requested_at": stamp(NOW - timedelta(seconds=10)),
        "expires_at": stamp(NOW + timedelta(seconds=120)),
        "human_approval": {
            "principal": "SOV-MS-001",
            "confirmed": True,
            "confirmed_at": stamp(NOW - timedelta(seconds=5)),
        },
    }


class CapabilityPolicyTests(unittest.TestCase):
    def test_exact_policy_match(self):
        result = evaluate_policy(intent(), now=NOW)
        self.assertEqual(result["decision"], "POLICY_ALLOWED")
        self.assertEqual(result["reason"], "EXACT_POLICY_MATCH")

    def test_policy_pass_does_not_authorize_execution(self):
        result = evaluate_policy(intent(), now=NOW)
        self.assertEqual(result["execution"], "NOT_PERFORMED")
        self.assertEqual(result["authorization"], "NOT_GRANTED")

    def test_unknown_action_denied(self):
        item = intent()
        item["action"] = "system.destroy"
        result = evaluate_policy(item, now=NOW)
        self.assertEqual(result["decision"], "DENIED")
        self.assertEqual(result["reason"], "ACTION_NOT_IN_ALLOWLIST")

    def test_excess_capability_denied(self):
        item = intent()
        item["capabilities"] = [
            "repository.read",
            "runtime.read",
        ]
        result = evaluate_policy(item, now=NOW)
        self.assertEqual(result["decision"], "DENIED")
        self.assertEqual(result["reason"], "CAPABILITY_SET_MISMATCH")

    def test_missing_capability_denied(self):
        item = intent()
        item["capabilities"] = []
        with self.assertRaises(PolicyEvaluationError):
            evaluate_policy(item, now=NOW)

    def test_wrong_target_denied(self):
        item = intent()
        item["target"] = "system"
        result = evaluate_policy(item, now=NOW)
        self.assertEqual(result["decision"], "DENIED")
        self.assertEqual(result["reason"], "TARGET_MISMATCH")

    def test_write_action_not_allowlisted(self):
        item = intent()
        item["action"] = "repository.delete"
        result = evaluate_policy(item, now=NOW)
        self.assertEqual(result["decision"], "DENIED")

    def test_invalid_human_confirmation_rejected(self):
        item = intent()
        item["human_approval"]["confirmed"] = False
        with self.assertRaises(PolicyEvaluationError):
            evaluate_policy(item, now=NOW)

    def test_expired_intent_rejected(self):
        item = intent()
        item["expires_at"] = stamp(NOW)
        with self.assertRaises(PolicyEvaluationError):
            evaluate_policy(item, now=NOW)

    def test_policy_digest_is_stable(self):
        self.assertEqual(policy_digest(), policy_digest())
        self.assertEqual(len(policy_digest()), 64)

    def test_input_is_not_mutated(self):
        item = intent()
        original = copy.deepcopy(item)
        evaluate_policy(item, now=NOW)
        self.assertEqual(item, original)

    def test_policy_schema(self):
        self.assertEqual(
            POLICY_VERSION,
            "arcanexus.capability-policy.v1",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
