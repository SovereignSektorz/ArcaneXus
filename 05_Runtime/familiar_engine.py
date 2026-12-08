#!/usr/bin/env python3
"""Familiar capability boundary: deterministic proposal validation only.

This module does not execute handlers, invoke a shell, access the network,
write files, append ledger events, or grant authority.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
REGISTRY_DIR = str(ROOT / "05_Runtime")
if REGISTRY_DIR not in sys.path:
    sys.path.insert(0, REGISTRY_DIR)

from command_registry import get, validate  # noqa: E402

SCHEMA = "arcanexus.familiar.proposal.v1"
MAX_SCOPE = 160
MAX_REASON = 1000


def evaluate(proposal: dict[str, Any]) -> dict[str, Any]:
    """Validate a proposed registered capability without invoking it."""
    if type(proposal) is not dict:
        return _deny("proposal must be an object")
    allowed_keys = {"command_id", "args", "scope", "reason"}
    if set(proposal) != allowed_keys:
        return _deny("proposal keys must be exactly: " + ", ".join(sorted(allowed_keys)))

    command_id = proposal["command_id"]
    args = proposal["args"]
    scope = proposal["scope"]
    reason = proposal["reason"]

    if type(command_id) is not str or not command_id:
        return _deny("command_id must be a non-empty string")
    if type(scope) is not str or not scope.strip() or len(scope) > MAX_SCOPE:
        return _deny("scope must be a non-empty string of at most 160 characters")
    if type(reason) is not str or len(reason) > MAX_REASON:
        return _deny("reason must be a string of at most 1000 characters")

    command = get(command_id)
    if command is None or not command.enabled:
        return _deny("capability is not registered and enabled")
    if command.classification != "READ_ONLY":
        return _deny("only explicitly registered READ_ONLY capabilities are eligible")

    valid, message = validate(command_id, args)
    if not valid:
        return _deny(message)

    return {
        "schema": SCHEMA,
        "decision": "REVIEW_REQUIRED",
        "reason": "proposal is structurally valid; no authority or execution lease exists",
        "command_id": command_id,
        "scope": scope.strip(),
        "proposal_reason": reason,
        "classification": command.classification,
        "implementation": command.implementation,
        "pipeline": [
            {"stage": "T0_INTENT", "status": "PASS"},
            {"stage": "T1_NORMALIZE_POLICY", "status": "PASS"},
            {"stage": "T2_INVARIANTS", "status": "PASS"},
            {"stage": "T3_STABILITY_GATE", "status": "NOT_CONFIGURED"},
            {"stage": "T4_SCRATCHPAD", "status": "NOT_STARTED"},
            {"stage": "T5_VALIDATE", "status": "PASS"},
            {"stage": "T6_PERSIST_EVIDENCE", "status": "BLOCKED_NO_AUTHORIZED_COMMIT"},
            {"stage": "T7_SHARED_STATE_COMMIT", "status": "BLOCKED"},
        ],
        "authority": "UNVERIFIED",
        "write_gate": "LOCKED_REVIEW_REQUIRED",
        "execution": "DISABLED",
        "handler_invoked": False,
        "ledger_modified": False,
    }


def _deny(message: str) -> dict[str, Any]:
    return {
        "schema": SCHEMA,
        "decision": "DENY",
        "reason": message,
        "authority": "UNVERIFIED",
        "write_gate": "LOCKED_REVIEW_REQUIRED",
        "execution": "DISABLED",
        "handler_invoked": False,
        "ledger_modified": False,
    }


def main() -> int:
    import argparse
    parser = argparse.ArgumentParser(description="Evaluate a Familiar proposal without executing it")
    parser.add_argument("proposal_json", help="JSON object containing command_id, args, scope and reason")
    args = parser.parse_args()
    try:
        proposal = json.loads(args.proposal_json)
    except json.JSONDecodeError as exc:
        print(json.dumps(_deny("invalid JSON: " + str(exc)), indent=2))
        return 2
    result = evaluate(proposal)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["decision"] == "REVIEW_REQUIRED" else 2


if __name__ == "__main__":
    raise SystemExit(main())
