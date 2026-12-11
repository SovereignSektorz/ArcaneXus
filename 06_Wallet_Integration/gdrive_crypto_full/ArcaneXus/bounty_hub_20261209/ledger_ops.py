#!/usr/bin/env python3
import argparse
import csv
import re
import shutil
import sys
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

DEFAULT_LEDGER = Path.home() / "bounty_hub" / "ledger.csv"
AMT_RE = re.compile(r"([0-9][0-9,]*(?:\.[0-9]+)?)\s*(RTC|USD|EUR|GBP|[$€£])\b", re.IGNORECASE)
KV_AMT_RE = re.compile(r"([a-z0-9_]+)=([0-9][0-9,]*(?:\.[0-9]+)?)\s*(RTC|USD|EUR|GBP|[$€£])\b", re.IGNORECASE)


def parse_amount_parts(raw: str):
    out = []
    if not raw:
        return out
    for num_s, unit in AMT_RE.findall(raw.strip()):
        try:
            val = Decimal(num_s.replace(",", ""))
        except InvalidOperation:
            continue
        asset = (unit or "UNSPECIFIED").strip()
        out.append((val, asset))
    return out


def cmd_balances(ledger_path: Path) -> int:
    if not ledger_path.exists():
        print(f"Error: ledger not found at {ledger_path}", file=sys.stderr)
        return 1

    by_status = defaultdict(lambda: defaultdict(Decimal))
    by_wallet = defaultdict(lambda: defaultdict(Decimal))
    by_status_key = defaultdict(lambda: defaultdict(Decimal))
    row_count = 0

    with ledger_path.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            row_count += 1
            status = (row.get("status") or "unknown").strip()
            wallet = (row.get("wallet_or_rail") or "unassigned").strip()
            raw_amt = row.get("amount") or ""
            for val, asset in parse_amount_parts(raw_amt):
                by_status[status][asset] += val
                by_wallet[wallet][asset] += val
            for key, num_s, unit in KV_AMT_RE.findall(raw_amt):
                try:
                    kv_val = Decimal(num_s.replace(",", ""))
                except InvalidOperation:
                    continue
                by_status_key[status][(key.lower(), (unit or "UNSPECIFIED").strip().upper())] += kv_val

    print(f"Ledger: {ledger_path} ({row_count} rows)")
    print("\n=== Balances by Status ===")
    for st, assets in sorted(by_status.items()):
        summary = ", ".join(f"{amt} {asset}" for asset, amt in sorted(assets.items()))
        print(f"  {st}: {summary}")

    print("\n=== Balances by Wallet / Rail ===")
    for w, assets in sorted(by_wallet.items()):
        summary = ", ".join(f"{amt} {asset}" for asset, amt in sorted(assets.items()))
        print(f"  {w}: {summary}")

    print("\n=== Breakdown by Status & Amount Key ===")
    for st, kmap in sorted(by_status_key.items()):
        print(f"  [{st}]")
        for (k, u), total in sorted(kmap.items()):
            print(f"    {k}: {total} {u}")

    return 0



SETTLED_KEYS = {
    "settled_paid_to_date_usd",
    "recent_verified_fiat_receipt_usd",
    "payout_usd",
}
PIPELINE_EST_KEYS = {
    "b2b_pending_proposals_usd",
    "near_mid_pending_pipeline_usd",
    "near_term_github_bounties_est_usd",
    "near_term_rustchain_est_rtc",
    "medium_term_paid_articles_est_usd",
    "total_verified_payout_pipeline_usd",
    "new_bounty_pipeline_completed_usd",
    "cumulative_dell_bounty_pipeline_completed_usd",
}


