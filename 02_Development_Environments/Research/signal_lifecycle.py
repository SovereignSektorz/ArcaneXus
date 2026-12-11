#!/usr/bin/env python3
"""ArcaneXus GitHub opportunity lifecycle: gated, auditable, non-executing.

Tracks GitHub issues, bounties, and jobs. LIVE means submitted, not merged,
accepted, or paid. Those outcomes are independent evidence-backed fields.
This module never submits work, opens/merges PRs, or moves funds.
"""
from __future__ import annotations

import importlib.util
import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[2]
LEDGER_DIR = ROOT / "06_Ledger"
DEFAULT_LEDGER = LEDGER_DIR / "events.jsonl"
SHA_RE = re.compile(r"^[0-9a-f]{7,64}$")


class SignalState(str, Enum):
    CANDIDATE = "CANDIDATE"
    VALIDATED = "VALIDATED"
    PAPER = "PAPER"       # scope and implementation plan reviewed
    PILOT = "PILOT"       # implementation and verification in progress
    LIVE = "LIVE"         # submission delivered; not proof of merge/payment
    RETIRED = "RETIRED"


FORWARD_ORDER = [
    SignalState.CANDIDATE, SignalState.VALIDATED, SignalState.PAPER,
    SignalState.PILOT, SignalState.LIVE,
]


class TransitionError(Exception):
    """Invalid, skipped, or ungated lifecycle transition."""


def _nonempty(value: str | None) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _https_url(value: str | None) -> bool:
    if not _nonempty(value):
        return False
    parsed = urlparse(value.strip())
    return parsed.scheme == "https" and bool(parsed.netloc)


@dataclass(frozen=True)
class GateEvidence:
    source_url: str | None = None
    repository: str | None = None
    issue_number: int | None = None
    requirements_verified: bool = False
    eligibility_verified: bool = False
    acceptance_criteria: str | None = None
    scope: str | None = None
    implementation_plan: str | None = None
    branch: str | None = None
    commit_sha: str | None = None
    tests_passed: bool = False
    test_evidence_url: str | None = None
    submission_url: str | None = None
    failure_reason: str | None = None

    def validate_shape(self) -> None:
        if self.issue_number is not None and (
            isinstance(self.issue_number, bool) or not isinstance(self.issue_number, int)
            or self.issue_number < 1
        ):
            raise ValueError("issue_number must be a positive integer")


@dataclass
class Opportunity:
    opportunity_id: str
    title: str
    source_url: str
    repository: str
    state: SignalState = SignalState.CANDIDATE
    validation_cycle: int = 1
    submission_status: str = "NOT_SUBMITTED"
    pr_status: str = "UNKNOWN"
    merge_status: str = "UNKNOWN"
    payment_status: str = "UNVERIFIED"
    evidence_refs: list[str] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    history: list[dict] = field(default_factory=list)

    def __post_init__(self) -> None:
        for name in ("opportunity_id", "title", "source_url", "repository"):
            if not _nonempty(getattr(self, name)):
                raise ValueError(f"{name} must be non-empty")
        if not _https_url(self.source_url):
            raise ValueError("source_url must be HTTPS")
        if not isinstance(self.validation_cycle, int) or isinstance(self.validation_cycle, bool) or self.validation_cycle < 1:
            raise ValueError("validation_cycle must be a positive integer")


def _load_ledger():
    chain_file = LEDGER_DIR / "chain.py"
    spec = importlib.util.spec_from_file_location("arcanexus_ledger_chain", chain_file)
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load ArcaneXus evidence ledger")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _append(path: Path, event: str, details: dict) -> dict:
    # Append-only, hash-chained evidence. Caller remains responsible for
    # obtaining human-root authorization before invoking state-changing calls.
    return _load_ledger().append_event(event, details, Path(path))


def _snapshot(item: Opportunity) -> dict:
    return {
        "opportunity_id": item.opportunity_id, "title": item.title,
        "source_url": item.source_url, "repository": item.repository,
        "state": item.state.value, "validation_cycle": item.validation_cycle,
        "submission_status": item.submission_status, "pr_status": item.pr_status,
        "merge_status": item.merge_status, "payment_status": item.payment_status,
        "evidence_refs": list(item.evidence_refs),
        "created_at": item.created_at, "updated_at": item.updated_at,
    }


