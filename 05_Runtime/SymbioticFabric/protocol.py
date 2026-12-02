"""Pure protocol primitives. This module opens no sockets and grants no authority."""
from __future__ import annotations
import hashlib, hmac, json, re, uuid
from datetime import datetime, timezone
from typing import Any, Callable

SCHEMA = "arcanexus.symbiotic.event.v1"
NODE_SCHEMA = "arcanexus.symbiotic.node.v1"

def canonical_bytes(value: dict[str, Any]) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")

def validate_node_manifest(manifest: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(manifest, dict) or manifest.get("schema") != NODE_SCHEMA:
        raise ValueError("unsupported node manifest schema")
    node_id = manifest.get("node_id")
    if not isinstance(node_id, str) or not re.fullmatch(r"[A-Z0-9][A-Z0-9_.-]{2,63}", node_id):
        raise ValueError("invalid node_id")
    for field in ("capabilities", "transports"):
        value = manifest.get(field, [])
        if not isinstance(value, list) or any(not isinstance(x, str) or not x for x in value):
            raise ValueError(f"{field} must be a list of non-empty strings")
    if manifest.get("identity_status", "UNVERIFIED") != "UNVERIFIED":
        raise ValueError("manifest cannot self-assert a verified identity")
    if manifest.get("authority", "NONE") != "NONE":
        raise ValueError("peer manifests cannot declare authority")
    return {"ok": True, "node_id": node_id, "identity_status": "UNVERIFIED", "authority": "NONE"}

def make_event(node_id: str, sequence: int, event_type: str, payload: dict[str, Any],
               previous_hash: str | None = None, vector_clock: dict[str, int] | None = None) -> dict[str, Any]:
    if not re.fullmatch(r"[A-Z0-9][A-Z0-9_.-]{2,63}", node_id):
        raise ValueError("invalid node_id")
    if not isinstance(sequence, int) or sequence < 1:
        raise ValueError("sequence must be a positive integer")
    if not isinstance(event_type, str) or not event_type or not isinstance(payload, dict):
        raise ValueError("event_type and object payload are required")
    body = {"schema": SCHEMA, "event_id": str(uuid.uuid4()), "origin_node": node_id,
            "sequence": sequence, "created_at": datetime.now(timezone.utc).isoformat(),
            "event_type": event_type, "payload": payload, "previous_hash": previous_hash,
            "vector_clock": dict(vector_clock or {node_id: sequence})}
    body["content_sha256"] = hashlib.sha256(canonical_bytes(body)).hexdigest()
    return body

def verify_event_integrity(event: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(event, dict) or event.get("schema") != SCHEMA:
        return {"ok": False, "reason": "unsupported event schema"}
    digest = event.get("content_sha256")
    body = {k: v for k, v in event.items() if k != "content_sha256"}
    expected = hashlib.sha256(canonical_bytes(body)).hexdigest()
    if not isinstance(digest, str) or not hmac.compare_digest(digest, expected):
        return {"ok": False, "reason": "content digest mismatch"}
    if not isinstance(event.get("sequence"), int) or event["sequence"] < 1:
        return {"ok": False, "reason": "invalid sequence"}
    if not isinstance(event.get("payload"), dict):
        return {"ok": False, "reason": "invalid payload"}
    return {"ok": True, "content_sha256": digest}

def verify_peer_event(event: dict[str, Any], verifier: Callable[[dict[str, Any]], bool] | None = None) -> dict[str, Any]:
    integrity = verify_event_integrity(event)
    if not integrity["ok"]:
        return {"accepted": False, "integrity": False, "authenticated": False, "reason": integrity["reason"]}
    authenticated = bool(verifier and verifier(event))
    return {"accepted": authenticated, "integrity": True, "authenticated": authenticated,
            "reason": "verified by configured trust adapter" if authenticated else "peer authentication unavailable; fail closed"}

def compare_vector_clocks(left: dict[str, int], right: dict[str, int]) -> str:
    if any(not isinstance(v, int) or v < 0 for v in (*left.values(), *right.values())):
        raise ValueError("vector clock counters must be non-negative integers")
    keys = set(left) | set(right)
    l_le = all(left.get(k, 0) <= right.get(k, 0) for k in keys)
    r_le = all(right.get(k, 0) <= left.get(k, 0) for k in keys)
    if l_le and r_le: return "EQUAL"
    if r_le: return "LEFT_DOMINATES"
    if l_le: return "RIGHT_DOMINATES"
    return "CONCURRENT"

def reconcile_snapshots(local: dict[str, Any], remote: dict[str, Any]) -> dict[str, Any]:
    if local.get("schema") != "arcanexus.symbiotic.snapshot.v1" or remote.get("schema") != "arcanexus.symbiotic.snapshot.v1":
        raise ValueError("unsupported snapshot schema")
    lv, rv = local.get("values", {}), remote.get("values", {})
    lc, rc = local.get("clocks", {}), remote.get("clocks", {})
    if not all(isinstance(x, dict) for x in (lv, rv, lc, rc)):
        raise ValueError("snapshot values and clocks must be objects")
    merged, conflicts = {}, []
    for key in sorted(set(lv) | set(rv)):
        if key not in lv: merged[key] = {"value": rv[key], "clock": rc.get(key, {})}; continue
        if key not in rv: merged[key] = {"value": lv[key], "clock": lc.get(key, {})}; continue
        relation = compare_vector_clocks(lc.get(key, {}), rc.get(key, {}))
        if relation == "LEFT_DOMINATES": merged[key] = {"value": lv[key], "clock": lc.get(key, {})}
        elif relation == "RIGHT_DOMINATES": merged[key] = {"value": rv[key], "clock": rc.get(key, {})}
        elif relation == "EQUAL" and lv[key] == rv[key]: merged[key] = {"value": lv[key], "clock": lc.get(key, {})}
        else: conflicts.append({"key": key, "local": lv[key], "remote": rv[key], "relation": relation})
    return {"status": "REVIEW_REQUIRED" if conflicts else "MERGED", "values": merged, "conflicts": conflicts}

def select_route(capability: str, manifests: list[dict[str, Any]], health: dict[str, str] | None = None) -> dict[str, Any]:
    """Select an advertised online capability; selection is not authorization or execution."""
    health = health or {}
    candidates = []
    for manifest in manifests:
        try: validate_node_manifest(manifest)
        except ValueError: continue
        node_id = manifest["node_id"]
        if capability in manifest.get("capabilities", []) and health.get(node_id) == "ONLINE":
            candidates.append(node_id)
    if not candidates: return {"status": "NO_ROUTE", "node_id": None, "authorized": False}
    return {"status": "ROUTE_CANDIDATE", "node_id": sorted(candidates)[0], "authorized": False}
