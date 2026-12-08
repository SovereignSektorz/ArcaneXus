#!/usr/bin/env python3
"""ArcaneXus bounded memory, calibration, drive and identity primitives.

This module never executes tools and never writes to the canonical ledger.
The runtime remains the sole ledger writer.
"""
from __future__ import annotations
import hashlib
import json
import math
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

SCHEMA = 1
SEMANTIC_PROMOTE = 0.70
SEMANTIC_EXPIRE = 0.15
SEMANTIC_TTL_DAYS = 14
BRIER_LOCK = 0.25
BRIER_LOCK_TURNS = 20


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def parse_time(value: str | float | int) -> datetime:
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value, timezone.utc)
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


def clamp01(value: Any) -> float:
    try:
        return max(0.0, min(1.0, float(value)))
    except (TypeError, ValueError):
        return 0.0


def atomic_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False) + "\n"
    fd, tmp_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        Path(tmp_name).replace(path)
    except Exception:
        Path(tmp_name).unlink(missing_ok=True)
        raise


def salience(record: dict, now: datetime | None = None) -> float:
    """Score episodic records using recency, surprise, reuse and consequence."""
    now = now or utc_now()
    then = parse_time(record.get("t", now.isoformat()))
    age_days = max(0.0, (now - then).total_seconds() / 86400.0)
    recency = math.exp(-age_days / SEMANTIC_TTL_DAYS)
    payload = record.get("p") or {}
    surprise = clamp01(payload.get("err", 0.0))
    repetition = clamp01(payload.get("reuse", 0.0))
    raw = record.get("k", 0.0)
    if isinstance(raw, bool):
        consequence = 1.0 if raw else 0.0
    elif isinstance(raw, str):
        consequence = 1.0 if raw.lower() in {"critical", "high", "costly", "failure"} else 0.0
    else:
        consequence = clamp01(raw)
    return 0.30 * recency + 0.40 * surprise + 0.20 * repetition + 0.10 * consequence


def tokens(value: str) -> set[str]:
    return set(re.findall(r"[a-z0-9_]{3,}", value.lower()))


def dedupe(records: Iterable[dict], limit: int = 5, overlap: float = 0.80) -> list[dict]:
    kept, seen = [], []
    for rec in records:
        raw = rec.get("f", rec)
        words = tokens(raw if isinstance(raw, str) else json.dumps(raw, sort_keys=True, ensure_ascii=False))
        if not words:
            continue
        if any(len(words & prior) / max(1, len(words | prior)) >= overlap for prior in seen):
            continue
        kept.append(rec)
        seen.append(words)
        if len(kept) >= max(0, limit):
            break
    return kept


def semantic_candidates(episodes: Iterable[dict], now: datetime | None = None,
                        limit: int = 5) -> list[dict]:
    now = now or utc_now()
    ranked = []
    for rec in episodes:
        score = salience(rec, now)
        if score >= SEMANTIC_PROMOTE:
            ranked.append({**rec, "sal": round(score, 6)})
    ranked.sort(key=lambda x: x["sal"], reverse=True)
    return dedupe(ranked, limit=limit)


def prune_semantic(records: Iterable[dict], now: datetime | None = None) -> list[dict]:
    now = now or utc_now()
    return [
        rec for rec in records
        if not (
            max(0.0, (now - parse_time(rec.get("t", now.isoformat()))).total_seconds() / 86400.0)
            > SEMANTIC_TTL_DAYS and clamp01(rec.get("sal", 0)) < SEMANTIC_EXPIRE
        )
    ]


def calibration(outcomes: Iterable[dict]) -> dict:
    rows = list(outcomes)
    if not rows:
        return {"brier": 0.0, "bias": {}, "count": 0}
    squared, by_tool = [], {}
    for row in rows:
        confidence = clamp01(row.get("conf"))
        outcome = 1.0 if row.get("outcome") is True else 0.0
        squared.append((confidence - outcome) ** 2)
        by_tool.setdefault(str(row.get("tool", "unknown")), []).append(confidence - outcome)
    return {
        "brier": sum(squared) / len(squared),
        "bias": {tool: sum(vals) / len(vals) for tool, vals in by_tool.items()},
        "count": len(rows),
    }


def calibration_lock(brier: float) -> int:
    return BRIER_LOCK_TURNS if brier > BRIER_LOCK else 0


def drive_energy(err_norm: float, queue_age_norm: float,
                 fault_rate: float, drift: float) -> float:
    return (0.35 * clamp01(err_norm) + 0.25 * clamp01(queue_age_norm)
            + 0.25 * clamp01(fault_rate) + 0.15 * clamp01(drift))


def identity_digest(charter: bytes, seed: bytes, lineage_parent: str) -> str:
    h = hashlib.sha256()
    for part in (charter, seed, lineage_parent.encode("utf-8")):
        h.update(len(part).to_bytes(8, "big"))
        h.update(part)
    return h.hexdigest()


def check_identity(identity_file: Path, charter: bytes, seed: bytes,
                   lineage_parent: str) -> dict:
    expected = identity_digest(charter, seed, lineage_parent)
    if not identity_file.exists():
        return {"status": "UNINITIALIZED", "fork": False, "expected": expected}
    try:
        saved = json.loads(identity_file.read_text(encoding="utf-8"))
    except Exception as exc:
        return {"status": "CORRUPT", "fork": True, "error": str(exc)}
    if saved.get("identity") != expected:
        result = {**saved, "fork": True, "expected": expected,
                  "status": "FORK_DETECTED", "detected_at": utc_now().isoformat()}
        atomic_json(identity_file, result)
        return result
    return {**saved, "fork": bool(saved.get("fork", False)), "status": "MATCH"}


def initialize_identity(identity_file: Path, charter: bytes, seed: bytes,
                        lineage_parent: str = "GENESIS") -> dict:
    if identity_file.exists():
        raise FileExistsError("identity already exists; refusing to reset lineage")
    record = {
        "schema": SCHEMA, "lineage_parent": lineage_parent,
        "identity": identity_digest(charter, seed, lineage_parent),
        "fork": False, "created_at": utc_now().isoformat(), "status": "INITIALIZED",
    }
    atomic_json(identity_file, record)
    return record


def dream_gate(e_before: float, e_after: float) -> bool:
    return math.isfinite(e_before) and math.isfinite(e_after) and e_after < e_before
