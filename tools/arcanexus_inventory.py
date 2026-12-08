#!/usr/bin/env python3
"""ArcaneXus read-only Termux inventory and evidence report."""

from __future__ import annotations

import hashlib
import json
import os
import platform
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXCLUDED = {".git", ".venv", "__pycache__", "node_modules"}
REPORT_DIR = ROOT / "reports"


def command(args: list[str]) -> dict:
    executable = shutil.which(args[0])
    if not executable:
        return {"available": False}
    try:
        result = subprocess.run(
            [executable, *args[1:]],
            capture_output=True,
            text=True,
            timeout=8,
            check=False,
        )
        return {
            "available": True,
            "returncode": result.returncode,
            "output": (result.stdout + result.stderr).strip()[:12000],
        }
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"available": True, "error": str(exc)}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def git_state() -> dict:
    return {
        "branch": command(["git", "-C", str(ROOT), "branch", "--show-current"]),
        "status": command(["git", "-C", str(ROOT), "status", "--short", "--branch"]),
        "commit": command(["git", "-C", str(ROOT), "rev-parse", "HEAD"]),
    }


def repository_inventory() -> dict:
    files = []
    counts = {}
    for base, dirs, names in os.walk(ROOT):
        dirs[:] = sorted(d for d in dirs if d not in EXCLUDED)
        for name in sorted(names):
            path = Path(base) / name
            relative = path.relative_to(ROOT).as_posix()
            suffix = path.suffix.lower() or "[no extension]"
            counts[suffix] = counts.get(suffix, 0) + 1
            try:
                info = path.stat()
                entry = {
                    "path": relative,
                    "bytes": info.st_size,
                    "sha256": sha256(path),
                }
            except (OSError, PermissionError):
                entry = {"path": relative, "error": "unreadable"}
            files.append(entry)
    return {
        "file_count": len(files),
        "extension_counts": dict(sorted(counts.items())),
        "files": files,
    }


def main() -> int:
    REPORT_DIR.mkdir(exist_ok=True)
    report = {
        "schema": "arcanexus.inventory.v1",
        "classification": "OBSERVATION",
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "host": socket.gethostname(),
        "platform": platform.platform(),
        "python": sys.version,
        "architecture": platform.machine(),
        "repository": str(ROOT),
        "storage": command(["df", "-h", str(ROOT)]),
        "memory": command(["cat", "/proc/meminfo"]),
        "git": git_state(),
        "tools": {
            name: shutil.which(name)
            for name in (
                "git", "python", "python3", "pytest",
                "clang", "rustc", "cargo", "ollama",
                "termux-info", "wg"
            )
        },
        "repository_inventory": repository_inventory(),
    }

    payload = json.dumps(
        report, indent=2, sort_keys=True
    ).encode("utf-8")
    digest = hashlib.sha256(payload).hexdigest()

    destination = REPORT_DIR / "arcanexus_inventory.json"
    temporary = destination.with_suffix(".json.tmp")
    temporary.write_bytes(payload)
    temporary.replace(destination)

    print("========== ARCANEXUS INVENTORY ==========")
    print(f"Repository: {ROOT}")
    print(f"Files inspected: {report['repository_inventory']['file_count']}")
    print(f"Python: {platform.python_version()}")
    print(f"Architecture: {platform.machine()}")
    print(f"Evidence: {destination}")
    print(f"Report SHA-256: {digest}")
    print()
    print("========== GIT STATUS ==========")
    print(report["git"]["status"].get("output", "Unavailable"))
    print()
    print("Inventory complete. No repository source files were modified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
