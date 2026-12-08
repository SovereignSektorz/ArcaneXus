#!/usr/bin/env python3
"""ArcaneXus 00777 Convergence Kernel.
Offline mathematical reference implementation.
"""

import json
import math
import hashlib
import time
from pathlib import Path

ROOT = Path.home() / "ArcaneXus"
BASE = ROOT / "02_Development_Environments" / "Convergence"
LEDGER = BASE / "convergence_ledger.jsonl"

WEIGHTS = {
    "PD": 1 / 3,
    "DE": 1 / 3,
    "EP": 1 / 3
}

EPSILON_CRIT = 0.08
VERSION = "00777.1"


def vector(value):
    if not isinstance(value, list) or not value:
        raise ValueError("Projection must be a non-empty vector")
    result = [float(x) for x in value]
    if not all(math.isfinite(x) for x in result):
        raise ValueError("Non-finite projection")
    return result


def normalize(v):
    magnitude = math.sqrt(sum(x*x for x in v))
    if magnitude == 0:
        raise ValueError("Zero projection cannot be normalized")
    return [x / magnitude for x in v]


def distance(a, b):
    if len(a) != len(b):
        raise ValueError("Projection dimensions differ")
    return math.sqrt(sum((x-y)**2 for x, y in zip(a, b)))


def fold(P, D, E):
    """Common latent representation via normalized projections."""
    P, D, E = map(normalize, (P, D, E))
    return {
        "P": P,
        "D": D,
        "E": E,
        "Z": [
            (p+d+e)/3
            for p, d, e in zip(P, D, E)
        ]
    }


def convergence_error(state):
    P, D, E = state["P"], state["D"], state["E"]

    return (
        WEIGHTS["PD"] * distance(P, D)
        + WEIGHTS["DE"] * distance(D, E)
        + WEIGHTS["EP"] * distance(E, P)
    )


def checksum(record):
    payload = json.dumps(
        record, sort_keys=True, separators=(",", ":")
    ).encode()
    return hashlib.sha256(payload).hexdigest()


def record_event(event):
    BASE.mkdir(parents=True, exist_ok=True)

    previous = "GENESIS"
    if LEDGER.exists():
        with LEDGER.open() as f:
            for line in f:
                try:
                    previous = json.loads(line)["hash"]
                except (ValueError, KeyError):
                    raise RuntimeError("Ledger integrity failure")

    record = {
        "timestamp": time.time(),
        "version": VERSION,
        "previous_hash": previous,
        **event
    }

    record["hash"] = checksum(record)

    with LEDGER.open("a") as f:
        f.write(json.dumps(record) + "\n")

    return record


def verify_ledger():
    previous = "GENESIS"

    if not LEDGER.exists():
        return True

    with LEDGER.open() as f:
        for line in f:
            record = json.loads(line)
            stored = record.pop("hash")
            if record["previous_hash"] != previous:
                return False
            if checksum(record) != stored:
                return False
            previous = stored

    return True


def evaluate(P, D, E):
    state = fold(vector(P), vector(D), vector(E))
    error = convergence_error(state)

    status = (
        "CONVERGED"
        if error <= EPSILON_CRIT
        else "REVIEW_REQUIRED"
    )

    event = {
        "operation": "CONVERGENCE_EVALUATION",
        "error": error,
        "threshold": EPSILON_CRIT,
        "status": status,
        "latent_state": state["Z"],
        "physical": state["P"],
        "digital": state["D"],
        "symbolic": state["E"]
    }

    receipt = record_event(event)

    return {
        "identity": "1121_ROOT",
        "principle": "00777",
        "status": status,
        "error": error,
        "threshold": EPSILON_CRIT,
        "ledger_hash": receipt["hash"],
        "execution_authorized": False
    }


def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="ArcaneXus 00777 Convergence Kernel"
    )
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--evaluate", action="store_true")
    parser.add_argument("--physical", nargs="+", type=float)
    parser.add_argument("--digital", nargs="+", type=float)
    parser.add_argument("--symbolic", nargs="+", type=float)

    args = parser.parse_args()

    if args.verify:
        print("LEDGER:", "VALID" if verify_ledger() else "INVALID")
        return

    if args.test:
        result = evaluate(
            [1, 0], [0.999, 0.001], [1, 0]
        )
        print(json.dumps(result, indent=2))
        print("TEST:", "PASS" if result["status"] == "CONVERGED" else "FAIL")
        return

    if args.evaluate:
        if not all((args.physical, args.digital, args.symbolic)):
            parser.error("Provide all three projections")
        print(json.dumps(
            evaluate(args.physical, args.digital, args.symbolic),
            indent=2
        ))
        return

    parser.print_help()


if __name__ == "__main__":
    main()
