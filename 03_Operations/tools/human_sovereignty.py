#!/usr/bin/env python3
"""Fail-closed Human Sovereignty policy evaluator; never executes requests."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
from typing import Any

POLICY_PATH = Path(__file__).resolve().parents[1] / "policy" / "human_sovereignty.v1.json"
STAGES = (
    ("T0_INTENT", "PASS"),
    ("T1_NORMALIZE", "PASS"),
    ("T2_AUTHENTICATE", "PASS"),
    ("T3_SIMULATE", "NOT_RUN"),
    ("T4_VALIDATE", "NOT_RUN"),
    ("T5_AUTHORIZE", "BLOCKED_NO_VERIFIED_AUTHORITY"),
    ("T6_EXECUTE", "DISABLED"),
    ("T7_VERIFY_COMMIT", "BLOCKED_NO_EXECUTION"),
)

def load_policy() -> dict[str, Any]:
    return json.loads(POLICY_PATH.read_text(encoding="utf-8"))

def evaluate(request: Any) -> dict[str, Any]:
    """Classify a request. No result from this function grants execution."""
    denied = lambda reason: _result("DENY", reason)
    if type(request) is not dict:
        return denied("request must be an object")
    required = {"action", "scope", "human_consent", "rollback_plan", "evidence_ref"}
    if set(request) != required:
        return denied("request keys must be exactly: " + ", ".join(sorted(required)))
    if not all(type(request[k]) is str for k in ("action", "scope", "rollback_plan", "evidence_ref")):
        return denied("action, scope, rollback_plan and evidence_ref must be strings")
    if type(request["human_consent"]) is not bool:
        return denied("human_consent must be a boolean")
    if not request["scope"].strip():
        return denied("scope is required")
    policy = load_policy()
    action = request["action"]
    if action in policy["denied_actions"]:
        return denied("action violates a non-overridable sovereignty invariant")
    if action not in policy["review_actions"]:
        return denied("unknown action; default deny")
    if action in policy["consent_required"] and not request["human_consent"]:
        return denied("informed, specific human consent is required")
    if action == "REVERSIBLE_SYSTEM_CHANGE" and not request["rollback_plan"].strip():
        return denied("a tested rollback plan is required before review")
    return _result("REVIEW_REQUIRED", "request is eligible for human review only; no authority or execution exists")

def _result(decision: str, reason: str) -> dict[str, Any]:
    return {
        "schema": "arcanexus.human_sovereignty.decision.v1",
        "decision": decision, "reason": reason,
        "authority": "NONE", "execution": "DISABLED",
        "handler_invoked": False, "state_changed": False,
        "pipeline": [{"stage": s, "status": status} for s, status in STAGES],
    }

def seal_audit_event(payload: dict[str, Any], previous_hash: str = "0" * 64) -> dict[str, Any]:
    """Create an integrity-linked event; this is not a digital signature."""
    body = {"previous_hash": previous_hash, "payload": payload}
    digest = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return {**body, "event_hash": digest}

def verify_audit_chain(events: list[dict[str, Any]]) -> bool:
    previous = "0" * 64
    for event in events:
        if type(event) is not dict or set(event) != {"previous_hash", "payload", "event_hash"}:
            return False
        if event["previous_hash"] != previous or type(event["payload"]) is not dict:
            return False
        expected = seal_audit_event(event["payload"], previous)["event_hash"]
        if event["event_hash"] != expected:
            return False
        previous = event["event_hash"]
    return True
