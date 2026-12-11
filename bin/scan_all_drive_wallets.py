#!/usr/bin/env python3
import json, re, subprocess
from pathlib import Path

OUT = Path.home() / "ArcaneXus/99_Reports/ALL_DRIVE_WALLET_SWEEP.json"
LOCAL_ROOTS = [Path.home(), Path("/storage/6E2C-45C2")]
SKIP = {".git", "node_modules", "__pycache__", ".cache", "Android"}

PATTERNS = {
    "evm": re.compile(r"\b0x[a-fA-F0-9]{40}\b"),
    "btc_bech32": re.compile(r"\bbc1[qpzry9x8gf2tvdw0s3jn54khce6mua7l]{25,62}\b"),
    "rtc": re.compile(r"\bRTC[a-zA-Z0-9]{20,64}\b"),
    "sol_or_b58": re.compile(r"\b[1-9A-HJ-NP-Za-km-z]{32,44}\b"),
}
WALLET_NAME_RE = re.compile(
    r"(wallet|vault|ledger|accounts|spendable|31|address|seed|keystore|manifest|\.tar|\.zip)",
    re.I,
)

def run(cmd, timeout=60):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except Exception as e:
        class Result: pass
        x = Result()
        x.returncode, x.stdout, x.stderr = 999, "", str(e)
        return x

OUT.parent.mkdir(parents=True, exist_ok=True)

remotes_result = run(["rclone", "listremotes"], 20)
remotes = [r.strip() for r in remotes_result.stdout.splitlines() if r.strip()]
remote_hits = {}
for rem in remotes:
    res = run(["rclone", "lsf", rem, "--recursive", "--files-only"], 180)
    files = res.stdout.splitlines() if res.returncode == 0 else [f"ERR: {res.stderr.strip()}"]
    remote_hits[rem] = {
        "scan_status": "ok" if res.returncode == 0 else "error",
        "total_files": len(files) if res.returncode == 0 else 0,
        "wallet_or_archive_matches": [f for f in files if WALLET_NAME_RE.search(f)],
        "error": res.stderr.strip()[:1000] if res.returncode else None,
    }

found = {k: {} for k in PATTERNS}
archive_toc_hits = []
local_file_count = 0
local_errors = []

for root in LOCAL_ROOTS:
    if not root.exists():
        continue
    for p in root.rglob("*"):
        if any(part in SKIP for part in p.parts):
            continue
        try:
            if not p.is_file():
                continue
            local_file_count += 1
            if p.suffix.lower() in {".tar", ".tgz"} and p.stat().st_size > 0:
                toc = run(["tar", "-tf", str(p)], 120)
                if toc.returncode == 0:
                    matches = [m for m in toc.stdout.splitlines() if WALLET_NAME_RE.search(m)]
                    if matches:
                        archive_toc_hits.append({"archive": str(p), "matches": matches[:500]})
                else:
                    archive_toc_hits.append({"archive": str(p), "error": toc.stderr.strip()[:500]})
            elif p.suffix.lower() == ".zip" and p.stat().st_size > 0:
                toc = run(["unzip", "-Z1", str(p)], 120)
                if toc.returncode == 0:
                    matches = [m for m in toc.stdout.splitlines() if WALLET_NAME_RE.search(m)]
                    if matches:
                        archive_toc_hits.append({"archive": str(p), "matches": matches[:500]})
                else:
                    archive_toc_hits.append({"archive": str(p), "error": toc.stderr.strip()[:500]})
            if p.suffix.lower() in {".json", ".jsonl", ".csv", ".md", ".txt", ".py", ".sh", ".log", ".yaml", ".yml"} and p.stat().st_size < 5_000_000:
                try:
                    data = p.read_text(encoding="utf-8", errors="ignore")
                except Exception as e:
                    local_errors.append({"path": str(p), "error": str(e)[:200]})
                    continue
                for kind, rx in PATTERNS.items():
                    for addr in rx.findall(data):
                        if kind == "sol_or_b58" and (addr.startswith("RTC") or len(set(addr)) < 10):
                            continue
                        found[kind].setdefault(addr, [])
                        if str(p) not in found[kind][addr] and len(found[kind][addr]) < 5:
                            found[kind][addr].append(str(p))
        except (PermissionError, OSError) as e:
            local_errors.append({"path": str(p), "error": str(e)[:200]})

report = {
    "scan_scope": "local home and mounted external storage; all configured rclone remotes at root",
    "local_files_seen": local_file_count,
    "local_scan_errors_sample": local_errors[:100],
    "rclone_remotes_scanned": remotes,
    "remote_drive_inventory": remote_hits,
    "local_archive_toc_matches": archive_toc_hits,
    "counts": {k: len(v) for k, v in found.items()},
    "addresses": found,
    "limitations": [
        "Remote archive contents were not downloaded or streamed; remote archive paths are indexed only.",
        "Only public address patterns are extracted; matches require ownership and chain validation.",
        "Seed phrases and private keys are not extracted or reported."
    ]
}
OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
print(f"Wrote {OUT}")
print("Remotes:", remotes)
for rem, info in remote_hits.items():
    print(f"  {rem} -> status={info['scan_status']}, total={info['total_files']}, wallet/archive_hits={len(info['wallet_or_archive_matches'])}")
print("Local files seen:", local_file_count)
print("Local archive TOC matches:", len(archive_toc_hits))
print("Local address counts:", report["counts"])
print("NOTE: remote archive members are not read; remote archive paths are indexed only.")
