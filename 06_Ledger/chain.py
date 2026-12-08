#!/usr/bin/env python3
"""Append-only SHA-256 chain-v2 ledger with conditional, idempotent append."""
from __future__ import annotations
import argparse
import fcntl
import hashlib
import hmac
import json
import os
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_LEDGER = Path(__file__).resolve().parent / "events.jsonl"


def canonical(record: dict) -> bytes:
    body = {k: v for k, v in record.items() if k != "sha256"}
    return json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")


def digest(record: dict) -> str:
    return hashlib.sha256(canonical(record)).hexdigest()


def verify_records(lines: list[str]) -> dict:
    previous = None
    count = 0
    chain_started = False
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except Exception as exc:
            return {"ok": False, "count": count, "line": number, "error": f"invalid JSON: {exc}"}
        if not isinstance(record, dict) or not isinstance(record.get("sha256"), str):
            return {"ok": False, "count": count, "line": number, "error": "missing record digest"}
        expected = digest(record)
        if not hmac.compare_digest(expected, record["sha256"]):
            return {"ok": False, "count": count, "line": number, "error": "record digest mismatch"}
        version = record.get("chain_version")
        if version is None:
            if chain_started:
                return {"ok": False, "count": count, "line": number, "error": "legacy record after chained record"}
        elif version == 2:
            chain_started = True
            if record.get("prev") != previous:
                return {"ok": False, "count": count, "line": number, "error": "previous-hash mismatch"}
        else:
            return {"ok": False, "count": count, "line": number, "error": "unsupported chain version"}
        previous = record["sha256"]
        count += 1
    return {"ok": True, "count": count, "head": previous, "mode": "sha256-chain-v2" if chain_started else ("legacy-sha256" if count else "empty")}


def verify_chain(path: Path = DEFAULT_LEDGER) -> dict:
    path = Path(path)
    if not path.exists():
        return {"ok": True, "count": 0, "head": None, "mode": "empty"}
    try:
        return verify_records(path.read_text(encoding="utf-8").splitlines())
    except OSError as exc:
        return {"ok": False, "count": 0, "error": str(exc)}


def _append_locked(kind: str, details: dict, path: Path, check: dict) -> dict:
    record = {
        "time": datetime.now(timezone.utc).isoformat(),
        "event": str(kind),
        "details": details,
        "chain_version": 2,
        "prev": check["head"],
    }
    record["sha256"] = digest(record)
    encoded = json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n"
    flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND
    existed = path.exists()
    fd = os.open(path, flags, 0o600)
    try:
        payload = encoded.encode("utf-8")
        offset = 0
        while offset < len(payload):
            written = os.write(fd, payload[offset:])
            if written <= 0:
                raise OSError("ledger append made no forward progress")
            offset += written
        os.fsync(fd)
    finally:
        os.close(fd)
    if not existed:
        dir_fd = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)
    return {"ok": True, "sha256": record["sha256"], "prev": record["prev"], "count_before": check["count"]}


def append_event(kind: str, details: dict, path: Path = DEFAULT_LEDGER) -> dict:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = path.with_suffix(path.suffix + ".lock")
    with lock_path.open("a+") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        try:
            check = verify_chain(path)
            if not check["ok"]:
                raise RuntimeError(f"ledger verification failed: {check}")
            return _append_locked(kind, details, path, check)
        finally:
            fcntl.flock(lock.fileno(), fcntl.LOCK_UN)


def append_event_if_head(kind: str, details: dict, expected_head: str | None,
                         path: Path = DEFAULT_LEDGER, idempotency_key: str | None = None) -> dict:
    """Append only if the verified head still matches; optional key prevents duplicate commits."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = path.with_suffix(path.suffix + ".lock")
    with lock_path.open("a+") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        try:
            check = verify_chain(path)
            if not check["ok"]:
                raise RuntimeError(f"ledger verification failed: {check}")
            if check["mode"] != "sha256-chain-v2" and check["count"] != 0:
                raise RuntimeError("conditional commit requires a chain-v2 ledger")
            if check["head"] != expected_head:
                raise RuntimeError("ledger head changed before conditional append")
            if idempotency_key:
                for line in path.read_text(encoding="utf-8").splitlines() if path.exists() else []:
                    if not line.strip():
                        continue
                    prior = json.loads(line)
                    prior_details = prior.get("details", {})
                    if isinstance(prior_details, dict) and prior_details.get("idempotency_key") == idempotency_key:
                        raise RuntimeError("duplicate idempotency key")
            payload_details = dict(details)
            if idempotency_key:
                payload_details["idempotency_key"] = idempotency_key
            return _append_locked(kind, payload_details, path, check)
        finally:
            fcntl.flock(lock.fileno(), fcntl.LOCK_UN)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("verify",))
    parser.add_argument("--file", type=Path, default=DEFAULT_LEDGER)
    args = parser.parse_args()
    result = verify_chain(args.file)
    print(json.dumps(result, sort_keys=True))
    return 0 if result["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
