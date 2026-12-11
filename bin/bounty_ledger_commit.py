#!/usr/bin/env python3

import fcntl
import hashlib
import json
import os
import re
import sys
import time
from decimal import Decimal, InvalidOperation
from pathlib import Path

ROOT = Path.home() / "ArcaneXus"
RUNTIME = ROOT / "runtime"
ACCEPTED = RUNTIME / "accepted"
LEDGER_DIR = RUNTIME / "ledgers"

BOUNTY_LEDGER = LEDGER_DIR / "bounties.jsonl"
SIM_LEDGER = LEDGER_DIR / "bounties_simulation.jsonl"
AUDIT_LEDGER = LEDGER_DIR / "bounty_audit.jsonl"
LOCK_FILE = LEDGER_DIR / "bounty_ledger.lock"

MAX_RECORDS_PER_ENVELOPE = 1000
MAX_ID_LENGTH = 160
MAX_TITLE_LENGTH = 500
MAX_AMOUNT = Decimal("1000000000")
VALID_STATUSES = {
    "discovered",
    "submitted",
    "triaged",
    "accepted",
    "rejected",
    "paid",
    "closed",
    "unknown",
}
VALID_CURRENCIES = {
    "USD",
    "EUR",
    "GBP",
    "CAD",
    "AUD",
    "BTC",
    "ETH",
    "USDC",
    "OTHER",
}

ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/@+-]{0,159}$")

LEDGER_DIR.mkdir(parents=True, exist_ok=True)
os.chmod(LEDGER_DIR, 0o700)


class LedgerReject(Exception):
    pass


def canonical_json(value):
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )


def append_fsync(path, value):
    fd = os.open(
        path,
        os.O_WRONLY | os.O_CREAT | os.O_APPEND,
        0o600,
    )

    try:
        os.write(fd, (canonical_json(value) + "\n").encode("utf-8"))
        os.fsync(fd)
    finally:
        os.close(fd)


