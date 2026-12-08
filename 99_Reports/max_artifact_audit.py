#!/usr/bin/env python3
"""Read-only ArcaneXus MAX artifact audit. Does not mutate runtime or ledger."""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "01_Systems_Architecture" / "ARCanEXUS_MAX_ARTIFACT_REGISTRY.json"

def main() -> int:
    data = json.loads(REGISTRY.read_text(encoding="utf-8"))
    print("ARCANEXUS MAX ARTIFACT AUDIT")
    print("Root:", ROOT)
    print("Registry:", REGISTRY.name)
    print()
    present = missing = 0
    for item in data["observed"]:
        exists = (ROOT / item["path"]).is_file()
        state = "PRESENT" if exists else "MISSING"
        present += int(exists)
        missing += int(not exists)
        print(f"{state:7} {item['status']:12} {item['path']}")
    print()
    print(f"Observed registry files: present={present} missing={missing}")
    print("Historical names are listed separately and are not treated as deployed.")
    print("Authority: UNVERIFIED | Policy: REVIEW | Write gate: LOCKED_REVIEW_REQUIRED")
    print("Execution: DISABLED | Ledger: existing SHA-256 chain-v2 only")
    return 0 if missing == 0 else 2

if __name__ == "__main__":
    raise SystemExit(main())
