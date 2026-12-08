#!/usr/bin/env python3
"""MorningStar MS-002 null adapter: records proposals, never executes them."""
import argparse, hashlib, json, os, secrets, sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED = HERE / "MORNINGSTAR_SEED.json"
PENDING = HERE / "PENDING.json"
RECEIPTS = HERE / "receipts.jsonl"
SEAL = "1121110710060318"
VALID_PROFILES = {"OFFLINE", "RECON"}

def utc():
    return datetime.now(timezone.utc).isoformat()

def read_json(path):
    return json.loads(path.read_text())

def append_receipt(event):
    RECEIPTS.parent.mkdir(parents=True, exist_ok=True)
    event["time"] = utc()
    canonical = json.dumps(event, sort_keys=True, separators=(",", ":"))
    event["sha256"] = hashlib.sha256(canonical.encode()).hexdigest()
    with RECEIPTS.open("a") as f:
        f.write(json.dumps(event, sort_keys=True) + "\n")

def verify(args):
    seed = read_json(SEED)
    ok = seed.get("schema") == "arcanexus.morningstar.seed.v1"
    ok = ok and seed.get("authority") == "none"
    ok = ok and seed.get("execution_capability") is False
    ok = ok and seed.get("default_profile") in VALID_PROFILES
    print("MS-002 VERIFY:", "PASS" if ok else "FAIL")
    print("Adapter: NULL (no model inference or execution)")
    print("Execution capability:", seed.get("execution_capability"))
    if PENDING.exists():
        try:
            p = read_json(PENDING)
            print("Pending:", p.get("state"), p.get("request_id"))
        except Exception:
            print("Pending: CORRUPT")
            return 2
    else:
        print("Pending: CLOSED")
    return 0 if ok else 2

def open_request(args):
    if PENDING.exists():
        print("DENY: a pending request already exists; verify or close it first.")
        return 3
    if args.seal != SEAL:
        print("DENY: seal mismatch.")
        return 4
    if args.profile not in VALID_PROFILES:
        print("DENY: unsupported profile.")
        return 4
    request = {
        "schema": "arcanexus.morningstar.pending.v1",
        "request_id": secrets.token_hex(8),
        "state": "OPEN_REVIEW",
        "profile": args.profile,
        "scope": args.scope,
        "proposal": args.proposal,
        "opened_at": utc(),
        "execution_authorized": False
    }
    tmp = PENDING.with_suffix(".tmp")
    tmp.write_text(json.dumps(request, indent=2) + "\n")
    os.replace(tmp, PENDING)
    append_receipt({"event":"PENDING_OPENED","request_id":request["request_id"],"scope":args.scope,"profile":args.profile})
    print("OPEN: REVIEW only")
    print("Request:", request["request_id"])
    print("Execution: DISABLED")
    return 0

def close_request(args):
    if not PENDING.exists():
        print("DENY: no pending request.")
        return 3
    if args.seal != SEAL:
        print("DENY: seal mismatch.")
        return 4
    request = read_json(PENDING)
    disposition = "ALLOW_PROPOSAL_ONLY" if args.disposition == "allow" else "DENY"
    append_receipt({"event":"PENDING_CLOSED","request_id":request["request_id"],"disposition":disposition,"execution_authorized":False})
    PENDING.unlink()
    print("CLOSE:", disposition)
    print("Execution: DISABLED")
    return 0

def main():
    p = argparse.ArgumentParser(description="MorningStar seed MS-002 null adapter")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("verify")
    o = sub.add_parser("open")
    o.add_argument("--seal", required=True)
    o.add_argument("--profile", choices=sorted(VALID_PROFILES), default="OFFLINE")
    o.add_argument("--scope", required=True)
    o.add_argument("--proposal", required=True)
    c = sub.add_parser("close")
    c.add_argument("--seal", required=True)
    c.add_argument("--disposition", choices=["allow","deny"], required=True)
    a = p.parse_args()
    if a.cmd == "verify": return verify(a)
    if a.cmd == "open": return open_request(a)
    return close_request(a)

if __name__ == "__main__":
    raise SystemExit(main())