def sha256_text(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def read_last_hash(path):
    if not path.exists() or path.stat().st_size == 0:
        return "0" * 64

    last = None

    with path.open("r", encoding="utf-8") as stream:
        for line in stream:
            if line.strip():
                last = line

    if last is None:
        return "0" * 64

    try:
        record = json.loads(last)
        digest = str(record["entry_hash"])
    except (json.JSONDecodeError, KeyError, TypeError):
        raise LedgerReject("existing-ledger-tail-invalid")

    if not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise LedgerReject("existing-ledger-hash-invalid")

    return digest


def load_existing_ids():
    ids = set()

    for path in (BOUNTY_LEDGER, SIM_LEDGER):
        if not path.exists():
            continue

        with path.open("r", encoding="utf-8") as stream:
            for line_number, line in enumerate(stream, 1):
                if not line.strip():
                    continue

                try:
                    record = json.loads(line)
                    bounty_id = str(record["record"]["id"])
                except (json.JSONDecodeError, KeyError, TypeError):
                    raise LedgerReject(
                        f"existing-ledger-record-invalid:"
                        f"{path.name}:{line_number}"
                    )

                ids.add(bounty_id)

    return ids


def decimal_string(value):
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise LedgerReject("invalid-amount")

    if not amount.is_finite():
        raise LedgerReject("non-finite-amount")

    if amount < 0:
        raise LedgerReject("negative-amount")

    if amount > MAX_AMOUNT:
        raise LedgerReject("amount-limit")

    return format(amount.normalize(), "f")


def is_simulation_id(bounty_id):
    lowered = bounty_id.lower()
    head = lowered.split(":", 1)[0]

    return (
        lowered.startswith("sim-")
        or head.startswith("sim-")
        or "smoke" in lowered
        or lowered.startswith("test-")
    )


def validate_record(raw):
    if not isinstance(raw, dict):
        raise LedgerReject("record-not-object")

    bounty_id = str(raw.get("id") or "").strip()

    if not bounty_id:
        raise LedgerReject("missing-id")

    if len(bounty_id) > MAX_ID_LENGTH:
        raise LedgerReject("id-too-long")

    if not ID_PATTERN.fullmatch(bounty_id):
        raise LedgerReject(f"invalid-id:{bounty_id}")

    title = str(raw.get("title") or "").strip()

    if len(title) > MAX_TITLE_LENGTH:
        raise LedgerReject(f"title-too-long:{bounty_id}")

    status = str(raw.get("status") or "unknown").strip().lower()

    if status not in VALID_STATUSES:
        raise LedgerReject(f"invalid-status:{bounty_id}:{status}")

    currency = str(raw.get("currency") or "USD").strip().upper()

    if currency not in VALID_CURRENCIES:
        raise LedgerReject(f"invalid-currency:{bounty_id}:{currency}")

    amount = decimal_string(raw.get("amount", "0"))

    source = str(raw.get("source") or "unspecified").strip()

    if len(source) > 500:
        raise LedgerReject(f"source-too-long:{bounty_id}")

    payment_reference = raw.get("payment_reference")

    if status == "paid":
        if not isinstance(payment_reference, str):
            raise LedgerReject(
                f"paid-status-requires-payment-reference:{bounty_id}"
            )

        payment_reference = payment_reference.strip()

        if not payment_reference:
            raise LedgerReject(
                f"paid-status-requires-payment-reference:{bounty_id}"
            )

        if len(payment_reference) > 500:
            raise LedgerReject(
                f"payment-reference-too-long:{bounty_id}"
            )
    else:
        payment_reference = (
            str(payment_reference).strip()
            if payment_reference is not None
            else None
        )

    return {
        "id": bounty_id,
        "title": title,
        "status": status,
        "amount": amount,
        "currency": currency,
        "source": source,
        "payment_reference": payment_reference,
        "simulation": is_simulation_id(bounty_id),
    }


def audit(result, source_path, reason=None, **extra):
    event = {
        "timestamp_ns": time.time_ns(),
        "identity": "SOV-MS-001",
        "coordinate": "1121 ROOT",
        "operation": "BOUNTY_LEDGER_COMMIT",
        "result": result,
        "source_path": str(source_path),
    }

    if reason is not None:
        event["reason"] = reason

    event.update(extra)
    append_fsync(AUDIT_LEDGER, event)


def main():
    if len(sys.argv) != 2:
        print(
            "usage: bounty_ledger_commit.py ACCEPTED_ENVELOPE.json",
            file=sys.stderr,
        )
        raise SystemExit(64)

    source = Path(sys.argv[1]).expanduser().resolve()

    try:
        source.relative_to(ACCEPTED.resolve())
    except ValueError:
        print("rejected: input is outside accepted directory", file=sys.stderr)
        raise SystemExit(77)

    if not source.is_file() or source.is_symlink():
        print("rejected: input is not a regular accepted file", file=sys.stderr)
        raise SystemExit(66)

    try:
        envelope = json.loads(source.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        audit("REJECTED", source, f"invalid-json:{type(exc).__name__}")
        raise SystemExit(2)

    try:
        if not isinstance(envelope, dict):
            raise LedgerReject("envelope-not-object")

        if envelope.get("version") != 1:
            raise LedgerReject("unsupported-version")

        if envelope.get("type") != "BOUNTY_LEDGER":
            raise LedgerReject("wrong-envelope-type")

        payload = envelope.get("payload")

        if not isinstance(payload, dict):
            raise LedgerReject("payload-not-object")

        raw_records = payload.get("records")

        if not isinstance(raw_records, list):
            raise LedgerReject("records-not-list")

        if not raw_records:
            raise LedgerReject("records-empty")

        if len(raw_records) > MAX_RECORDS_PER_ENVELOPE:
            raise LedgerReject("record-count-limit")

        validated = [validate_record(record) for record in raw_records]

        incoming_ids = [record["id"] for record in validated]

        if len(incoming_ids) != len(set(incoming_ids)):
            raise LedgerReject("duplicate-id-inside-envelope")

        with LOCK_FILE.open("a+b") as lock:
            os.chmod(LOCK_FILE, 0o600)
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)

            existing_ids = load_existing_ids()
            duplicates = sorted(set(incoming_ids) & existing_ids)

            if duplicates:
                raise LedgerReject(
                    "duplicate-existing-id:" + ",".join(duplicates[:20])
                )

            real_previous = read_last_hash(BOUNTY_LEDGER)
            sim_previous = read_last_hash(SIM_LEDGER)

            committed_real = 0
            committed_sim = 0

            for record in validated:
                target = (
                    SIM_LEDGER
                    if record["simulation"]
                    else BOUNTY_LEDGER
                )

                previous_hash = (
                    sim_previous
                    if record["simulation"]
                    else real_previous
                )

                entry = {
                    "ledger_version": 1,
                    "identity": "SOV-MS-001",
                    "coordinate": "1121 ROOT",
                    "committed_at_ns": time.time_ns(),
                    "source_envelope": source.name,
                    "previous_hash": previous_hash,
                    "record": record,
                }

                entry["entry_hash"] = sha256_text(
                    canonical_json(entry)
                )

                append_fsync(target, entry)

                if record["simulation"]:
                    sim_previous = entry["entry_hash"]
                    committed_sim += 1
                else:
                    real_previous = entry["entry_hash"]
                    committed_real += 1

            audit(
                "COMMITTED",
                source,
                committed_real=committed_real,
                committed_simulation=committed_sim,
                total=committed_real + committed_sim,
                real_tail_hash=real_previous,
                simulation_tail_hash=sim_previous,
            )

    except LedgerReject as exc:
        audit("REJECTED", source, str(exc))
        print(f"BOUNTY LEDGER REJECTED: {exc}", file=sys.stderr)
        raise SystemExit(2)

    print(
        json.dumps(
            {
                "result": "COMMITTED",
                "real_records": committed_real,
                "simulation_records": committed_sim,
                "real_ledger": str(BOUNTY_LEDGER),
                "simulation_ledger": str(SIM_LEDGER),
                "audit_ledger": str(AUDIT_LEDGER),
                "warning": (
                    "Ledger amounts are claims. A paid status requires "
                    "a reference but does not independently prove payment."
                ),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