class SignalGateEngine:
    def __init__(self, ledger_path: Path = DEFAULT_LEDGER):
        self.ledger_path = Path(ledger_path)

    def _commit(self, item: Opportunity, target: SignalState, reason: str,
                evidence: GateEvidence | None = None) -> Opportunity:
        previous = item.state
        timestamp = datetime.now(timezone.utc).isoformat()
        details = _snapshot(item)
        details.update({
            "from_state": previous.value, "to_state": target.value,
            "reason": reason, "timestamp": timestamp,
            "gate_evidence": evidence.__dict__ if evidence else {},
            "execution": "NOT_PERFORMED", "human_authorization": "REQUIRED_FOR_EXTERNAL_ACTIONS",
        })
        _append(self.ledger_path, "GITHUB_OPPORTUNITY_TRANSITION", details)
        item.state = target
        item.updated_at = timestamp
        item.history.append({"from_state": previous.value, "to_state": target.value,
                             "reason": reason, "timestamp": timestamp})
        if evidence:
            for ref in (evidence.source_url, evidence.test_evidence_url, evidence.submission_url):
                if _https_url(ref) and ref not in item.evidence_refs:
                    item.evidence_refs.append(ref)
        return item

    def advance(self, item: Opportunity, evidence: GateEvidence) -> Opportunity:
        if item.state in (SignalState.RETIRED, SignalState.LIVE):
            raise TransitionError(f"{item.state.value} is terminal; use reenter_candidate for RETIRED")
        evidence.validate_shape()
        next_state = FORWARD_ORDER[FORWARD_ORDER.index(item.state) + 1]
        if item.state is SignalState.CANDIDATE:
            passed = (
                _https_url(evidence.source_url or item.source_url)
                and _nonempty(evidence.repository or item.repository)
                and evidence.requirements_verified is True
                and evidence.eligibility_verified is True
                and _nonempty(evidence.acceptance_criteria)
            )
            reason = "requirements, eligibility, repository, and acceptance criteria verified"
        elif item.state is SignalState.VALIDATED:
            passed = _nonempty(evidence.scope) and _nonempty(evidence.implementation_plan)
            reason = "scope and implementation plan reviewed"
        else:  # PAPER -> PILOT
            passed = (
                _nonempty(evidence.branch) and bool(SHA_RE.fullmatch(evidence.commit_sha or ""))
                and evidence.tests_passed is True and _https_url(evidence.test_evidence_url)
            )
            reason = "implementation evidence and passing tests recorded"
        if not passed:
            return self._commit(item, SignalState.RETIRED,
                                f"gate_rejected({next_state.value}): required evidence missing or invalid",
                                evidence)
        return self._commit(item, next_state, reason, evidence)

    def record_submission(self, item: Opportunity, submission_url: str,
                          status: str = "SUBMITTED") -> Opportunity:
        if item.state is not SignalState.PILOT:
            raise TransitionError("submission requires PILOT state")
        if not _https_url(submission_url):
            raise ValueError("submission_url must be HTTPS")
        if status not in {"SUBMITTED", "ACCEPTED", "WITHDRAWN", "REJECTED"}:
            raise ValueError("invalid submission status")
        details = {"opportunity_id": item.opportunity_id, "field": "submission_status",
                   "value": status, "submission_url": submission_url,
                   "execution": "NOT_PERFORMED"}
        _append(self.ledger_path, "GITHUB_OPPORTUNITY_OUTCOME", details)
        item.submission_status = status
        item.evidence_refs.append(submission_url) if submission_url not in item.evidence_refs else None
        item.updated_at = datetime.now(timezone.utc).isoformat()
        if status == "SUBMITTED":
            self._commit(item, SignalState.LIVE, "submission delivered", GateEvidence(submission_url=submission_url))
        return item

    def record_outcome(self, item: Opportunity, *, pr_status: str | None = None,
                       merge_status: str | None = None, payment_status: str | None = None,
                       evidence_url: str | None = None) -> Opportunity:
        allowed = {
            "pr_status": {"UNKNOWN", "OPEN", "CLOSED"},
            "merge_status": {"UNKNOWN", "UNMERGED", "MERGED"},
            "payment_status": {"UNVERIFIED", "PENDING", "PAID", "NOT_PAID"},
        }
        updates = {}
        for field_name, value in (("pr_status", pr_status), ("merge_status", merge_status),
                                  ("payment_status", payment_status)):
            if value is not None:
                if value not in allowed[field_name]:
                    raise ValueError(f"invalid {field_name}")
                updates[field_name] = value
        if not updates:
            raise ValueError("at least one outcome field is required")
        if payment_status == "PAID" and not _https_url(evidence_url):
            raise ValueError("PAID requires an HTTPS payment evidence reference")
        details = {"opportunity_id": item.opportunity_id, "updates": updates,
                   "evidence_url": evidence_url, "execution": "NOT_PERFORMED"}
        _append(self.ledger_path, "GITHUB_OPPORTUNITY_OUTCOME", details)
        for key, value in updates.items():
            setattr(item, key, value)
        if _https_url(evidence_url) and evidence_url not in item.evidence_refs:
            item.evidence_refs.append(evidence_url)
        item.updated_at = datetime.now(timezone.utc).isoformat()
        return item

    def retire(self, item: Opportunity, reason: str) -> Opportunity:
        if not _nonempty(reason):
            raise ValueError("retirement requires a reason")
        if item.state is SignalState.RETIRED:
            raise TransitionError("already RETIRED")
        return self._commit(item, SignalState.RETIRED, reason)

    def reenter_candidate(self, item: Opportunity, reason: str = "new_validation_cycle") -> Opportunity:
        if item.state is not SignalState.RETIRED:
            raise TransitionError("only RETIRED opportunities may re-enter")
        if not _nonempty(reason):
            raise ValueError("re-entry requires a reason")
        old_cycle = item.validation_cycle
        item.validation_cycle += 1
        try:
            self._commit(item, SignalState.CANDIDATE, reason)
        except Exception:
            item.validation_cycle = old_cycle
            raise
        return item