def cmd_breakdown(ledger_path: Path) -> int:
    if not ledger_path.exists():
        print(f"Error: ledger not found at {ledger_path}", file=sys.stderr)
        return 1
    buckets = {
        "settled_or_payout": defaultdict(Decimal),
        "pipeline_or_estimate": defaultdict(Decimal),
        "other_or_unkeyed": defaultdict(Decimal),
    }
    seen_rows = set()
    skipped_dups = 0
    with ledger_path.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            status = (row.get("status") or "unknown").strip()
            raw_amt = (row.get("amount") or "").strip()
            if not raw_amt:
                continue
            sig = (status, raw_amt)
            if sig in seen_rows:
                skipped_dups += 1
                continue
            seen_rows.add(sig)
            kv_matches = KV_AMT_RE.findall(raw_amt)
            if kv_matches:
                for k, num_s, unit in kv_matches:
                    key_l = k.lower()
                    u = (unit or "UNSPECIFIED").strip().upper()
                    val = Decimal(num_s.replace(",", ""))
                    if key_l in SETTLED_KEYS:
                        buckets["settled_or_payout"][(key_l, u)] += val
                    elif key_l in PIPELINE_EST_KEYS:
                        buckets["pipeline_or_estimate"][(key_l, u)] += val
                    else:
                        buckets["other_or_unkeyed"][(key_l, u)] += val
            else:
                sig = (status, raw_amt)
                if sig in seen_rows:
                    continue
                seen_rows.add(sig)
                for val, asset in parse_amount_parts(raw_amt):
                    buckets["other_or_unkeyed"][(f"status:{status}", asset.upper())] += val

    print(f"Skipped exact duplicate (status, amount) rows: {skipped_dups}")
    for bname, kmap in buckets.items():
        print(f"=== {bname} ===")
        for (k, u), tot in sorted(kmap.items()):
            print(f"  {k:44s}: {tot} {u}")
    return 0



NORM_KV_RE = re.compile(r"([a-z0-9_]+)=([0-9][0-9,]*(?:\.[0-9]+)?)")


def cmd_norm_balances(ledger_path: Path) -> int:
    if not ledger_path.exists():
        print(f"Error: ledger not found at {ledger_path}", file=sys.stderr)
        return 1
    by_status = defaultdict(lambda: defaultdict(Decimal))
    by_key = defaultdict(Decimal)
    with ledger_path.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            status = (row.get("status") or "unknown").strip()
            norm = (row.get("amount_norm") or "").strip()
            if not norm:
                continue
            for k, num_s in NORM_KV_RE.findall(norm):
                try:
                    val = Decimal(num_s.replace(",", ""))
                except InvalidOperation:
                    continue
                kl = k.lower()
                by_status[status][kl] += val
                by_key[kl] += val

    print("=== Normalized Totals (from amount_norm) ===")
    for k, tot in sorted(by_key.items()):
        print(f"  {k:18s}: {tot}")

    print("\n=== Normalized Totals by Status ===")
    for st, kmap in sorted(by_status.items()):
        summary = ", ".join(f"{k}={v}" for k, v in sorted(kmap.items()))
        print(f"  {st}: {summary}")
    return 0



DEFAULT_SIDECAR = Path.home() / "bounty_hub" / "ledger.norm_flagged.csv"


def _resolve_clean_csv(explicit: Path | None) -> Path:
    if explicit is not None:
        return explicit
    if DEFAULT_LEDGER.exists():
        with DEFAULT_LEDGER.open("r", encoding="utf-8", newline="") as f:
            hdr = csv.DictReader(f).fieldnames or []
        if "norm_dup_flag" in hdr:
            return DEFAULT_LEDGER
    if DEFAULT_SIDECAR.exists():
        return DEFAULT_SIDECAR
    return DEFAULT_LEDGER


