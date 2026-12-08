#!/usr/bin/env python3
"""Read-only ArcaneXus MAX repository, artifact and SHA-256 chain-v2 audit.

Only the optional JSON report is written. Runtime, source, tests and ledger are untouched.
"""
from __future__ import annotations
import argparse, hashlib, importlib.util, json, os, sys
from pathlib import Path

sys.dont_write_bytecode = True

CANONICAL_NAMES = [
    "arcanexus_ios_core.py", "arcanexus_ios_core_secure.py",
    "sovscript_onestack_compiler.py", "anx_universal_crypto_wallet.py",
    "anx_bounty_reconcile.py", "execute_payout_claim.py",
    "generate_and_claim.py", "inspect_queue.py", "automate_all.sh",
    "sovsh_bootstrap.py", "anx_hud.py", "ax-cleanup",
    "ArcaneXus_OneStack.sov", "DragonScript.sov.md",
    "GCIK_AUTHORITY_3.1.0.theta.sov", "sovereign_root.rs",
    "sovereign_dyad_fold_kernel.rs", "arcanexus_ios_mobile_ui.html",
    "anx-build-all.sh", "build_iso.sh", "xcover_edge_daemon.py",
    "xcover_edge_sync.sh", "wg-matrix0-voidspace.conf",
    "wg-matrix0-xcover.conf", "hphvnr_telemetry_sim.py",
    "arcanexus_sovereign_node.c", "anx_boot_stub.asm",
    "morningstar_council_bridge.py", "svp2_verification_battery.py",
    "morningstar_seed.py", "loom_weaver.py", "mind_core.py",
    "command_registry.py", "operator_runtime.py", "chain.py",
]
DOMAIN_TOKENS = {
    "MorningStar": ("morningstar", "council", "familiar"),
    "SovSh": ("sovsh", "operator", "arcanexus.py", "anx"),
    "SovScript": ("sovscript", ".sov"),
    "Theta": ("theta", "phoenix", "squid", "dragon", "unicorn", "mermaid"),
    "OneStack": ("onestack", "opcode", "vm"),
    "Loom Weaver": ("loom", "weaver", "context", "cas"),
    "T0-T7": ("t0", "t1", "t2", "t3", "t4", "t5", "t6", "t7", "pipeline"),
    "00777 / OMNISCOPE": ("omniscope", "00777", "unified_reality_spec"),
    "1121 ROOT / authority": ("authority", "identity", "1121", "sovereign_root"),
    "Historical systems": ("infinity", "omn inexus", "shadow", "apex", "fold"),
}

def classify(path: Path, size: int) -> str:
    parts = {p.lower() for p in path.parts}
    name = path.name.lower()
    if size == 0:
        return "missing_or_empty"
    if any(x in name for x in (".bak", ".old", ".orig")) or "archive" in parts or "historical" in parts:
        return "historical"
    if any(x in name for x in ("prototype", "experiment", "sim", "scratch", "draft")) or "experimental" in parts or "research_library" in parts:
        return "experimental"
    return "current"

def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

def domain_for(path: str) -> list[str]:
    low = path.lower()
    found = [domain for domain, tokens in DOMAIN_TOKENS.items() if any(token in low for token in tokens)]
    return found or ["Unclassified"]

def verify_existing_chain(ledger: Path) -> dict:
    verifier = ledger.parent / "chain.py"
    if not verifier.is_file():
        return {"status": "UNVERIFIED", "reason": "canonical chain.py not found beside ledger"}
    try:
        spec = importlib.util.spec_from_file_location("arcanexus_readonly_chain_verifier", verifier)
        if spec is None or spec.loader is None:
            return {"status": "ERROR", "reason": "cannot load canonical chain verifier"}
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        result = module.verify_chain(ledger)
        result["status"] = "PASS" if result.get("ok") else "FAIL"
        result["verifier"] = str(verifier)
        return result
    except Exception as exc:
        return {"status": "ERROR", "reason": str(exc), "verifier": str(verifier)}

