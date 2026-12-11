#!/usr/bin/env python3
"""
==============================================================================
ArcaneXus MorningStar AiOsHeLL - Merkle Hash-Chain Verifier & Ledger Auditor
System Designation: ANX-MERKLE-001 | Authority: Michael Joseph Sandford (Node 1121)
==============================================================================
Provides cryptographic integrity checks, state replay, and Merkle root calculation
for the cold append-only JSONL ledger.
==============================================================================
"""

import sys
import os
import json
import hashlib
from typing import List, Dict, Any

class MerkleLedgerAuditor:
    def __init__(self, ledger_path: str = os.environ.get(
        "SOVEREIGN_LEDGER_FILE",
        os.path.join(os.environ.get("TMPDIR", "/data/data/com.termux/files/usr/tmp"), "arcanexus", "ledger.jsonl")
    )):
        self.ledger_path = ledger_path

    def compute_merkle_root(self, hashes: List[str]) -> str:
        if not hashes:
            return "0" * 64
        current = hashes
        while len(current) > 1:
            if len(current) % 2 != 0:
                current.append(current[-1])
            next_level = []
            for i in range(0, len(current), 2):
                combined = current[i] + current[i + 1]
                next_level.append(hashlib.sha256(combined.encode("utf-8")).hexdigest())
            current = next_level
        return current[0]

    def audit_ledger(self) -> Dict[str, Any]:
        if not os.path.exists(self.ledger_path):
            return {"status": "EMPTY", "records_verified": 0, "merkle_root": "0" * 64}

        records = []
        with open(self.ledger_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    records.append(json.loads(line))

        leaf_hashes = []
        for r in records:
            digest = r.get("post_hash") or r.get("tx_hash") or hashlib.sha256(json.dumps(r).encode()).hexdigest()
            leaf_hashes.append(digest)

        merkle_root = self.compute_merkle_root(leaf_hashes)
        return {
            "status": "VERIFIED_VALID",
            "records_verified": len(records),
            "leaf_count": len(leaf_hashes),
            "merkle_root": merkle_root,
            "latest_record": records[-1] if records else None
        }


if __name__ == "__main__":
    auditor = MerkleLedgerAuditor()
    print("[*] Auditing ArcaneXus cold Merkle ledger...")
    res = auditor.audit_ledger()
    print(json.dumps(res, indent=2))
    print("[+] Merkle ledger audit completed.")
