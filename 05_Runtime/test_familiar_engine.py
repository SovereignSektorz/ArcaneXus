import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / "05_Runtime"
if str(RUNTIME) not in sys.path:
    sys.path.insert(0, str(RUNTIME))

spec = importlib.util.spec_from_file_location("familiar_engine", RUNTIME / "familiar_engine.py")
familiar = importlib.util.module_from_spec(spec)
spec.loader.exec_module(familiar)


class FamiliarBoundaryTests(unittest.TestCase):
    def proposal(self, command_id="ledger.verify", args=None):
        return {"command_id": command_id, "args": {} if args is None else args,
                "scope": "local verification only", "reason": "operator requested a check"}

    def test_valid_proposal_stops_for_review(self):
        result = familiar.evaluate(self.proposal())
        self.assertEqual(result["decision"], "REVIEW_REQUIRED")
        self.assertEqual(result["execution"], "DISABLED")

    def test_handler_is_never_invoked(self):
        result = familiar.evaluate(self.proposal("probe.loopback", {"port": 1121}))
        self.assertFalse(result["handler_invoked"])

    def test_ledger_is_never_modified(self):
        self.assertFalse(familiar.evaluate(self.proposal())["ledger_modified"])

    def test_unknown_capability_denied(self):
        self.assertEqual(familiar.evaluate(self.proposal("shell.exec"))["decision"], "DENY")

    def test_invalid_arguments_denied(self):
        result = familiar.evaluate(self.proposal("probe.loopback", {"port": True}))
        self.assertEqual(result["decision"], "DENY")

    def test_extra_proposal_field_denied(self):
        proposal = self.proposal()
        proposal["execute"] = True
        self.assertEqual(familiar.evaluate(proposal)["decision"], "DENY")

    def test_non_object_denied(self):
        self.assertEqual(familiar.evaluate([])["decision"], "DENY")

    def test_pipeline_does_not_claim_commit(self):
        result = familiar.evaluate(self.proposal())
        stages = {item["stage"]: item["status"] for item in result["pipeline"]}
        self.assertEqual(stages["T6_PERSIST_EVIDENCE"], "BLOCKED_NO_AUTHORIZED_COMMIT")
        self.assertEqual(stages["T7_SHARED_STATE_COMMIT"], "BLOCKED")


if __name__ == "__main__":
    unittest.main(verbosity=2)