def audit_root(root: Path) -> dict:
    entry = {"root": str(root), "exists": root.exists(), "readable": False, "files": [], "errors": []}
    if not root.exists():
        entry["status"] = "MISSING_ROOT"
        return entry
    if not root.is_dir():
        entry["status"] = "NOT_DIRECTORY"
        return entry
    entry["readable"] = True
    entry["status"] = "SCANNED"
    for base, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in {".git", ".venv", "venv", "node_modules"})
        for filename in sorted(files):
            file_path = Path(base) / filename
            try:
                if file_path.is_symlink() or not file_path.is_file():
                    continue
                stat = file_path.stat()
                relative = str(file_path.relative_to(root))
                entry["files"].append({
                    "path": relative, "bytes": stat.st_size,
                    "sha256": sha256_file(file_path),
                    "classification": classify(Path(relative), stat.st_size),
                    "domains": domain_for(relative),
                })
            except OSError as exc:
                entry["errors"].append({"path": str(file_path), "error": str(exc)})
    entry["file_count"] = len(entry["files"])
    return entry

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--roots", nargs="+", required=True, type=Path)
    parser.add_argument("--json-out", type=Path)
    args = parser.parse_args()
    roots = [root.expanduser().resolve() for root in args.roots]
    results = [audit_root(root) for root in roots]
    files = [{"root": result["root"], **item} for result in results for item in result["files"]]
    by_name = {}
    for item in files:
        by_name.setdefault(Path(item["path"]).name, []).append(item)
    expected = []
    for name in CANONICAL_NAMES:
        matches = by_name.get(name, [])
        expected.append({
            "name": name, "status": "PRESENT" if matches else "MISSING",
            "matches": [{"root": x["root"], "path": x["path"], "sha256": x["sha256"]} for x in matches],
        })
    ledgers = []
    for item in files:
        if Path(item["path"]).name == "events.jsonl":
            ledger_path = Path(item["root"]) / item["path"]
            ledgers.append({"path": str(ledger_path), **verify_existing_chain(ledger_path)})
    tests = [
        {"root": item["root"], "path": item["path"], "bytes": item["bytes"]}
        for item in files
        if Path(item["path"]).suffix == ".py" and (
            Path(item["path"]).name.startswith("test_")
            or Path(item["path"]).name.endswith("_test.py")
            or "suite" in Path(item["path"]).name.lower()
        )
    ]
    totals = {
        "roots_requested": len(roots),
        "roots_scanned": sum(x["status"] == "SCANNED" for x in results),
        "roots_missing": sum(x["status"] == "MISSING_ROOT" for x in results),
        "files": len(files),
        "current": sum(x["classification"] == "current" for x in files),
        "historical": sum(x["classification"] == "historical" for x in files),
        "experimental": sum(x["classification"] == "experimental" for x in files),
        "missing_or_empty": sum(x["classification"] == "missing_or_empty" for x in files),
        "expected_names_present": sum(x["status"] == "PRESENT" for x in expected),
        "expected_names_missing": sum(x["status"] == "MISSING" for x in expected),
        "test_files_discovered": len(tests),
    }
    report = {
        "schema": "arcanexus.max.reconciliation.v1",
        "mode": "READ_ONLY",
        "safety": {"runtime_modified": False, "ledger_modified": False, "tests_executed": False,
                   "services_started": False, "authority": "UNVERIFIED",
                   "write_gate": "LOCKED_REVIEW_REQUIRED", "execution": "DISABLED"},
        "totals": totals, "roots": results, "canonical_artifacts": expected,
        "ledger_verification": ledgers, "test_discovery": tests,
    }
    if args.json_out:
        output = args.json_out.expanduser()
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print("JSON report:", output)
    print(json.dumps({"totals": totals, "ledger_verification": ledgers, "safety": report["safety"]}, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
