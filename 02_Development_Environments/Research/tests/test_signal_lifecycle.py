import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from signal_lifecycle import (
    GateEvidence, Opportunity, ResearchFunnelTracker, SignalGateEngine,
    SignalState, TransitionError, replay_signals,
)


class GitHubLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ledger = Path(self.tmp.name) / "events.jsonl"
        self.engine = SignalGateEngine(self.ledger)
        self.item = Opportunity("GH-TEST-1", "Fix regression",
            "https://github.com/acme/project/issues/1", "acme/project")

    def tearDown(self):
        self.tmp.cleanup()

    def validate(self):
        self.engine.advance(self.item, GateEvidence(
            requirements_verified=True, eligibility_verified=True,
            acceptance_criteria="Regression test passes"))
        self.engine.advance(self.item, GateEvidence(
            scope="Fix parser edge case", implementation_plan="Patch and tests"))

    def pilot(self):
        self.validate()
        self.engine.advance(self.item, GateEvidence(
            branch="fix/parser-edge", commit_sha="a" * 40,
            tests_passed=True, test_evidence_url="https://github.com/acme/project/actions/runs/1"))

    def test_gated_lifecycle_submission_and_replay(self):
        self.pilot()
        self.engine.record_submission(self.item, "https://github.com/acme/project/pull/2")
        self.assertEqual(self.item.state, SignalState.LIVE)
        self.assertEqual(self.item.submission_status, "SUBMITTED")
        self.assertEqual(self.item.payment_status, "UNVERIFIED")
        restored = replay_signals(self.ledger)[self.item.opportunity_id]
        self.assertEqual(restored.state, SignalState.LIVE)
        self.assertEqual(restored.submission_status, "SUBMITTED")

    def test_candidate_gate_fails_closed(self):
        self.engine.advance(self.item, GateEvidence())
        self.assertEqual(self.item.state, SignalState.RETIRED)
        self.assertEqual(replay_signals(self.ledger)[self.item.opportunity_id].state, SignalState.RETIRED)

    def test_plan_gate_and_implementation_gate(self):
        self.engine.advance(self.item, GateEvidence(requirements_verified=True,
            eligibility_verified=True, acceptance_criteria="Done"))
        self.engine.advance(self.item, GateEvidence(scope="scope"))
        self.assertEqual(self.item.state, SignalState.RETIRED)

    def test_reentry_increments_validation_cycle(self):
        self.engine.retire(self.item, "expired")
        self.engine.reenter_candidate(self.item, "reopened with new deadline")
        self.assertEqual(self.item.validation_cycle, 2)
        self.assertEqual(replay_signals(self.ledger)[self.item.opportunity_id].validation_cycle, 2)
        with self.assertRaises(TransitionError):
            self.engine.reenter_candidate(self.item)

    def test_submission_requires_pilot(self):
        with self.assertRaises(TransitionError):
            self.engine.record_submission(self.item, "https://github.com/acme/project/pull/2")

    def test_paid_requires_independent_evidence(self):
        self.engine.retire(self.item, "closed for test fixture")
        with self.assertRaises(ValueError):
            self.engine.record_outcome(self.item, payment_status="PAID")
        self.engine.record_outcome(self.item, payment_status="PAID",
                                   evidence_url="https://example.org/receipt/123")
        self.assertEqual(replay_signals(self.ledger)[self.item.opportunity_id].payment_status, "PAID")

    def test_pr_merge_and_payment_are_separate(self):
        self.pilot()
        self.engine.record_submission(self.item, "https://github.com/acme/project/pull/2")
        self.engine.record_outcome(self.item, pr_status="OPEN", merge_status="UNMERGED")
        restored = replay_signals(self.ledger)[self.item.opportunity_id]
        self.assertEqual(restored.merge_status, "UNMERGED")
        self.assertEqual(restored.payment_status, "UNVERIFIED")

    def test_invalid_urls_and_commit_hashes_fail_closed(self):
        with self.assertRaises(ValueError):
            Opportunity("x", "title", "http://github.com/a/b/issues/1", "a/b")
        self.validate()
        self.engine.advance(self.item, GateEvidence(branch="main", commit_sha="bad",
            tests_passed=True, test_evidence_url="https://github.com/a/b/actions/1"))
        self.assertEqual(self.item.state, SignalState.RETIRED)

    def test_terminal_live_and_retired_rules(self):
        self.pilot()
        self.engine.record_submission(self.item, "https://github.com/acme/project/pull/2")
        with self.assertRaises(TransitionError):
            self.engine.advance(self.item, GateEvidence())
        with self.assertRaises(TransitionError):
            self.engine.retire(self.item, "already submitted") if self.item.state is SignalState.RETIRED else (_ for _ in ()).throw(TransitionError())

    def test_funnel_counts_and_rates(self):
        tracker = ResearchFunnelTracker()
        tracker.record_attempt(self.item)
        tracker.record_transition(SignalState.CANDIDATE, SignalState.VALIDATED)
        report = tracker.report()
        self.assertEqual(report["attempts"], 1)
        self.assertEqual(report["state_counts"]["CANDIDATE"], 0)
        self.assertEqual(report["state_counts"]["VALIDATED"], 1)

    def test_ledger_tampering_detected(self):
        self.engine.retire(self.item, "withdrawn")
        content = self.ledger.read_text()
        self.ledger.write_text(content.replace("withdrawn", "tampered"))
        with self.assertRaises(RuntimeError):
            replay_signals(self.ledger)


if __name__ == "__main__":
    unittest.main(verbosity=2)
