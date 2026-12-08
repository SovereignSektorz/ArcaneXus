import json
import tempfile
import time
import unittest
from pathlib import Path

from controller import (
    AuditIntegrityError,
    Config,
    Dead,
    MorningStar,
    State,
    Violation,
)


class MorningStarDefenseTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.audit = str(Path(self.tmp.name) / "audit.jsonl")
        self.ms = MorningStar(Config(audit_path=self.audit, deadman_secs=5, watchdog_interval=0.02))
        self.ms.heartbeat()
        self.ms.arm()

    def tearDown(self):
        if self.ms.state is not State.DEAD:
            self.ms.close()
        self.tmp.cleanup()

    def add_corroboration(self):
        self.ms.anomaly("sensor.alpha", 1.0)
        self.ms.anomaly("sensor.beta", 1.0)

    def test_heartbeat_required_before_arm(self):
        other = MorningStar(Config(audit_path=str(Path(self.tmp.name) / "other.jsonl")))
        try:
            with self.assertRaises(Violation):
                other.arm()
        finally:
            other.close()

    def test_anomaly_warns_then_corroborates(self):
        self.ms.anomaly("sensor.alpha")
        self.assertEqual(self.ms.state, State.WARN)
        self.ms.anomaly("sensor.beta")
        self.assertEqual(self.ms.state, State.HARDEN)
        self.assertTrue(self.ms.corroborated())

    def test_bad_evidence_rejected(self):
        with self.assertRaises(ValueError):
            self.ms.anomaly("", 1)
        with self.assertRaises(ValueError):
            self.ms.anomaly("sensor", float("nan"))
        with self.assertRaises(ValueError):
            self.ms.anomaly("sensor", 1.1)

    def test_evidence_source_limit(self):
        self.ms.cfg.max_evidence_sources = 2
        self.ms.anomaly("one")
        self.ms.anomaly("two")
        with self.assertRaises(Violation):
            self.ms.anomaly("three")

    def test_user_compromise_requires_second_channel(self):
        self.ms.anomaly("one")
        self.ms.anomaly("two")
        self.ms.user_compromised = True
        self.ms.second_channel_ok = False
        self.assertFalse(self.ms.corroborated())
        self.ms.second_channel(True)
        self.assertTrue(self.ms.corroborated())

    def test_false_positive_budget_blocks_escalation(self):
        self.ms.cfg.fp_budget = 1
        self.ms.record_false_positive()  # one false positive is tolerated
        self.assertTrue(self.ms.fp_trust_available())
        self.ms.record_false_positive()  # budget exceeded
        self.add_corroboration()
        self.assertEqual(self.ms.state, State.WARN)
        self.assertFalse(self.ms.fp_trust_available())

    def test_proposals_never_execute_and_require_corroboration(self):
        with self.assertRaises(Violation):
            self.ms.act("close_egress")
        self.add_corroboration()
        result = self.ms.act("close_egress")
        self.assertEqual(result["status"], "PENDING_HUMAN_REVIEW")
        self.assertFalse(result["executes"])

    def test_destructive_actions_are_denied(self):
        for action in ("revoke_root_creds", "wipe_cache", "factory_reset", "spoof_response"):
            with self.assertRaises(Violation):
                self.ms.act(action)

    def test_human_approval_requires_verifier_and_never_executes(self):
        self.add_corroboration()
        pending = self.ms.act("close_egress")
        with self.assertRaises(Violation):
            self.ms.approve("operator-token")
        self.ms.approval_verifier = lambda credential, action, nonce: (
            credential == "valid-token" and nonce == pending["nonce"]
        )
        result = self.ms.approve("valid-token")
        self.assertEqual(result["status"], "AUTHORIZED_FOR_EXTERNAL_POLICY_REVIEW")
        self.assertFalse(result["executes"])
        self.assertEqual(self.ms.state, State.DEESCALATE)

    def test_failed_approval_does_not_consume_pending_proposal(self):
        self.add_corroboration()
        self.ms.approval_verifier = lambda *_: False
        self.ms.act("close_egress")
        with self.assertRaises(Violation):
            self.ms.approve("bad-token")
        self.assertIsNotNone(self.ms.pending)

    def test_deadman_is_terminal(self):
        self.ms.die("test")
        self.assertEqual(self.ms.state, State.DEAD)
        with self.assertRaises(Dead):
            self.ms.heartbeat()
        with self.assertRaises(Dead):
            self.ms.snapshot()

    def test_late_heartbeat_cannot_rescue_expired_deadman(self):
        self.ms.close()
        late = MorningStar(Config(
            audit_path=str(Path(self.tmp.name) / "late.jsonl"),
            deadman_secs=0.10,
            watchdog_interval=1.0,
        ))
        late.heartbeat()
        late.arm()
        time.sleep(0.15)
        with self.assertRaises(Dead):
            late.heartbeat()
        self.assertEqual(late.state, State.DEAD)

    def test_deny_without_pending_request_is_rejected(self):
        with self.assertRaises(Violation):
            self.ms.deny()

    def test_watchdog_expires_without_operator_heartbeat(self):
        self.ms.close()
        short_audit = str(Path(self.tmp.name) / "short.jsonl")
        short = MorningStar(Config(
            audit_path=short_audit,
            deadman_secs=0.12,
            watchdog_interval=0.01,
        ))
        short.heartbeat()
        short.arm()
        time.sleep(0.25)
        self.assertEqual(short.state, State.DEAD)

    def test_audit_chain_survives_restart(self):
        self.ms.close()
        restarted = MorningStar(Config(audit_path=self.audit, deadman_secs=5))
        try:
            restarted.heartbeat()
            restarted.arm()
            self.assertEqual(restarted.state, State.MONITOR)
        finally:
            restarted.close()

    def test_tampered_audit_fails_closed(self):
        self.ms.close()
        records = [json.loads(line) for line in Path(self.audit).read_text().splitlines()]
        records[0]["kind"] = "tampered"
        Path(self.audit).write_text("\n".join(json.dumps(row) for row in records) + "\n")
        with self.assertRaises(AuditIntegrityError):
            MorningStar(Config(audit_path=self.audit))

    def test_false_positive_budget_survives_restart(self):
        self.ms.cfg.fp_budget = 1
        self.ms.record_false_positive()
        self.ms.record_false_positive()
        self.ms.close()
        restarted = MorningStar(Config(
            audit_path=self.audit,
            deadman_secs=5,
            fp_budget=1,
        ))
        try:
            self.assertFalse(restarted.fp_trust_available())
        finally:
            restarted.close()

    def test_secret_wiping_configuration_is_rejected(self):
        with self.assertRaises(ValueError):
            Config(wipe_secrets_on_death=True).validate()

    def test_confidence_is_bounded(self):
        self.add_corroboration()
        score = self.ms.confidence_score()
        self.assertGreaterEqual(score, 0.0)
        self.assertLessEqual(score, 1.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
