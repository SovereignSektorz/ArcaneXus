#!/usr/bin/env python3

import fcntl
import hashlib
import json
import os
import shutil
import stat
import sys
import time
import uuid
from pathlib import Path

ROOT = Path.home() / "ArcaneXus"
RUNTIME = ROOT / "runtime"

SHADOW = RUNTIME / "shadow"
ACCEPTED = RUNTIME / "accepted"
REJECTED = RUNTIME / "rejected"

AUDIT_DIR = RUNTIME / "audit"
AUDIT = AUDIT_DIR / "shadow_ingest.jsonl"
RATE_STATE = AUDIT_DIR / "shadow_ingest_rate.json"
LOCK_FILE = AUDIT_DIR / "shadow_ingest.lock"

# ArcaneXus XCover quarantine policy.
MAX_FILE_BYTES = 8 * 1024 * 1024
MAX_QUARANTINE_BYTES = 64 * 1024 * 1024
MAX_QUARANTINE_FILES = 256

RATE_WINDOW_SECONDS = 60
MAX_INGESTS_PER_WINDOW = 30

for directory in (
    SHADOW,
    ACCEPTED,
    REJECTED,
    AUDIT_DIR,
):
    directory.mkdir(parents=True, exist_ok=True)

os.chmod(SHADOW, 0o700)
os.chmod(ACCEPTED, 0o700)
os.chmod(REJECTED, 0o700)
os.chmod(AUDIT_DIR, 0o700)


class IngestRejected(Exception):
    pass


def sha256(path):
    digest = hashlib.sha256()

    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)

    return digest.hexdigest()


def append_audit_unlocked(event):
    record = dict(event)
    record["timestamp_ns"] = time.time_ns()

    fd = os.open(
        AUDIT,
        os.O_WRONLY | os.O_CREAT | os.O_APPEND,
        0o600,
    )

    try:
        line = (
            json.dumps(record, sort_keys=True, separators=(",", ":"))
            + "\n"
        ).encode("utf-8")

        os.write(fd, line)
        os.fsync(fd)
    finally:
        os.close(fd)


def atomic_write_json(path, value):
    temporary = path.with_name(
        f".{path.name}.{os.getpid()}.{uuid.uuid4().hex}.tmp"
    )

    fd = os.open(
        temporary,
        os.O_WRONLY | os.O_CREAT | os.O_EXCL,
        0o600,
    )

    try:
        payload = (
            json.dumps(value, sort_keys=True, separators=(",", ":"))
            + "\n"
        ).encode("utf-8")

        os.write(fd, payload)
        os.fsync(fd)
    finally:
        os.close(fd)

    os.replace(temporary, path)


