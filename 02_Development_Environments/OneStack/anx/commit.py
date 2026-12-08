"""Fail-closed chain-v2 T6 commit and receipt-bound T7 projection adapters."""
from __future__ import annotations
from dataclasses import dataclass
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import tempfile
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
CHAIN_FILE = ROOT / "06_Ledger" / "chain.py"
DEFAULT_LEDGER = ROOT / "06_Ledger" / "events.jsonl"
DEFAULT_PROJECTION = Path("/dev/shm/anx_shm")


@dataclass(frozen=True)
class AuthorityDecision:
    verified: bool
    subject: str
    scope: str
    evidence_digest: str
    transaction_id: str
    reason: str = ""


@dataclass(frozen=True)
class WriteGateDecision:
    open: bool
    policy_id: str
    reason: str = ""


def _load_chain():
    spec = importlib.util.spec_from_file_location("arcanexus_chain_v2", CHAIN_FILE)
    if spec is None or spec.loader is None:
        raise RuntimeError("canonical chain-v2 module unavailable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ChainV2Store:
    def __init__(self, path: Path = DEFAULT_LEDGER):
        self.path = Path(path)
        self.chain = _load_chain()

    def verify(self) -> dict[str, Any]:
        result = self.chain.verify_chain(self.path)
        if not result.get("ok"):
            raise RuntimeError("canonical ledger verification failed: " + str(result))
        if result.get("mode") not in ("sha256-chain-v2", "empty"):
            raise RuntimeError("canonical ledger is not chain-v2")
        return result

    def head(self) -> str | None:
        return self.verify().get("head")

    def append_commit(self, details: dict[str, Any], expected_head: str | None,
                      idempotency_key: str) -> dict[str, Any]:
        return self.chain.append_event_if_head(
            "ONESTACK_T6_COMMIT", details, expected_head, self.path, idempotency_key
        )


class SharedStateProjection:
    """Atomic JSON projection file, not a POSIX shm mapping."""
    def __init__(self, path: Path = DEFAULT_PROJECTION):
        self.path = Path(path)

    def preflight(self) -> None:
        parent = self.path.parent
        if not parent.is_dir():
            raise RuntimeError("T7_TARGET_UNAVAILABLE: projection parent does not exist")
        if not os.access(parent, os.W_OK | os.X_OK):
            raise RuntimeError("T7_TARGET_UNAVAILABLE: projection parent is not writable")
        if self.path.exists() and not self.path.is_file():
            raise RuntimeError("T7_TARGET_INVALID: projection target is not a regular file")

    def publish(self, receipt: dict[str, Any], candidate: dict[str, Any]) -> dict[str, Any]:
        self.preflight()
        payload = {
            "schema": "arcanexus.shared-state-projection.v1",
            "principle": "00777",
            "transaction_id": receipt["transaction_id"],
            "ledger_mode": "sha256-chain-v2",
            "ledger_head": receipt["ledger_head"],
            "ledger_record_sha256": receipt["record_sha256"],
            "ledger_prev": receipt["ledger_prev"],
            "source_hash": candidate["source_hash"],
            "program_digest": candidate["program_digest"],
            "scratch_digest": candidate["scratch_digest"],
            "scratch": candidate["scratch"],
            "committed": candidate["committed"],
        }
        encoded = (json.dumps(payload, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
        fd, temp_name = tempfile.mkstemp(prefix=".anx-shm-", suffix=".tmp", dir=str(self.path.parent))
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(encoded)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp_name, self.path)
            dir_fd = os.open(self.path.parent, os.O_RDONLY)
            try:
                os.fsync(dir_fd)
            finally:
                os.close(dir_fd)
        except Exception:
            try:
                os.unlink(temp_name)
            except OSError:
                pass
            raise
        return {
            "ok": True, "path": str(self.path),
            "sha256": hashlib.sha256(encoded).hexdigest(),
            "transaction_id": payload["transaction_id"],
            "ledger_head": payload["ledger_head"],
        }


class T6CommitError(RuntimeError):
    pass


class T7ProjectionError(RuntimeError):
    def __init__(self, message: str, receipt: dict[str, Any]):
        super().__init__(message)
        self.receipt = receipt


class T6T7Committer:
    def __init__(self, *, ledger: ChainV2Store | None = None,
                 projection: SharedStateProjection | None = None):
        self.ledger = ledger or ChainV2Store()
        self.projection = projection or SharedStateProjection()

    @staticmethod
    def transaction_id(candidate: dict[str, Any]) -> str:
        material = {
            "actor": candidate["actor"],
            "source_hash": candidate["source_hash"],
            "program_digest": candidate["program_digest"],
            "committed": sorted(candidate["committed"]),
            "scratch_digest": candidate["scratch_digest"],
        }
        raw = json.dumps(material, sort_keys=True, separators=(",", ":")).encode()
        return hashlib.sha256(b"ArcaneXus:T0-T7:transaction:v1:" + raw).hexdigest()

    def commit(self, candidate: dict[str, Any], authority: AuthorityDecision,
               gate: WriteGateDecision) -> dict[str, Any]:
        txid = self.transaction_id(candidate)
        if not isinstance(authority, AuthorityDecision):
            raise T6CommitError("AUTHORITY_UNVERIFIED: verifier did not return typed evidence")
        if (not authority.verified or authority.subject != "1121 ROOT"
                or authority.scope != "arcanexus.t6.commit" or not authority.evidence_digest
                or authority.transaction_id != txid):
            raise T6CommitError("AUTHORITY_UNVERIFIED: evidence is invalid, out of scope, or not bound to this transaction")
        if not isinstance(gate, WriteGateDecision) or not gate.open or not gate.policy_id:
            raise T6CommitError("WRITE_GATE_LOCKED: no valid open write-gate decision")
        # Preflight T7 before making an irreversible T6 append.
        self.projection.preflight()
        before = self.ledger.verify()
        details = {
            "schema": "arcanexus.onestack.commit.v1",
            "transaction_id": txid,
            "actor": candidate["actor"],
            "source_hash": candidate["source_hash"],
            "program_digest": candidate["program_digest"],
            "scratch_digest": candidate["scratch_digest"],
            "committed": sorted(candidate["committed"]),
            "authority_subject": authority.subject,
            "authority_scope": authority.scope,
            "authority_evidence_digest": authority.evidence_digest,
            "write_policy_id": gate.policy_id,
        }
        appended = self.ledger.append_commit(details, before.get("head"), txid)
        after = self.ledger.verify()
        if (not after.get("ok") or after.get("mode") != "sha256-chain-v2"
                or after.get("count") != before.get("count", 0) + 1
                or after.get("head") != appended.get("sha256")
                or appended.get("prev") != before.get("head")):
            raise T6CommitError("T6_POST_APPEND_VERIFICATION_FAILED")
        receipt = {
            "ok": True,
            "transaction_id": txid,
            "ledger_mode": "sha256-chain-v2",
            "ledger_prev": appended["prev"],
            "ledger_head": after["head"],
            "record_sha256": appended["sha256"],
            "ledger_count": after["count"],
        }
        try:
            projection = self.projection.publish(receipt, candidate)
        except Exception as exc:
            raise T7ProjectionError(str(exc), receipt) from exc
        return {"t6": receipt, "t7": projection}
