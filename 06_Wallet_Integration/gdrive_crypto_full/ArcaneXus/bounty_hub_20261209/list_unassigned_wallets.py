#!/usr/bin/env python3
import argparse
import csv
import sys
from pathlib import Path

DEFAULT_LEDGER = Path.home() / "bounty_hub" / "ledger.csv"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Read-only listing of rows in ledger.csv where wallet_or_rail is empty or unassigned."
    )
    parser.add_argument("--csv", type=Path, default=DEFAULT_LEDGER, help="Path to ledger.csv")
    parser.add_argument(
        "--only-with-amount",
        action="store_true",
        help="Only show rows that have a non-empty amount or amount_norm",
    )
    args = parser.parse_args()

    if not args.csv.exists():
        print(f"Error: file not found at {args.csv}", file=sys.stderr)
        return 1

    with args.csv.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    matched = []
    for csv_line, row in enumerate(rows, start=2):
        wallet = (row.get("wallet_or_rail") or "").strip()
        if wallet and wallet.lower() != "unassigned":
            continue

        amt = (row.get("amount") or "").strip()
        norm = (row.get("amount_norm") or "").strip()
        if args.only_with_amount and not (amt or norm):
            continue

        matched.append((
            csv_line,
            (row.get("id") or "").strip(),
            (row.get("platform") or "").strip(),
            (row.get("status") or "").strip(),
            wallet or "<EMPTY>",
            amt,
            norm,
            (row.get("norm_dup_flag") or "").strip(),
        ))

    print(f"Source CSV     : {args.csv}")
    print(f"Total rows     : {len(rows)}")
    print(f"Matched rows   : {len(matched)}\n")

    for line_no, rid, plat, status, w_disp, amt, norm, flag in matched:
        flag_part = f" | flag={flag}" if flag else ""
        norm_part = f" | norm={norm}" if norm else ""
        amt_part = f" | amount={amt}" if amt else " | amount=<EMPTY>"
        print(
            f"line={line_no:2d} | wallet={w_disp:10s} | status={status:18s} | "
            f"platform={plat:14s} | id={rid}{amt_part}{norm_part}{flag_part}"
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