def load_rate_state():
    try:
        data = json.loads(RATE_STATE.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return []

    timestamps = data.get("accepted_attempts", [])

    if not isinstance(timestamps, list):
        return []

    clean = []

    for value in timestamps:
        if isinstance(value, (int, float)) and value >= 0:
            clean.append(float(value))

    return clean


def quarantine_usage():
    total_bytes = 0
    total_files = 0

    # Both pending shadow objects and rejected objects consume
    # quarantine capacity.
    for directory in (SHADOW, REJECTED):
        try:
            entries = list(directory.iterdir())
        except FileNotFoundError:
            continue

        for entry in entries:
            try:
                info = entry.stat(follow_symlinks=False)
            except FileNotFoundError:
                continue

            if stat.S_ISREG(info.st_mode):
                total_files += 1
                total_bytes += info.st_size

    return total_files, total_bytes


def move_to_rejected_unlocked(shadow, receipt, reason):
    target = REJECTED / shadow.name

    try:
        os.replace(shadow, target)
        final_path = str(target)
    except FileNotFoundError:
        final_path = None

    receipt.update({
        "result": "REJECTED",
        "reason": reason,
        "final_path": final_path,
    })

    append_audit_unlocked(receipt)


def print_and_exit(receipt, code):
    print(json.dumps(receipt, indent=2, sort_keys=True))
    raise SystemExit(code)


def main():
    if len(sys.argv) != 2:
        print(
            "usage: shadow_ingest.py ENVELOPE.json",
            file=sys.stderr,
        )
        raise SystemExit(64)

    source = Path(sys.argv[1]).expanduser().resolve()

    try:
        source_info = source.stat()
    except FileNotFoundError:
        print("input file does not exist", file=sys.stderr)
        raise SystemExit(66)

    if not stat.S_ISREG(source_info.st_mode):
        print("input is not a regular file", file=sys.stderr)
        raise SystemExit(66)

    size = source_info.st_size

    ingest_id = uuid.uuid4().hex
    shadow = SHADOW / f"{ingest_id}.json"

    receipt = {
        "ingest_id": ingest_id,
        "identity": "SOV-MS-001",
        "coordinate": "1121 ROOT",
        "source_name": source.name,
        "bytes": size,
        "stage": "SHADOW_INGEST",
        "policy": {
            "max_file_bytes": MAX_FILE_BYTES,
            "max_quarantine_bytes": MAX_QUARANTINE_BYTES,
            "max_quarantine_files": MAX_QUARANTINE_FILES,
            "rate_window_seconds": RATE_WINDOW_SECONDS,
            "max_ingests_per_window": MAX_INGESTS_PER_WINDOW,
        },
    }

    if size <= 0:
        receipt.update({
            "result": "REJECTED",
            "reason": "empty-input",
        })
        print_and_exit(receipt, 65)

    if size > MAX_FILE_BYTES:
        receipt.update({
            "result": "REJECTED",
            "reason": "per-file-size-limit",
        })
        print_and_exit(receipt, 75)

    with LOCK_FILE.open("a+b") as lock:
        os.chmod(LOCK_FILE, 0o600)
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)

        now = time.time()
        cutoff = now - RATE_WINDOW_SECONDS

        recent = [
            timestamp
            for timestamp in load_rate_state()
            if timestamp > cutoff and timestamp <= now + 1
        ]

        if len(recent) >= MAX_INGESTS_PER_WINDOW:
            retry_after = max(
                1,
                int(recent[0] + RATE_WINDOW_SECONDS - now) + 1,
            )

            receipt.update({
                "result": "REJECTED",
                "reason": "rate-limit",
                "retry_after_seconds": retry_after,
                "window_attempts": len(recent),
            })

            append_audit_unlocked(receipt)
            atomic_write_json(
                RATE_STATE,
                {"accepted_attempts": recent},
            )

            print_and_exit(receipt, 75)

        quarantine_files, quarantine_bytes = quarantine_usage()

        if quarantine_files + 1 > MAX_QUARANTINE_FILES:
            receipt.update({
                "result": "REJECTED",
                "reason": "quarantine-file-count-limit",
                "quarantine_files": quarantine_files,
                "quarantine_bytes": quarantine_bytes,
            })

            append_audit_unlocked(receipt)
            print_and_exit(receipt, 75)

        if quarantine_bytes + size > MAX_QUARANTINE_BYTES:
            receipt.update({
                "result": "REJECTED",
                "reason": "quarantine-size-limit",
                "quarantine_files": quarantine_files,
                "quarantine_bytes": quarantine_bytes,
                "available_bytes": max(
                    0,
                    MAX_QUARANTINE_BYTES - quarantine_bytes,
                ),
            })

            append_audit_unlocked(receipt)
            print_and_exit(receipt, 75)

        # Reserve the rate slot before copying. The lock prevents
        # concurrent workers from claiming the same capacity.
        recent.append(now)
        atomic_write_json(
            RATE_STATE,
            {"accepted_attempts": recent},
        )

        try:
            # Payload is copied into quarantine and is never executed.
            with source.open("rb") as source_stream:
                fd = os.open(
                    shadow,
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL,
                    0o600,
                )

                copied = 0

                try:
                    while True:
                        block = source_stream.read(1024 * 1024)

                        if not block:
                            break

                        copied += len(block)

                        # Detect a source that grew after the initial stat.
                        if copied > MAX_FILE_BYTES:
                            raise IngestRejected(
                                "source-grew-beyond-file-limit"
                            )

                        if quarantine_bytes + copied > MAX_QUARANTINE_BYTES:
                            raise IngestRejected(
                                "quarantine-size-limit-during-copy"
                            )

                        os.write(fd, block)

                    os.fsync(fd)
                finally:
                    os.close(fd)

            if copied <= 0:
                raise IngestRejected("empty-input-during-copy")

            receipt["bytes"] = copied
            receipt["sha256"] = sha256(shadow)

        except IngestRejected as exc:
            move_to_rejected_unlocked(
                shadow,
                receipt,
                str(exc),
            )
            print_and_exit(receipt, 75)

        except Exception as exc:
            try:
                shadow.unlink(missing_ok=True)
            except OSError:
                pass

            receipt.update({
                "result": "REJECTED",
                "reason": f"copy-failure:{type(exc).__name__}",
            })

            append_audit_unlocked(receipt)
            print_and_exit(receipt, 74)

        try:
            raw = shadow.read_text(encoding="utf-8")
            envelope = json.loads(raw)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            move_to_rejected_unlocked(
                shadow,
                receipt,
                f"invalid-json:{type(exc).__name__}",
            )
            print_and_exit(receipt, 2)

        if not isinstance(envelope, dict):
            move_to_rejected_unlocked(
                shadow,
                receipt,
                "envelope-not-object",
            )
            print_and_exit(receipt, 2)

        required = {"version", "type", "payload"}
        missing = sorted(required.difference(envelope))

        if missing:
            move_to_rejected_unlocked(
                shadow,
                receipt,
                "missing-fields:" + ",".join(missing),
            )
            print_and_exit(receipt, 2)

        if envelope["version"] != 1:
            move_to_rejected_unlocked(
                shadow,
                receipt,
                "unsupported-version",
            )
            print_and_exit(receipt, 2)

        if not isinstance(envelope["type"], str):
            move_to_rejected_unlocked(
                shadow,
                receipt,
                "invalid-type",
            )
            print_and_exit(receipt, 2)

        # The payload remains inert data. Never use eval(), exec(),
        # shell=True, source, or command substitution here.
        final = ACCEPTED / f"{ingest_id}.json"
        os.replace(shadow, final)

        remaining_files, remaining_bytes = quarantine_usage()

        receipt.update({
            "stage": "1121_ROOT_ACCEPT",
            "result": "ACCEPTED",
            "final_path": str(final),
            "quarantine_files": remaining_files,
            "quarantine_bytes": remaining_bytes,
            "rate_window_attempts": len(recent),
        })

        append_audit_unlocked(receipt)

    print(json.dumps(receipt, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
