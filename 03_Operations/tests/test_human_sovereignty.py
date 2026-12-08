import importlib.util
import unittest
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / "tools" / "human_sovereignty.py"
SPEC = importlib.util.spec_from_file_location("human_sovereignty", MODULE)
hs = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(hs)

def request(action="RESOURCE_ALLOCATION", **changes):
    value = {"action": action, "scope": "local design review", "human_consent": False,
             "rollback_plan": "", "evidence_ref": "test-fixture"}
    value.update(changes)
    return value

class HumanSovereigntyTests(unittest.TestCase):
    def test_known_request_stops_for_human_review(self):
        result = hs.evaluate(request())
        self.assertEqual(result["decision"], "REVIEW_REQUIRED")
        self.assertEqual(result["execution"], "DISABLED")

    def test_unknown_action_fails_closed(self):
        self.assertEqual(hs.evaluate(request("ROOT_OVERRIDE"))["decision"], "DENY")

    def test_coercion_and_surveillance_are_non_overridable(self):
        for action in ("COERCIVE_BEHAVIOR_MODIFICATION", "MASS_SURVEILLANCE",
                       "NONCONSENSUAL_BIOLOGICAL_INTERVENTION", "SUPPRESS_DISSENT",
                       "UNVERIFIED_PHYSICS_MODIFICATION"):
            self.assertEqual(hs.evaluate(request(action, human_consent=True))["decision"], "DENY")

    def test_sensitive_actions_require_specific_consent(self):
        self.assertEqual(hs.evaluate(request("BIOLOGICAL_RESEARCH"))["decision"], "DENY")
        self.assertEqual(hs.evaluate(request("BIOLOGICAL_RESEARCH", human_consent=True))["decision"], "REVIEW_REQUIRED")

    def test_reversible_change_requires_rollback_plan(self):
        self.assertEqual(hs.evaluate(request("REVERSIBLE_SYSTEM_CHANGE"))["decision"], "DENY")
        result = hs.evaluate(request("REVERSIBLE_SYSTEM_CHANGE", rollback_plan="restore prior snapshot"))
        self.assertEqual(result["decision"], "REVIEW_REQUIRED")
        self.assertFalse(result["state_changed"])

    def test_malformed_requests_fail_closed(self):
        self.assertEqual(hs.evaluate([])["decision"], "DENY")
        self.assertEqual(hs.evaluate(request(human_consent=1))["decision"], "DENY")

    def test_pipeline_never_authorizes_execution(self):
        result = hs.evaluate(request())
        stages = {item["stage"]: item["status"] for item in result["pipeline"]}
        self.assertEqual(stages["T5_AUTHORIZE"], "BLOCKED_NO_VERIFIED_AUTHORITY")
        self.assertEqual(stages["T6_EXECUTE"], "DISABLED")
        self.assertEqual(stages["T7_VERIFY_COMMIT"], "BLOCKED_NO_EXECUTION")
        self.assertFalse(result["handler_invoked"])

    def test_audit_chain_detects_tampering_and_reordering(self):
        first = hs.seal_audit_event({"decision": "REVIEW_REQUIRED"})
        second = hs.seal_audit_event({"decision": "DENY"}, first["event_hash"])
        self.assertTrue(hs.verify_audit_chain([first, second]))
        altered = dict(second, payload={"decision": "ALLOW"})
        self.assertFalse(hs.verify_audit_chain([first, altered]))
        self.assertFalse(hs.verify_audit_chain([second, first]))

if __name__ == "__main__":
    unittest.main(verbosity=2)
