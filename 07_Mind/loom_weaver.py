#!/usr/bin/env python3
"""Loom Weaver: read-only, provenance-preserving ArcaneXus state snapshot."""
from __future__ import annotations
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def file_record(relative: str) -> dict:
    path = ROOT / relative
    if not path.is_file():
        return {"path": relative, "status": "MISSING"}
    raw = path.read_bytes()
    return {"path": relative, "status": "PRESENT", "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest()}

def read_json(relative: str) -> dict:
    path = ROOT / relative
    if not path.is_file():
        return {"status": "MISSING", "path": relative}
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        return {"status": "READ", "path": relative, "value": value}
    except Exception as exc:
        return {"status": "INVALID", "path": relative, "error": str(exc)}

def ledger_status() -> dict:
    ledger_dir = str(ROOT / '06_Ledger')
    if ledger_dir not in sys.path:
        sys.path.insert(0, ledger_dir)
    try:
        import chain
        return chain.verify_chain(ROOT / '06_Ledger' / 'events.jsonl')
    except Exception as exc:
        return {"ok": False, "error": str(exc)}

def build_snapshot() -> dict:
    sources = [
        '00_Void/UNIFIED_REALITY_SPEC.md',
        '05_Runtime/state.json',
        '05_Runtime/command_registry.py',
        '02_Development_Environments/MorningStar/MORNINGSTAR_SEED.json',
        '07_Mind/procedural.json',
        '07_Mind/self.json',
        '07_Mind/semantic.jsonl',
        '06_Ledger/events.jsonl',
    ]
    state = read_json('05_Runtime/state.json')
    morningstar = read_json('02_Development_Environments/MorningStar/MORNINGSTAR_SEED.json')
    return {
        "schema": "arcanexus.loom.snapshot.v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "identity": {"system": "ArcaneXus", "principle": "00777",
                     "semantic_root": "1121 ROOT", "canonical_id": "SOV-MS-001"},
        "runtime": state,
        "morningstar": morningstar,
        "ledger": ledger_status(),
        "sources": [file_record(item) for item in sources],
        "authority": "UNVERIFIED",
        "policy": "REVIEW",
        "write_gate": "LOCKED_REVIEW_REQUIRED",
        "execution": "DISABLED",
        "mode": "READ_ONLY_SNAPSHOT",
    }

def main() -> int:
    print(json.dumps(build_snapshot(), indent=2, sort_keys=True))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
