#!/usr/bin/env python3
import argparse
import csv
import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_LEDGER = Path.home() / "bounty_hub" / "ledger.csv"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def make_backup(ledger_path: Path) -> Path:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    bak_path = ledger_path.with_name(f"{ledger_path.name}.bak.{stamp}")
    shutil.copy2(ledger_path, bak_path)
    return bak_path


def load_ledger_wallets(ledger_path: Path) -> dict[str, str]:
    wallets: dict[str, str] = {}
    with ledger_path.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            rid = (row.get("id") or "").strip()
            if rid:
                wallets[rid] = (row.get("wallet_or_rail") or "").strip()
    return wallets


def parse_mapping(map_file: Path | None, pairs: list[str]) -> list[tuple[str, str]]:
    updates: list[tuple[str, str]] = []
    if map_file is not None:
        raw = json.loads(map_file.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            for k, v in raw.items():
                rid = str(k).strip()
                wal = str(v).strip()
                if rid and wal:
                    updates.append((rid, wal))
        elif isinstance(raw, list):
            for item in raw:
                if not isinstance(item, dict):
                    raise ValueError("JSON list entries must be objects with 'id' and 'wallet'")
                rid = str(item.get("id") or "").strip()
                wal = str(item.get("wallet") or item.get("wallet_or_rail") or "").strip()
                if rid and wal:
                    updates.append((rid, wal))
        else:
            raise ValueError("Map JSON must be an object {id: wallet} or list of {id, wallet}")

    for spec in pairs:
        if "=" not in spec:
            raise ValueError(f"Invalid ID=WALLET pair '{spec}'; expected ID=WALLET")
        rid, wal = spec.split("=", 1)
        rid = rid.strip()
        wal = wal.strip()
        if not rid or not wal:
            raise ValueError(f"Empty id or wallet in '{spec}'")
        updates.append((rid, wal))

    return updates


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Create a timestamped ledger backup and apply id->wallet updates via bh_ledger update."
    )
    parser.add_argument("--ledger", type=Path, default=DEFAULT_LEDGER, help="Path to ledger.csv")
    parser.add_argument("--map", type=Path, default=None, help="JSON file mapping {id: wallet} or [{id, wallet}]")
    parser.add_argument(
        "pairs",
        nargs="*",
        help="Optional inline ID=WALLET pairs (e.g. PR-8597=RTCd5efe35b2242b666c6bcbca175beb97e0301fe99)",
    )
    parser.add_argument("--note", default="", help="Optional --note passed to bh_ledger update")
    parser.add_argument("--dry-run", action="store_true", help="Print commands without executing bh_ledger")
    parser.add_argument("--no-backup", action="store_true", help="Skip timestamped backup (not recommended)")
    args = parser.parse_args()

    if not args.ledger.exists():
        print(f"Error: ledger not found at {args.ledger}", file=sys.stderr)
        return 1

    try:
        updates = parse_mapping(args.map, args.pairs)
    except Exception as exc:
        print(f"Error parsing mapping: {exc}", file=sys.stderr)
        return 1

    if not updates:
        print("Error: no valid ID=WALLET updates supplied via --map or positional pairs.", file=sys.stderr)
        return 1

    before_wallets = load_ledger_wallets(args.ledger)

    if not args.dry_run and not args.no_backup:
        bak_path = make_backup(args.ledger)
        print(f"Backup created : {bak_path} (sha256={sha256_file(bak_path)})")

    failures = 0
    for rid, wallet in updates:
        if rid not in before_wallets:
            print(f"[WARN id={rid}] not found in {args.ledger.name}")
        ops_script = args.ledger.parent / "ledger_ops.py"
        if ops_script.exists():
            cmd = [sys.executable, str(ops_script), "--ledger", str(args.ledger), "update", rid, "--wallet", wallet]
        else:
            exe = shutil.which("bh_ledger") or "bh_ledger"
            cmd = [exe, "--ledger", str(args.ledger), "update", rid, "--wallet", wallet]
        if args.note:
            cmd.extend(["--note", args.note])

        if args.dry_run:
            print("[DRY-RUN] " + " ".join(subprocess.list2cmdline([c]) if " " in c else c for c in cmd))
            continue

        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            failures += 1
            print(f"[FAIL rc={proc.returncode} id={rid}] stderr={proc.stderr.strip()}", file=sys.stderr)
        else:
            out_line = proc.stdout.strip().splitlines()[-1] if proc.stdout.strip() else "ok"
            print(f"[OK   id={rid}] wallet={wallet} | {out_line}")

    if not args.dry_run:
        after_wallets = load_ledger_wallets(args.ledger)
        print("\n=== Post-Update Wallet Check ===")
        for rid, expected in updates:
            actual = after_wallets.get(rid, "<MISSING>")
            match = "MATCH" if actual == expected else f"MISMATCH(actual={actual})"
            print(f"  id={rid} -> {match}")

    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
