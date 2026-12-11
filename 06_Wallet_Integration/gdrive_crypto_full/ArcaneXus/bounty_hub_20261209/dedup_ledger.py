#!/usr/bin/env python3
import argparse
import csv
import hashlib
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_LEDGER = Path.home() / "bounty_hub" / "ledger.csv"


def make_backup(ledger_path: Path) -> Path:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    bak_path = ledger_path.with_name(f"{ledger_path.name}.bak.{stamp}")
    shutil.copy2(ledger_path, bak_path)
    return bak_path


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def row_sig(row: dict, mode: str) -> tuple:
    rid = (row.get("id") or "").strip()
    status = (row.get("status") or "").strip()
    wallet = (row.get("wallet_or_rail") or "").strip()
    amount = (row.get("amount") or "").strip()
    if mode == "status-amount":
        return (status, amount)
    return (rid, status, wallet, amount)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Back up and flag or remove exact duplicate rows in ledger.csv."
    )
    parser.add_argument("--ledger", type=Path, default=DEFAULT_LEDGER, help="Path to ledger.csv")
    parser.add_argument(
        "--mode",
        choices=["exact-fields", "status-amount"],
        default="exact-fields",
        help="Duplicate signature: exact-fields (id, status, wallet_or_rail, amount) or status-amount",
    )
    parser.add_argument(
        "--action",
        choices=["dry-run", "flag", "remove"],
        default="dry-run",
        help="dry-run (backup + report only), flag (write flagged CSV), or remove (rewrite deduplicated ledger.csv)",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Output path for --action flag (defaults to <ledger>.flagged.csv)",
    )
    args = parser.parse_args()

    if not args.ledger.exists():
        print(f"Error: ledger not found at {args.ledger}", file=sys.stderr)
        return 1

    bak_path = make_backup(args.ledger)
    bak_hash = sha256_file(bak_path)
    print(f"Backup created : {bak_path}")
    print(f"Backup SHA-256 : {bak_hash}")

    with args.ledger.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)

    if not fieldnames:
        print("Error: ledger CSV has no header row", file=sys.stderr)
        return 1

    seen = {}
    duplicates = []
    kept = []

    for csv_line, row in enumerate(rows, start=2):
        sig = row_sig(row, args.mode)
        if sig in seen:
            duplicates.append((csv_line, seen[sig], row))
        else:
            seen[sig] = csv_line
            kept.append(row)

    print(f"Total data rows: {len(rows)} | Unique kept: {len(kept)} | Duplicates found: {len(duplicates)}")
    for csv_line, first_line, dup_row in duplicates:
        print(
            f"  [DUP line={csv_line} == first={first_line}] "
            f"id={(dup_row.get('id') or '').strip()} | "
            f"status={(dup_row.get('status') or '').strip()} | "
            f"wallet={(dup_row.get('wallet_or_rail') or '').strip()} | "
            f"amount={(dup_row.get('amount') or '').strip()}"
        )

    if args.action == "dry-run":
        return 0

    if args.action == "flag":
        out_path = args.out or args.ledger.with_name(f"{args.ledger.stem}.flagged.csv")
        flag_fields = fieldnames + ["dup_flag"] if "dup_flag" not in fieldnames else fieldnames
        seen_flag = set()
        with out_path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=flag_fields)
            writer.writeheader()
            for idx, row in enumerate(rows, start=2):
                out_row = dict(row)
                sig = row_sig(row, args.mode)
                if sig in seen_flag:
                    out_row["dup_flag"] = f"DUP_OF_LINE_{seen_flag_line[sig]}" if False else "EXACT_DUPLICATE"
                else:
                    seen_flag.add(sig)
                    out_row["dup_flag"] = ""
                writer.writerow(out_row)
        print(f"Flagged CSV    : {out_path} (sha256={sha256_file(out_path)})")
        return 0

    if args.action == "remove":
        tmp_path = args.ledger.with_name(f"{args.ledger.name}.tmp")
        with tmp_path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(kept)
        tmp_path.replace(args.ledger)
        new_hash = sha256_file(args.ledger)
        print(f"Updated ledger : {args.ledger} (rows={len(kept)}, sha256={new_hash})")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
