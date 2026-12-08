import json
import tempfile
import unittest
from pathlib import Path

from anx.commit import (
    AuthorityDecision, WriteGateDecision, ChainV2Store,
    SharedStateProjection, T6T7Committer,
)
from anx.governed import T0T7Adapter

PROGRAM = ":theta 00777\n:actor 1121 ROOT\npush 4\nstore a\ncommit a\nhalt\n"
GATE = WriteGateDecision(True, "test-policy-v1")


def configured(td, authority="valid", gate=GATE):
    root = Path(td)
    store = ChainV2Store(root / "events.jsonl")
    projection = SharedStateProjection(root / "anx_shm")
    committer = T6T7Committer(ledger=store, projection=projection)
    if authority == "valid":
        verifier = lambda intent, candidate: AuthorityDecision(
            True, "1121 ROOT", "arcanexus.t6.commit", "test-evidence-digest",
            T6T7Committer.transaction_id(candidate)
        )
    elif authority is None:
        verifier = None
    else:
        verifier = lambda intent, candidate: authority
    adapter = T0T7Adapter(
        ledger_head=store.head,
        authority_verifier=verifier,
        write_gate=(lambda intent: gate) if gate is not None else None,
        committer=committer,
    )
    return adapter, store, projection


class T6T7IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.intent = {"actor": "1121 ROOT", "verb": "simulate", "expect": ["a"]}

    def test_default_authority_absent_blocks_t6_and_ledger_unchanged(self):
        with tempfile.TemporaryDirectory() as td:
            store = ChainV2Store(Path(td) / "events.jsonl")
            before = store.verify()
            adapter = T0T7Adapter(ledger_head=store.head)
            result = adapter.run(self.intent, PROGRAM)
            self.assertEqual(result.abort["code"], "AUTHORITY_UNVERIFIED")
            self.assertEqual(store.verify()["count"], before["count"])

    def test_invalid_authority_blocks_t6(self):
        with tempfile.TemporaryDirectory() as td:
            invalid = AuthorityDecision(False, "1121 ROOT", "arcanexus.t6.commit", "bad", "wrong-tx")
            adapter, store, _ = configured(td, authority=invalid)
            result = adapter.run(self.intent, PROGRAM)
            self.assertEqual(result.abort["code"], "AUTHORITY_UNVERIFIED")
            self.assertEqual(store.verify()["count"], 0)

    def test_wrong_subject_or_scope_blocks_t6(self):
        with tempfile.TemporaryDirectory() as td:
            invalid = AuthorityDecision(True, "operator", "arcanexus.t6.commit", "digest", "wrong-tx")
            adapter, store, _ = configured(td, authority=invalid)
            result = adapter.run(self.intent, PROGRAM)
            self.assertEqual(result.abort["code"], "AUTHORITY_UNVERIFIED")
            self.assertEqual(store.verify()["count"], 0)

    def test_wrong_transaction_binding_blocks_t6(self):
        with tempfile.TemporaryDirectory() as td:
            invalid = AuthorityDecision(True, "1121 ROOT", "arcanexus.t6.commit", "digest", "other-transaction")
            adapter, store, _ = configured(td, authority=invalid)
            result = adapter.run(self.intent, PROGRAM)
            self.assertEqual(result.abort["code"], "AUTHORITY_UNVERIFIED")
            self.assertEqual(store.verify()["count"], 0)

    def test_closed_write_gate_blocks_t6(self):
        with tempfile.TemporaryDirectory() as td:
            adapter, store, _ = configured(td, gate=WriteGateDecision(False, "locked"))
            result = adapter.run(self.intent, PROGRAM)
            self.assertEqual(result.abort["code"], "WRITE_GATE_LOCKED")
            self.assertEqual(store.verify()["count"], 0)

    def test_corrupt_ledger_blocks_t6(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "events.jsonl"
            path.write_text('{"corrupt":true}\n')
            store = ChainV2Store(path)
            projection = SharedStateProjection(Path(td) / "anx_shm")
            def valid_authority(intent, candidate):
                return AuthorityDecision(True, "1121 ROOT", "arcanexus.t6.commit",
                    "test-evidence-digest", T6T7Committer.transaction_id(candidate))
            adapter = T0T7Adapter(
                ledger_head=lambda: None,
                authority_verifier=valid_authority,
                write_gate=lambda intent: GATE,
                committer=T6T7Committer(ledger=store, projection=projection),
            )
            result = adapter.run(self.intent, PROGRAM)
            self.assertEqual(result.abort["code"], "COMMIT_FAILED")
            self.assertFalse(store.chain.verify_chain(path)["ok"])

    def test_t6_append_failure_never_publishes_t7(self):
        with tempfile.TemporaryDirectory() as td:
            adapter, store, projection = configured(td)
            calls = []
            projection.publish = lambda *args: calls.append("T7")
            store.append_commit = lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("injected append failure"))
            result = adapter.run(self.intent, PROGRAM)
            self.assertEqual(result.abort["stage"], "T6")
            self.assertEqual(calls, [])
            self.assertEqual(store.verify()["count"], 0)

    def test_successful_t6_appends_exactly_one_chain_v2_record(self):
        with tempfile.TemporaryDirectory() as td:
            adapter, store, _ = configured(td)
            result = adapter.run(self.intent, PROGRAM)
            verified = store.verify()
            self.assertEqual(result.status, "COMMITTED")
            self.assertEqual(verified["mode"], "sha256-chain-v2")
            self.assertEqual(verified["count"], 1)
            self.assertEqual(verified["head"], result.commit_receipt["ledger_head"])

    def test_successful_t6_t7_projection_correlates_to_receipt(self):
        with tempfile.TemporaryDirectory() as td:
            adapter, store, projection = configured(td)
            result = adapter.run(self.intent, PROGRAM)
            data = json.loads(projection.path.read_text())
            self.assertEqual(result.stages[-2:], ["T6:COMMITTED_CHAIN_V2", "T7:SHARED_STATE_COMMITTED"])
            self.assertEqual(data["ledger_head"], result.commit_receipt["ledger_head"])
            self.assertEqual(data["ledger_record_sha256"], result.commit_receipt["record_sha256"])
            self.assertEqual(data["transaction_id"], result.commit_receipt["transaction_id"])
            self.assertEqual(data["scratch"], result.scratch)

    def test_unavailable_t7_target_preflights_before_t6(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            store = ChainV2Store(root / "events.jsonl")
            projection = SharedStateProjection(root / "missing" / "anx_shm")
            def valid_authority(intent, candidate):
                return AuthorityDecision(True, "1121 ROOT", "arcanexus.t6.commit",
                    "test-evidence-digest", T6T7Committer.transaction_id(candidate))
            adapter = T0T7Adapter(
                ledger_head=store.head,
                authority_verifier=valid_authority,
                write_gate=lambda intent: GATE,
                committer=T6T7Committer(ledger=store, projection=projection),
            )
            result = adapter.run(self.intent, PROGRAM)
            self.assertEqual(result.abort["stage"], "T6")
            self.assertEqual(store.verify()["count"], 0)

    def test_repeated_candidate_cannot_duplicate_commit(self):
        with tempfile.TemporaryDirectory() as td:
            adapter, store, _ = configured(td)
            first = adapter.run(self.intent, PROGRAM)
            second = adapter.run(self.intent, PROGRAM)
            self.assertEqual(first.status, "COMMITTED")
            self.assertEqual(second.status, "BLOCKED_COMMIT")
            self.assertEqual(store.verify()["count"], 1)
            self.assertIn("duplicate", second.abort["reason"])

    def test_head_change_during_validation_aborts_before_commit(self):
        with tempfile.TemporaryDirectory() as td:
            store = ChainV2Store(Path(td) / "events.jsonl")
            calls = [0]
            def changing_head():
                calls[0] += 1
                return "head-a" if calls[0] == 1 else "head-b"
            adapter = T0T7Adapter(ledger_head=changing_head)
            result = adapter.run(self.intent, PROGRAM)
            self.assertEqual(result.abort["code"], "LEDGER_HEAD_CHANGED")
            self.assertEqual(store.verify()["count"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
