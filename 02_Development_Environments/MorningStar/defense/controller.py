#!/usr/bin/env python3
"""
MorningStar defensive monitoring controller.

Safety boundary:
- Monitoring, evidence recording, alerts, and defensive proposals only.
- No autonomous coercion, violence, credential revocation, wiping, or actuation.
- Human approval authorizes a proposal for an external policy engine to evaluate;
  it does not execute the proposal.
- A heartbeat is mandatory before arming and is checked synchronously on every
  public operation as well as by the watchdog.
- DEAD is terminal for this controller instance. Construct a new instance only
  after an operator has performed an independent recovery procedure.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import secrets
import threading
import time
from collections import deque
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any, Callable


class State(Enum):
    IDLE = 0
    MONITOR = 1
    WIDEN = 2
    WARN = 3
    HARDEN = 4
    SHELTER = 5
    ESCALATE_HUMAN = 6
    DEESCALATE = 7
    POSTMORTEM = 8
    DEAD = 9


class Violation(RuntimeError):
    """A safety or lifecycle invariant was breached."""


class AuditIntegrityError(Violation):
    """The existing audit chain is invalid; operation must not continue."""


class Dead(Violation):
    """The heartbeat expired or the controller entered its terminal state."""


@dataclass(frozen=True)
class Action:
    name: str
    tier: int
    reversible: bool
    requires_human: bool = False
    description: str = ""


@dataclass
class Config:
    min_sources: int = 2
    base_rate: float = 0.02
    fp_budget: int = 3
    decay_secs: float = 90.0
    deadman_secs: float = 300.0
    approval_secs: float = 120.0
    audit_path: str = "morningstar.defense.audit.jsonl"
    max_evidence_sources: int = 64
    watchdog_interval: float = 0.25
    wipe_secrets_on_death: bool = False

    def validate(self) -> None:
        if self.min_sources < 2:
            raise ValueError("min_sources must be >= 2")
        if not 0.0 < self.base_rate < 1.0:
            raise ValueError("base_rate must be between 0 and 1")
        if self.fp_budget < 0:
            raise ValueError("fp_budget cannot be negative")
        if self.decay_secs <= 0 or self.deadman_secs <= 0:
            raise ValueError("decay_secs and deadman_secs must be positive")
        if self.approval_secs <= 0 or self.watchdog_interval <= 0:
            raise ValueError("approval_secs and watchdog_interval must be positive")
        if self.max_evidence_sources < self.min_sources:
            raise ValueError("max_evidence_sources must be >= min_sources")
        if self.wipe_secrets_on_death:
            raise ValueError("secret deletion on shutdown is prohibited")


# Labels for auditable proposals, not executable adapters.
ACTIONS: dict[str, Action] = {
    "log": Action("log", 0, True, description="Record an event for review."),
    "warn": Action("warn", 1, True, description="Prepare a warning for operator review."),
    "preserve_comms": Action("preserve_comms", 2, True, description="Propose preserving communication availability."),
    "close_egress": Action("close_egress", 2, True, True, "Propose a scoped egress restriction for policy review."),
    "rotate_keys": Action("rotate_keys", 2, True, True, "Propose key rotation; never performs it."),
    "quarantine": Action("quarantine", 2, True, True, "Propose isolation of a system owned by the operator."),
    "prepare_emergency_info": Action("prepare_emergency_info", 3, True, description="Prepare emergency information for a human."),
    "shelter_guidance": Action("shelter_guidance", 3, True, description="Prepare non-coercive shelter guidance."),
}

_FORBIDDEN_ACTIONS = frozenset({
    "block_route", "spoof_response", "revoke_session", "revoke_root_creds",
    "wipe_cache", "factory_reset", "disable_safety", "physical_actuation",
})


class MorningStar:
    def __init__(
        self,
        cfg: Config | None = None,
        *,
        approval_verifier: Callable[[str, Action, str], bool] | None = None,
    ):
        self.cfg = cfg or Config()
        self.cfg.validate()
        self.approval_verifier = approval_verifier
        self.state = State.IDLE
        self.evidence: dict[str, float] = {}
        self.false_positives: deque[float] = deque()
        self.pending: dict[str, Any] | None = None
        self.user_compromised = False
        self.second_channel_ok = False
        self._tier_clock = time.monotonic()
        self._deadline = 0.0
        self._lock = threading.RLock()
        self._halt = threading.Event()
        self._watcher: threading.Thread | None = None
        self._audit_file = Path(self.cfg.audit_path)
        self._prev_hash = self._verify_existing_audit()
        self.false_positives.extend(self._restore_false_positives())
        self._closed = False
        self._audit("initialized", audit_head=self._prev_hash)
        self._watcher = threading.Thread(
            target=self._deadman_loop,
            name="morningstar-deadman",
            daemon=True,
        )
        self._watcher.start()

    # ---------- durable audit chain ----------

    @staticmethod
    def _canonical(record: dict[str, Any]) -> str:
        return json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False)

    @classmethod
    def _record_hash(cls, previous: str, body: dict[str, Any]) -> str:
        return hashlib.sha256((previous + cls._canonical(body)).encode("utf-8")).hexdigest()

    def _verify_existing_audit(self) -> str:
        if not self._audit_file.exists():
            return "0" * 64
        previous = "0" * 64
        try:
            with self._audit_file.open("r", encoding="utf-8") as stream:
                for line_number, line in enumerate(stream, 1):
                    if not line.strip():
                        continue
                    record = json.loads(line)
                    stored_prev = record.pop("prev")
                    stored_hash = record.pop("hash")
                    if stored_prev != previous:
                        raise AuditIntegrityError(f"audit prev mismatch at line {line_number}")
                    calculated = self._record_hash(previous, record)
                    if not secrets.compare_digest(stored_hash, calculated):
                        raise AuditIntegrityError(f"audit hash mismatch at line {line_number}")
                    previous = stored_hash
        except AuditIntegrityError:
            raise
        except Exception as exc:
            raise AuditIntegrityError(f"cannot verify audit file: {exc}") from exc
        return previous

    def _restore_false_positives(self) -> list[float]:
        """Restore the rolling 24-hour false-positive budget from verified audit."""
        if not self._audit_file.exists():
            return []
        cutoff = time.time() - 86400.0
        restored: list[float] = []
        with self._audit_file.open("r", encoding="utf-8") as stream:
            for line in stream:
                if not line.strip():
                    continue
                record = json.loads(line)
                if record.get("kind") == "false_positive":
                    timestamp = float(record["t"])
                    if timestamp >= cutoff:
                        restored.append(timestamp)
        return restored

    def _audit(self, kind: str, **data: Any) -> None:
        body = {"t": time.time(), "kind": kind, "state": self.state.name, **data}
        digest = self._record_hash(self._prev_hash, body)
        record = {**body, "prev": self._prev_hash, "hash": digest}
        self._audit_file.parent.mkdir(parents=True, exist_ok=True)
        with self._audit_file.open("a", encoding="utf-8") as stream:
            stream.write(self._canonical(record) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
        self._prev_hash = digest

    # ---------- lifecycle / dead-man ----------

    def _assert_live(self) -> None:
        if self.state in (State.POSTMORTEM, State.DEAD) or self._closed:
            raise Dead("controller is terminal")
        if self._deadline == 0.0:
            raise Violation("heartbeat required before operation")
        if time.monotonic() >= self._deadline:
            self._die_locked("heartbeat expired")
            raise Dead("heartbeat expired")

    def heartbeat(self) -> None:
        with self._lock:
            if self.state in (State.POSTMORTEM, State.DEAD) or self._closed:
                raise Dead("DEAD is terminal; create a new controller after recovery")
            now = time.monotonic()
            if self._deadline and now >= self._deadline:
                self._die_locked("late heartbeat")
                raise Dead("heartbeat arrived after its deadline")
            self._deadline = now + self.cfg.deadman_secs
            self._audit("heartbeat")

    touch = heartbeat

    def arm(self) -> None:
        with self._lock:
            self._assert_live()
            if self.state is not State.IDLE:
                raise Violation(f"arm requires IDLE, got {self.state.name}")
            self._move(State.MONITOR)
            self._audit("armed")

    def _deadman_loop(self) -> None:
        while not self._halt.wait(self.cfg.watchdog_interval):
            with self._lock:
                if self.state in (State.POSTMORTEM, State.DEAD):
                    return
                if self._deadline and time.monotonic() >= self._deadline:
                    self._die_locked("heartbeat expired")

    def die(self, reason: str = "manual postmortem") -> None:
        with self._lock:
            self._die_locked(reason)

    def _die_locked(self, reason: str) -> None:
        if self.state is State.DEAD:
            return
        try:
            self._audit("death", reason=reason)
        finally:
            self.state = State.POSTMORTEM
            try:
                self._audit("teardown", evidence_count=len(self.evidence))
            finally:
                self.evidence.clear()
                self.pending = None
                self.user_compromised = False
                self.second_channel_ok = False
                self._deadline = 0.0
                self.state = State.DEAD
                self._closed = True
                try:
                    self._audit("dead")
                finally:
                    self._halt.set()

    def close(self) -> None:
        self.die("operator closed controller")
        watcher = self._watcher
        if watcher and watcher is not threading.current_thread():
            watcher.join(timeout=max(1.0, self.cfg.watchdog_interval * 4))

    # ---------- evidence / confidence ----------

    def anomaly(self, source: str, weight: float = 1.0) -> None:
        if not isinstance(source, str) or not source.strip():
            raise ValueError("source must be a non-empty identifier")
        if not math.isfinite(weight) or not 0.0 <= weight <= 1.0:
            raise ValueError("weight must be finite and between 0 and 1")
        with self._lock:
            self._assert_live()
            if self.state not in (
                State.MONITOR, State.WIDEN, State.WARN, State.HARDEN,
                State.SHELTER, State.ESCALATE_HUMAN, State.DEESCALATE,
            ):
                raise Violation("anomaly accepted only while monitoring")
            if self.state is State.DEESCALATE:
                self._move(State.MONITOR)
            if source not in self.evidence and len(self.evidence) >= self.cfg.max_evidence_sources:
                raise Violation("evidence source limit reached")
            self.evidence[source] = max(self.evidence.get(source, 0.0), weight)
            self._audit("anomaly", source=source, weight=weight)
            if self.state is State.MONITOR:
                self._move(State.WIDEN)
                self._move(State.WARN)
                self._audit("warning", confidence=self.confidence(), source_count=len(self.evidence))
            if self.corroborated() and self.fp_trust_available():
                self._advance()

    def confidence_score(self) -> float:
        """Bayesian-style score assuming distinct source IDs are independent.

        This is a model score, not proof of source independence or physical truth.
        """
        log_odds = math.log(self.cfg.base_rate / (1.0 - self.cfg.base_rate))
        for weight in self.evidence.values():
            log_odds += math.log(3.0) * weight
        odds = math.exp(min(log_odds, 700.0))
        return odds / (1.0 + odds)

    def confidence(self) -> str:
        if not self.evidence:
            return "NONE"
        score = self.confidence_score()
        if len(self.evidence) >= self.cfg.min_sources + 1 and score >= 0.75:
            return "HIGH"
        if len(self.evidence) >= self.cfg.min_sources and score >= 0.35:
            return "MEDIUM"
        return "LOW"

    def corroborated(self) -> bool:
        ok = len(self.evidence) >= self.cfg.min_sources
        if self.user_compromised:
            ok = ok and self.second_channel_ok
        return ok

    def second_channel(self, ok: bool) -> None:
        with self._lock:
            self._assert_live()
            if not isinstance(ok, bool):
                raise ValueError("second-channel result must be boolean")
            self.user_compromised = True
            self.second_channel_ok = ok
            self._audit("second_channel", ok=ok)
            if self.corroborated() and self.fp_trust_available():
                self._advance()

    def record_false_positive(self) -> int:
        with self._lock:
            self._assert_live()
            now = time.time()
            cutoff = now - 86400.0
            while self.false_positives and self.false_positives[0] < cutoff:
                self.false_positives.popleft()
            self.false_positives.append(now)
            self._audit("false_positive", count_24h=len(self.false_positives))
            return len(self.false_positives)

    def fp_trust_available(self) -> bool:
        now = time.time()
        cutoff = now - 86400.0
        while self.false_positives and self.false_positives[0] < cutoff:
            self.false_positives.popleft()
        return len(self.false_positives) <= self.cfg.fp_budget

    # ---------- state transitions ----------

    def _move(self, target: State) -> None:
        if target is self.state:
            return
        allowed = {
            State.IDLE: {State.MONITOR, State.POSTMORTEM, State.DEAD},
            State.MONITOR: {State.WIDEN, State.POSTMORTEM, State.DEAD},
            State.WIDEN: {State.WARN, State.DEESCALATE, State.ESCALATE_HUMAN, State.POSTMORTEM, State.DEAD},
            State.WARN: {State.HARDEN, State.DEESCALATE, State.ESCALATE_HUMAN, State.POSTMORTEM, State.DEAD},
            State.HARDEN: {State.SHELTER, State.DEESCALATE, State.ESCALATE_HUMAN, State.POSTMORTEM, State.DEAD},
            State.SHELTER: {State.ESCALATE_HUMAN, State.DEESCALATE, State.POSTMORTEM, State.DEAD},
            State.ESCALATE_HUMAN: {State.DEESCALATE, State.POSTMORTEM, State.DEAD},
            State.DEESCALATE: {State.MONITOR, State.POSTMORTEM, State.DEAD},
            State.POSTMORTEM: {State.DEAD},
            State.DEAD: set(),
        }
        if target not in allowed[self.state]:
            raise Violation(f"invalid transition {self.state.name} -> {target.name}")
        self._audit("transition", to=target.name)
        self.state = target
        self._tier_clock = time.monotonic()

    def _advance(self) -> None:
        ladder = {
            State.WARN: State.HARDEN,
            State.HARDEN: State.SHELTER,
            State.SHELTER: State.ESCALATE_HUMAN,
        }
        target = ladder.get(self.state)
        if target is not None:
            self._move(target)
            if target is State.ESCALATE_HUMAN:
                self._audit("human_review_required", reason="corroborated evidence")

    # ---------- proposal registry / human approval ----------

    def act(self, name: str) -> dict[str, Any]:
        if name in _FORBIDDEN_ACTIONS:
            raise Violation(f"{name}: destructive or coercive action is prohibited")
        action = ACTIONS.get(name)
        if action is None:
            raise Violation(f"unknown action: {name}")
        with self._lock:
            self._assert_live()
            if self.state is State.IDLE:
                raise Violation("controller must be armed before proposals are created")
            if not action.reversible or action.tier > 3:
                raise Violation(f"{name}: action exceeds defensive proposal boundary")
            if action.tier >= 2 and not self.corroborated():
                raise Violation(f"{name}: corroborated evidence required")
            if action.requires_human:
                if self.pending is not None:
                    raise Violation("another proposal is already pending")
                nonce = secrets.token_urlsafe(24)
                expires = time.monotonic() + self.cfg.approval_secs
                self.pending = {"action": action, "nonce": nonce, "expires": expires}
                if self.state is not State.ESCALATE_HUMAN:
                    self._move(State.ESCALATE_HUMAN)
                self._audit("proposal_pending", action=name, nonce_hash=hashlib.sha256(nonce.encode()).hexdigest())
                return {"status": "PENDING_HUMAN_REVIEW", "action": name, "nonce": nonce, "executes": False}
            self._audit("proposal_recorded", action=name, executes=False)
            return {"status": "PROPOSED_ONLY", "action": name, "executes": False}

    def approve(self, credential: str) -> dict[str, Any]:
        with self._lock:
            self._assert_live()
            if self.pending is None:
                raise Violation("nothing pending")
            pending = self.pending
            if time.monotonic() >= pending["expires"]:
                self.pending = None
                self._audit("approval_expired", action=pending["action"].name)
                raise Violation("approval window expired")
            if self.approval_verifier is None:
                raise Violation("no authenticated approval verifier configured")
            if not isinstance(credential, str) or not credential:
                raise Violation("approval credential required")
            action: Action = pending["action"]
            nonce: str = pending["nonce"]
            try:
                verified = self.approval_verifier(credential, action, nonce)
            except Exception as exc:
                self._audit("approval_verifier_error", action=action.name, error=type(exc).__name__)
                raise Violation("approval verifier failed closed") from exc
            if verified is not True:
                self._audit("approval_rejected", action=action.name)
                raise Violation("human approval authentication failed")
            self.pending = None
            self._audit("human_authorized_proposal", action=action.name, executes=False)
            self._move(State.DEESCALATE)
            return {"status": "AUTHORIZED_FOR_EXTERNAL_POLICY_REVIEW", "action": action.name, "executes": False}

    def deny(self) -> None:
        with self._lock:
            self._assert_live()
            if self.pending is None:
                raise Violation("nothing pending")
            self._audit("human_denied", action=self.pending["action"].name)
            self.pending = None
            if self.state is not State.DEESCALATE:
                self._move(State.DEESCALATE)

    # ---------- decay / operator view ----------

    def tick(self) -> None:
        with self._lock:
            self._assert_live()
            if self.state is State.ESCALATE_HUMAN:
                if self.pending and time.monotonic() >= self.pending["expires"]:
                    expired = self.pending["action"].name
                    self.pending = None
                    self._audit("proposal_expired", action=expired)
                    self._move(State.DEESCALATE)
                return
            if self.state in (State.WIDEN, State.WARN, State.HARDEN, State.SHELTER):
                if time.monotonic() - self._tier_clock >= self.cfg.decay_secs:
                    self._move(State.DEESCALATE)
            elif self.state is State.DEESCALATE:
                if time.monotonic() - self._tier_clock >= self.cfg.decay_secs:
                    self.evidence.clear()
                    self.user_compromised = False
                    self.second_channel_ok = False
                    self._move(State.MONITOR)
                    self._audit("evidence_cleared")

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            self._assert_live()
            return {
                "state": self.state.name,
                "confidence": self.confidence(),
                "confidence_score": round(self.confidence_score(), 6),
                "evidence_sources": sorted(self.evidence),
                "corroborated": self.corroborated(),
                "false_positives_24h": len(self.false_positives),
                "fp_trust_available": self.fp_trust_available(),
                "pending_action": self.pending["action"].name if self.pending else None,
                "execution_enabled": False,
                "heartbeat_remaining_secs": max(0.0, self._deadline - time.monotonic()),
            }

    def postmortem(self) -> None:
        self.die("manual postmortem")


__all__ = [
    "Action", "ACTIONS", "AuditIntegrityError", "Config", "Dead",
    "MorningStar", "State", "Violation",
]