@dataclass
class ResearchFunnelTracker:
    attempts: int = 0
    state_counts: dict[SignalState, int] = field(
        default_factory=lambda: {state: 0 for state in SignalState}
    )
    transitions: int = 0

    def record_attempt(self, item: Opportunity) -> None:
        self.attempts += 1
        self.state_counts[item.state] += 1

    def record_transition(self, previous: SignalState, current: SignalState) -> None:
        self.state_counts[previous] = max(0, self.state_counts[previous] - 1)
        self.state_counts[current] += 1
        self.transitions += 1

    def report(self) -> dict:
        rates = {state.value: round(self.state_counts[state] / self.attempts, 4)
                 if self.attempts else 0.0 for state in SignalState}
        return {"attempts": self.attempts, "transitions": self.transitions,
                "state_counts": {s.value: self.state_counts[s] for s in SignalState},
                "state_rates": rates}


def replay_signals(ledger_path: Path = DEFAULT_LEDGER) -> dict[str, Opportunity]:
    path = Path(ledger_path)
    chain = _load_ledger()
    verified = chain.verify_chain(path)
    if not verified.get("ok"):
        raise RuntimeError(f"evidence ledger verification failed: {verified}")
    result: dict[str, Opportunity] = {}
    if not path.exists():
        return result
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        record = json.loads(line)
        details = record.get("details", {})
        event = record.get("event")
        if event == "GITHUB_OPPORTUNITY_TRANSITION":
            oid = details["opportunity_id"]
            if oid not in result:
                result[oid] = Opportunity(oid, details["title"], details["source_url"], details["repository"])
            item = result[oid]
            if item.state.value != details["from_state"]:
                raise RuntimeError(f"opportunity replay discontinuity for {oid}")
            item.state = SignalState(details["to_state"])
            item.validation_cycle = int(details["validation_cycle"])
            item.submission_status = details.get("submission_status", item.submission_status)
            item.pr_status = details.get("pr_status", item.pr_status)
            item.merge_status = details.get("merge_status", item.merge_status)
            item.payment_status = details.get("payment_status", item.payment_status)
            item.updated_at = details["timestamp"]
            item.history.append({"from_state": details["from_state"], "to_state": details["to_state"],
                                 "reason": details["reason"], "timestamp": details["timestamp"]})
            for ref in details.get("evidence_refs", []):
                if ref not in item.evidence_refs:
                    item.evidence_refs.append(ref)
        elif event == "GITHUB_OPPORTUNITY_OUTCOME":
            oid = details["opportunity_id"]
            if oid in result:
                item = result[oid]
                if details.get("field") == "submission_status":
                    item.submission_status = details["value"]
                for key, value in details.get("updates", {}).items():
                    setattr(item, key, value)
                ref = details.get("submission_url") or details.get("evidence_url")
                if _https_url(ref) and ref not in item.evidence_refs:
                    item.evidence_refs.append(ref)
    return result
