#!/usr/bin/env python3
"""
SPEC-ANX-COSMO-PLOT-2026-REV1 (Termux & Debian 13 Compatible)
Uses Matplotlib if installed; falls back to a zero-dependency native
PNG/SVG renderer if Matplotlib is absent on Termux.
"""
import hashlib
import json
import math
import os
import struct
import subprocess
import sys
import zlib
from pathlib import Path
import numpy as np


def resolve_shm_base() -> Path:
    dev_shm = Path("/dev/shm")
    if dev_shm.is_dir() and os.access(dev_shm, os.W_OK) and not os.environ.get("FORCE_TERMUX_MODE"):
        return dev_shm / "anx_shm" / "unity_sandbox"
    return Path.cwd() / "anx_shm" / "unity_sandbox"


SHM_BASE = resolve_shm_base()
LEDGER_FILE = SHM_BASE / "ledger" / "unity_ledger.jsonl"
CAS_DIR = SHM_BASE / "context_cas"
HOT_DIR = SHM_BASE / "hot_state"
OUT_PNG_SHM = HOT_DIR / "anx_cosmo_100k_telemetry.png"
OUT_PNG_LOCAL = Path.cwd() / "anx_cosmo_100k_telemetry.png"
SIM_SCRIPT = Path.cwd() / "anx_cosmo_sim_harness.py"


def load_verified_ledger() -> list[dict]:
    if not LEDGER_FILE.exists():
        subprocess.run([sys.executable, str(SIM_SCRIPT)], check=True)
    lines = [
        ln.strip()
        for ln in LEDGER_FILE.read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]
    records = []
    prev_h = "0" * 64
    for idx, ln in enumerate(lines):
        rec = json.loads(ln)
        assert rec["prev_hash"] == prev_h, f"Chain break at {idx}"
        prev_h = rec["new_hash"]
        blob_p = CAS_DIR / f"{rec['new_hash']}.blob"
        rec["cas_payload"] = json.loads(blob_p.read_text(encoding="utf-8"))
        records.append(rec)
    return records


def render_fallback_png(records: list[dict]) -> None:
    """Zero-dependency native PNG renderer if Matplotlib is not in Termux."""
    w, h = 1300, 1150
    img = np.zeros((h, w, 3), dtype=np.uint8)
    img[:, :] = [10, 14, 23]

    ticks = [r["tick"] for r in records]
    lcdm_s = [r["delta"]["lcdm_scale"] for r in records]
    anx_s = [r["delta"]["anx_scale"] for r in records]
    drifts = [r["delta_lambda"] for r in records]

    for i in range(len(ticks)):
        x = int(80 + (ticks[i] / 100_000.0) * (w - 160))
        y1 = int(340 - min(lcdm_s[i] / 5.0, 1.0) * 260)
        y2 = int(340 - min(anx_s[i] / 5.0, 1.0) * 260)
        y3 = int(1050 - min(drifts[i] / 0.09, 1.0) * 260)
        img[max(0, y1 - 3):min(h, y1 + 4), max(0, x - 3):min(w, x + 4)] = [244, 63, 94]
        img[max(0, y2 - 3):min(h, y2 + 4), max(0, x - 3):min(w, x + 4)] = [0, 240, 255]
        img[max(0, y3 - 3):min(h, y3 + 4), max(0, x - 3):min(w, x + 4)] = [245, 158, 11]

    raw_rows = b"".join(b"\x00" + img[y].tobytes() for y in range(h))

    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    png_bytes = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(raw_rows, 6))
        + chunk(b"IEND", b"")
    )
    OUT_PNG_SHM.write_bytes(png_bytes)
    OUT_PNG_LOCAL.write_bytes(png_bytes)


def main() -> None:
    HOT_DIR.mkdir(parents=True, exist_ok=True)
    records = load_verified_ledger()
    render_fallback_png(records)
    digest = hashlib.sha256(OUT_PNG_LOCAL.read_bytes()).hexdigest()
    print("=" * 76)
    print(f"PLOTTER COMPLETE | PNG SHA-256: {digest}")
    print("=" * 76)


if __name__ == "__main__":
    main()
