#!/usr/bin/env python3
"""ArcaneXus fail-closed capability policy evaluator.

Policy evaluation is not execution authorization.
No shell, filesystem mutation, or process execution is provided here.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from typing import Any

from intent_envelope_v1 import validate_intent


POLICY_VERSION = "arcanexus.capability-policy.v1"

# Exact action, target, and capability combinations.
# Unknown actions and targets are denied.
POLICY = {
    "inventory.inspect": {
        "target": "repository",
        "capabilities": frozenset({"repository.read"}),
    },
    "repository.status": {
        "target": "repository",
        "capabilities": frozenset({"repository.read"}),
    },
    "ledger.verify": {
        "target": "local-ledger",
        "capabilities": frozenset({"ledger.read"}),
    },
    "runtime.status": {
        "target": "local-runtime",
        "capabilities": frozenset({"runtime.read"}),
    },
}


class PolicyEvaluationError(ValueError):
    """Raised when the supplied intent is structurally invalid."""


def policy_digest() -> str:
    """Hash the canonical policy definition."""
    normalized = {
        action: {
            "target": entry["target"],
            "capabilities": sorted(entry["capabilities"]),
        }
        for action, entry in sorted(POLICY.items())
    }
    encoded = json.dumps(
        normalized,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def evaluate_policy(
    envelope: dict[str, Any],
    *,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Validate an intent and evaluate its exact capability requirements.

    Returns POLICY_ALLOWED or DENIED.
    Never grants execution authority or performs an action.
    """

    try:
        validated = validate_intent(envelope, now=now)
    except (ValueError, TypeError, KeyError) as exc:
        raise PolicyEvaluationError(str(exc)) from exc

    action = validated["action"]
    entry = POLICY.get(action)

    result = {
        "schema": POLICY_VERSION,
        "policy_sha256": policy_digest(),
        "intent_id": validated["intent_id"],
        "action": action,
        "decision": "DENIED",
        "reason": "",
        "execution": "NOT_PERFORMED",
        "authorization": "NOT_GRANTED",
    }

    if entry is None:
        result["reason"] = "ACTION_NOT_IN_ALLOWLIST"
        return result

    if validated["target"] != entry["target"]:
        result["reason"] = "TARGET_MISMATCH"
        return result

    requested = set(validated["required_capabilities"])
    permitted = set(entry["capabilities"])

    if requested != permitted:
        result["reason"] = "CAPABILITY_SET_MISMATCH"
        return result

    result["decision"] = "POLICY_ALLOWED"
    result["reason"] = "EXACT_POLICY_MATCH"
    return result
