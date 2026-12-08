#!/usr/bin/env python3
"""ArcaneXus anx.intent.v1 — typed, non-executing intent validation."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from typing import Any

SCHEMA = "anx.intent.v1"
ROOT_PRINCIPAL = "SOV-MS-001"
MAX_LEASE_SECONDS = 300

IDENTIFIER = re.compile(r"^[a-z][a-z0-9_.-]{1,95}$")
UUID_LIKE = re.compile(r"^[A-Za-z0-9_-]{8,96}$")
FORBIDDEN_KEYS = {
    "command", "shell", "script", "exec", "argv",
    "subprocess", "shell_command", "raw_command",
}


class IntentValidationError(ValueError):
    """Raised when an intent violates the ArcaneXus envelope contract."""


def _utc(value: Any, field: str) -> datetime:
    if not isinstance(value, str):
        raise IntentValidationError(f"{field} must be an ISO-8601 string")

    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise IntentValidationError(f"{field} is not valid ISO-8601") from exc

    if parsed.tzinfo is None:
        raise IntentValidationError(f"{field} must include a timezone")

    return parsed.astimezone(timezone.utc)


def _check_data(value: Any, path: str = "args", depth: int = 0) -> None:
    if depth > 12:
        raise IntentValidationError(f"{path} exceeds maximum nesting")

    if value is None or isinstance(value, (bool, int, float, str)):
        if isinstance(value, float):
            import math
            if not math.isfinite(value):
                raise IntentValidationError(f"{path} contains non-finite number")
        if isinstance(value, str) and len(value) > 4096:
            raise IntentValidationError(f"{path} contains oversized string")
        return

    if isinstance(value, list):
        if len(value) > 256:
            raise IntentValidationError(f"{path} contains too many items")
        for index, item in enumerate(value):
            _check_data(item, f"{path}[{index}]", depth + 1)
        return

    if isinstance(value, dict):
        if len(value) > 128:
            raise IntentValidationError(f"{path} contains too many fields")
        for key, item in value.items():
            if not isinstance(key, str):
                raise IntentValidationError(f"{path} keys must be strings")
            if key.lower() in FORBIDDEN_KEYS:
                raise IntentValidationError(
                    f"{path}.{key}: raw execution fields are prohibited"
                )
            _check_data(item, f"{path}.{key}", depth + 1)
        return

    raise IntentValidationError(f"{path} contains unsupported data type")


def validate_intent(
    envelope: dict[str, Any],
    *,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Validate a proposed intent. Never executes or authorizes an action."""

    if not isinstance(envelope, dict):
        raise IntentValidationError("Envelope must be a JSON object")

    required = {
        "schema", "intent_id", "issuer", "action", "target",
        "args", "capabilities", "requested_at", "expires_at",
        "human_approval",
    }
    missing = required - envelope.keys()
    extra = envelope.keys() - required

    if missing:
        raise IntentValidationError(f"Missing fields: {sorted(missing)}")
    if extra:
        raise IntentValidationError(f"Unexpected fields: {sorted(extra)}")

    if envelope["schema"] != SCHEMA:
        raise IntentValidationError("Unsupported schema")

    if not isinstance(envelope["intent_id"], str) or not UUID_LIKE.fullmatch(
        envelope["intent_id"]
    ):
        raise IntentValidationError("Invalid intent_id")

    if envelope["issuer"] != ROOT_PRINCIPAL:
        raise IntentValidationError("Issuer does not match configured root principal")

    action = envelope["action"]
    if not isinstance(action, str) or not IDENTIFIER.fullmatch(action):
        raise IntentValidationError("Invalid typed action identifier")

    target = envelope["target"]
    if not isinstance(target, str) or not target or len(target) > 512:
        raise IntentValidationError("Invalid target")

    args = envelope["args"]
    if not isinstance(args, dict):
        raise IntentValidationError("args must be an object")
    _check_data(args)

    capabilities = envelope["capabilities"]
    if (
        not isinstance(capabilities, list)
        or not capabilities
        or len(capabilities) > 32
        or any(
            not isinstance(item, str) or not IDENTIFIER.fullmatch(item)
            for item in capabilities
        )
        or len(set(capabilities)) != len(capabilities)
    ):
        raise IntentValidationError("Invalid capability list")

    requested = _utc(envelope["requested_at"], "requested_at")
    expires = _utc(envelope["expires_at"], "expires_at")
    current = now or datetime.now(timezone.utc)

    if current.tzinfo is None:
        raise IntentValidationError("Validation clock must be timezone-aware")
    current = current.astimezone(timezone.utc)

    if expires <= requested:
        raise IntentValidationError("Expiration must follow request time")
    if (expires - requested).total_seconds() > MAX_LEASE_SECONDS:
        raise IntentValidationError("Lease exceeds 300-second maximum")
    if requested > current:
        raise IntentValidationError("Request timestamp is in the future")
    if expires <= current:
        raise IntentValidationError("Intent has expired")

    approval = envelope["human_approval"]
    if not isinstance(approval, dict):
        raise IntentValidationError("human_approval must be an object")

    if set(approval) != {"principal", "confirmed", "confirmed_at"}:
        raise IntentValidationError("Invalid human approval fields")
    if approval["principal"] != ROOT_PRINCIPAL:
        raise IntentValidationError("Human approval principal mismatch")
    if approval["confirmed"] is not True:
        raise IntentValidationError("Explicit human confirmation is required")

    confirmed_at = _utc(approval["confirmed_at"], "confirmed_at")
    if confirmed_at < requested or confirmed_at > current:
        raise IntentValidationError("Invalid confirmation timestamp")
    if confirmed_at >= expires:
        raise IntentValidationError("Confirmation occurred after expiration")

    return {
        "valid": True,
        "schema": SCHEMA,
        "intent_id": envelope["intent_id"],
        "action": action,
        "target": target,
        "required_capabilities": sorted(capabilities),
        "expires_at": expires.isoformat(),
        "execution": "NOT_PERFORMED",
        "authorization": "NOT_GRANTED",
    }


def canonical_sha256(envelope: dict[str, Any]) -> str:
    """Return a deterministic digest of the supplied envelope."""
    encoded = json.dumps(
        envelope,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()