def cmd_clean_balances(explicit_csv: Path | None) -> int:
    target = _resolve_clean_csv(explicit_csv)
    if not target.exists():
        print(f"Error: ledger not found at {target}", file=sys.stderr)
        return 1

    with target.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)

    if "amount_norm" not in fieldnames:
        print(f"Error: 'amount_norm' column missing in {target}", file=sys.stderr)
        return 1
    if "norm_dup_flag" not in fieldnames:
        print(f"Error: 'norm_dup_flag' column missing in {target}", file=sys.stderr)
        return 1

    by_key = defaultdict(Decimal)
    by_status = defaultdict(lambda: defaultdict(Decimal))
    by_wallet = defaultdict(lambda: defaultdict(Decimal))
    excluded = 0
    included_norm = 0

    for row in rows:
        flag = (row.get("norm_dup_flag") or "").strip()
        if flag:
            excluded += 1
            continue
        status = (row.get("status") or "unknown").strip() or "unknown"
        wallet = (row.get("wallet_or_rail") or "").strip() or "unassigned"
        norm_str = (row.get("amount_norm") or "").strip()
        if not norm_str:
            continue
        included_norm += 1
        for k, num_s in NORM_KV_RE.findall(norm_str):
            try:
                val = Decimal(num_s.replace(",", ""))
            except InvalidOperation:
                continue
            kl = k.lower()
            by_key[kl] += val
            by_status[status][kl] += val
            by_wallet[wallet][kl] += val

    print(f"Source CSV          : {target}")
    print(f"Total rows          : {len(rows)} | Excluded (norm_dup_flag): {excluded} | Included norm rows: {included_norm}")

    print("\n=== Clean Normalized Totals ===")
    for k, tot in sorted(by_key.items()):
        print(f"  {k:18s}: {tot}")

    print("\n=== Clean Normalized Totals by Status ===")
    for st, kmap in sorted(by_status.items()):
        summary = ", ".join(f"{k}={v}" for k, v in sorted(kmap.items()))
        print(f"  {st}: {summary}")

    print("\n=== Clean Normalized Totals by Wallet / Rail ===")
    for w, kmap in sorted(by_wallet.items()):
        summary = ", ".join(f"{k}={v}" for k, v in sorted(kmap.items()))
        print(f"  {w}: {summary}")

    return 0


def cmd_update(
    ledger_path: Path,
    row_id: str,
    status: str | None,
    amount: str | None,
    wallet: str | None,
    note: str | None,
) -> int:
    if not ledger_path.exists():
        print(f"Error: ledger not found at {ledger_path}", file=sys.stderr)
        return 1

    if all(v is None for v in (status, amount, wallet, note)):
        print("Error: pass at least one of --status, --amount, --wallet, or --note", file=sys.stderr)
        return 1

    with ledger_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames or []
        rows = list(reader)

    matched = 0
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    for row in rows:
        if (row.get("id") or "").strip() == row_id:
            if status is not None and "status" in row:
                row["status"] = status
            if amount is not None and "amount" in row:
                row["amount"] = amount
            if wallet is not None and "wallet_or_rail" in row:
                row["wallet_or_rail"] = wallet
            if note is not None and "notes" in row:
                prev = (row.get("notes") or "").strip()
                row["notes"] = f"{prev} | {note}" if prev else note
            if "updated_at" in row:
                row["updated_at"] = now_iso
            matched += 1

    if matched == 0:
        print(f"Error: no row found with id={row_id!r}", file=sys.stderr)
        return 1

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    bak_path = ledger_path.with_name(f"{ledger_path.name}.bak.{stamp}")
    shutil.copy2(ledger_path, bak_path)

    with ledger_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Backup created: {bak_path.name} | Updated rows for id={row_id}: {matched}")
    return cmd_balances(ledger_path)


def main() -> int:
    parser = argparse.ArgumentParser(description="Display and update bounty_hub ledger balances.")
    parser.add_argument("--ledger", type=Path, default=DEFAULT_LEDGER, help="Path to ledger.csv")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("balances", help="Display balances by status and wallet_or_rail")
    sub.add_parser("breakdown", help="Separate settled/payout keys from pipeline/estimate keys")
    sub.add_parser("norm-balances", help="Aggregate normalized amount_norm column")
    cb = sub.add_parser("clean-balances", help="Aggregate amount_norm excluding norm_dup_flag rows")
    cb.add_argument("--csv", type=Path, default=None, help="Optional CSV override with norm_dup_flag")

    upd = sub.add_parser("update", help="Update a row by exact id")
    upd.add_argument("id", help="Exact row id to match")
    upd.add_argument("--status", default=None, help="New status value")
    upd.add_argument("--amount", default=None, help="New amount string (e.g. '35 RTC' or '200.00 USD')")
    upd.add_argument("--wallet", default=None, help="New wallet_or_rail value")
    upd.add_argument("--note", default=None, help="Note to append with ' | '")

    args = parser.parse_args()
    if args.command == "balances":
        return cmd_balances(args.ledger)
    if args.command == "breakdown":
        return cmd_breakdown(args.ledger)
    if args.command == "norm-balances":
        return cmd_norm_balances(args.ledger)
    if args.command == "clean-balances":
        return cmd_clean_balances(args.csv)
    if args.command == "update":
        return cmd_update(args.ledger, args.id, args.status, args.amount, args.wallet, args.note)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
