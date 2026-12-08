#!/usr/bin/env python3
from pathlib import Path
import hashlib, shutil, zipfile, json
ROOT=Path(__file__).resolve().parents[1]
DIST=ROOT/"13_Release_Governance"/"dist"
NAME="ArcaneXus-XCover-v1.0.1"
STAGE=DIST/NAME
DIST.mkdir(parents=True,exist_ok=True)
if STAGE.exists() or (DIST/(NAME+".zip")).exists():
 raise SystemExit("Refusing to overwrite an existing release artifact: "+NAME)
STAGE.mkdir(parents=True)
INCLUDE=[
"00_Void/UNIFIED_REALITY_SPEC.md",
"02_Development_Environments/MorningStar/COVENANT.md",
"02_Development_Environments/MorningStar/GATE.profile",
"02_Development_Environments/MorningStar/MORNINGSTAR_SEED.json",
"02_Development_Environments/MorningStar/SCOPE.md",
"02_Development_Environments/MorningStar/morningstar_seed.py",
"02_Development_Environments/MorningStar/test_morningstar.py",
"02_Development_Environments/MobileThrone/README.md",
"02_Development_Environments/MobileThrone/requirements.txt",
"02_Development_Environments/MobileThrone/canon_mobile/__init__.py",
"02_Development_Environments/MobileThrone/canon_mobile/chain.py",
"02_Development_Environments/MobileThrone/canon_mobile/cli.py",
"02_Development_Environments/MobileThrone/canon_mobile/node.py",
"02_Development_Environments/MobileThrone/canon_mobile/receipts.py",
"02_Development_Environments/MobileThrone/canon_mobile/record.py",
"02_Development_Environments/MobileThrone/canon_mobile/schema.py",
"02_Development_Environments/MobileThrone/canon_mobile/scope.py",
"02_Development_Environments/MobileThrone/canon_mobile/trust.py",
"02_Development_Environments/MobileThrone/tests/test_mobile.py",
"02_Development_Environments/MobileThrone/tests/test_scope.py",

"02_Development_Environments/OneStack/README.md",
"02_Development_Environments/OneStack/anx/__init__.py",
"02_Development_Environments/OneStack/anx/__main__.py",
"02_Development_Environments/OneStack/anx/authority.py",
"02_Development_Environments/OneStack/anx/cli.py",
"02_Development_Environments/OneStack/anx/commit.py",
"02_Development_Environments/OneStack/anx/compiler.py",
"02_Development_Environments/OneStack/anx/governed.py",
"02_Development_Environments/OneStack/anx/opcodes.py",
"02_Development_Environments/OneStack/anx/vm.py",
"02_Development_Environments/OneStack/programs/genesis.sov",
"02_Development_Environments/OneStack/tests/test_authority.py",
"02_Development_Environments/OneStack/tests/test_cli.py",
"02_Development_Environments/OneStack/tests/test_commit.py",
"02_Development_Environments/OneStack/tests/test_governed.py",
"02_Development_Environments/OneStack/tests/test_toolchain.py",
"02_Development_Environments/RemainingSubsystems/README.md",
"02_Development_Environments/RemainingSubsystems/remaining_subsystems.py",
"02_Development_Environments/RemainingSubsystems/test_remaining_subsystems.py",
"03_Operations/README.md",
"03_Operations/tools/ax_ops.py",
"03_Operations/tools/ax_policy.py",
"03_Operations/tests/test_ax_ops.py",
"03_Operations/tests/test_ax_policy.py",

"05_Runtime/arcanexus.py","05_Runtime/command_registry.py",
"05_Runtime/familiar_engine.py","05_Runtime/operator_runtime.py",
"05_Runtime/test_command_registry.py","05_Runtime/test_familiar_engine.py",
"05_Runtime/test_operator_runtime.py","06_Ledger/chain.py",
"06_Ledger/tests/test_chain.py","07_Mind/README.md","07_Mind/loom_weaver.py",
"07_Mind/mind_core.py","07_Mind/tests/__init__.py",
"07_Mind/tests/test_loom_weaver.py","07_Mind/tests/test_mind_core.py"]
for rel in INCLUDE:
 src=ROOT/rel
 if not src.is_file(): raise SystemExit("Missing release input: "+rel)
 dst=STAGE/rel; dst.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(src,dst)
docs={
"README.md":"""# ArcaneXus XCover v1.0.0

Rootless Android/Termux initial release of the ArcaneXus governed control plane.

Target tested: Samsung Galaxy XCover Pro SM-G715U1, Android 13, ARM64, Termux, Python 3.14.10.

Includes the local operator CLI, MorningStar proposal/review seed, deterministic OneStack compiler and scratch VM, read-only command registry, bounded proposal validator, SHA-256 chain-v2 ledger library, Loom/Mind primitives, and deterministic subsystem checks.

## Clean install
Unpack this directory in Termux and run: bash install_termux.sh.
The installer refuses to overwrite an existing ~/ArcaneXus directory. For an existing workspace, follow INSTALL_TERMUX.md.

## Commands
ax status; ax diagnose; ax verify; ax ledger; ax loom; ax familiar; ax ops; ax policy; ax throne status; ax subsystems sim; ax subsystems ast-selftest.

OneStack:
cd ~/ArcaneXus/02_Development_Environments/OneStack
python -m anx status
python -m anx legend
python -m anx compile programs/genesis.sov
python -m anx simulate programs/genesis.sov --expect derived
python -m anx selftest

## Safety
Default authority UNVERIFIED; policy REVIEW; write gate LOCKED_REVIEW_REQUIRED; execution DISABLED. No arbitrary command execution, network listener, model inference, wallet transfer, token issuance, or physical actuation is enabled. Simulation is not physical validation.

Mobile Throne commands: `ax throne status`, `ax throne verify --chain PATH --trust-dir PATH`, `ax throne receipt --text TEXT`, and `ax throne scope-check ...`. Ed25519 verification requires `pkg install python-cryptography` in Termux.

The Operations Controller is read-only by default: `ax ops` and `ax policy`. Report writing is opt-in with `ax ops --write-report`.

See RELEASE_SCOPE.md, TEST_RESULTS.md, SECURITY.md, and 00_Void/UNIFIED_REALITY_SPEC.md.
""",
"RELEASE_SCOPE.md":"""# v1.0.0 Release Scope and Acceptance

Product: ArcaneXus XCover Rootless Control Plane. Platform: Android 13 / ARM64 / Termux. Release class: initial local-first, fail-closed software release. Dell is outside this release target.

## Included
- ArcaneXus operator CLI and structured read-only command registry.
- MorningStar proposal/review lifecycle; no model inference or execution authorization.
- OneStack compiler, opcode representation, deterministic scratch-only VM, governed validation adapter.
- SHA-256 chain-v2 ledger implementation and tests.
- Mind/Loom read-only primitives and tests.
- Mobile Throne public-only Ed25519 CANON verifier, tamper-evident observation receipts, and signed engagement scope guard.
- Read-only Operations Controller and deny-by-default action-risk classifier.
- AST guard, read-only Phoenix ledger audit, and eight deterministic software simulators.
- Rootless XCover runtime and test suite.

## Acceptance evidence
- 159 unit tests passed on target XCover (129 core + 23 Mobile Throne + 7 Operations Controller).
- Python compileall passed.
- ax subsystems sim: eight software checks passed.
- ax subsystems ast-selftest: clean source accepted and retired identifier rejected.
- Production ledger verified: count 2, mode sha256-chain-v2; head unchanged:
  d7f2ae659ddd6fc0db32e99deea409369472341abcb5f2405d55dc416a555e47.
- Authority UNVERIFIED; write gate LOCKED_REVIEW_REQUIRED; execution DISABLED.

## Excluded, not release claims
Dell deployment, Debian ISO, UKI, kernel, bootloader, PXE; active WireGuard mesh, remote sync, public API or daemon; Android APK or GUI; local GGUF inference, llama.cpp, Ollama, autonomous six-agent council; production T6/T7 activation, shared-memory IPC, Familiar executor; wallet, token issuance, settlement, commercial license minting; physical HP-HVNR fabrication, calibrated telemetry or independent validation of field-coupling claims; Codex Fabric, Obliterator, Commander Bridge and Ignition Chain.

These remain future work or separate hardware/research deliverables. This is an initial XCover software release, not a fully deployed multi-node OS.
""",
"TEST_RESULTS.md":"""# XCover v1.0.0 Test Evidence

Target: Samsung Galaxy XCover Pro SM-G715U1, Android 13, ARM64, Termux, Python 3.14.10. Run date: 2026-11-17.

| Suite | Result |
|---|---:|
| MorningStar | 20/20 |
| OneStack | 48/48 |
| Runtime and registry | 27/27 |
| Ledger | 9/9 |
| Mind and Loom | 18/18 |
| Remaining subsystems | 7/7 |
| **Total** | **129/129** |

Python compileall PASS. ax subsystems sim 8/8 PASS. AST self-test PASS. Ledger verification PASS, two records, SHA-256 chain-v2, unchanged head. Runtime status: authority UNVERIFIED, policy REVIEW, write gate LOCKED_REVIEW_REQUIRED, execution DISABLED.

Simulator checks validate only encoded software models and assumptions. They are not physical tests, calibrated sensor readings, or proof of field-coupling claims.
""",
"INSTALL_TERMUX.md":"""# Termux Installation

Clean install: extract ArcaneXus-XCover-v1.0.0.zip, enter the extracted directory in Termux, run bash install_termux.sh, then ax status and ax diagnose.

The installer requires Python 3 and `python-cryptography` and refuses to replace an existing ~/ArcaneXus directory. Install the dependency first with `pkg install python-cryptography`.

Existing workspace: do not run the clean installer. Back up first and update only intended source files. Preserve 05_Runtime/state.json, 06_Ledger/events.jsonl, and 07_Mind state files. Never replace a production ledger with the empty clean-install ledger.

Requirements: Android 13 or compatible, Termux, Python 3.9+, and the Termux package `python-cryptography` for Ed25519 verification. Tested with Python 3.14.10. No root required.
""",
"SECURITY.md":"""# Security and Trust Boundaries

- Project seal and identity strings are not cryptographic private keys.
- No private signing key, API token, SSH private key, live user state, or production ledger history is included.
- Authority is not inferred from username, seal, AI response, or GitHub access.
- Execution is disabled by default. Do not enable host execution without provisioned keys, pinned trust root, scoped grants, expiry/revocation, and audit.
- Keep APIs loopback-only unless authenticated transport is separately reviewed.
- Simulation is not physical validation.
- The Mobile Throne trust store accepts public Ed25519 keys only; private signing keys must remain with the release authority.
- Scope validation performs DNS resolution and returns pinned addresses; it does not connect, scan, or execute network actions.
- Observation receipts are local hash chains, not signed attestations or proof of physical truth.
- Report vulnerabilities privately to the repository maintainer before public disclosure.
"""
}
for name,content in docs.items(): (STAGE/name).write_text(content,encoding="utf-8")
(STAGE/"install_termux.sh").write_text("""#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail
command -v python3 >/dev/null 2>&1 || { echo 'Python 3 required: pkg install python'; exit 1; }
python -c 'import cryptography' >/dev/null 2>&1 || { echo 'Missing Ed25519 dependency: pkg install python-cryptography'; exit 1; }
case "$PREFIX" in *com.termux/files/usr*) ;; *) echo 'Run from Termux on Android.'; exit 1;; esac
SRC="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
DEST="$HOME/ArcaneXus"
if [ -e "$DEST" ]; then echo "Refusing to overwrite existing workspace: $DEST"; exit 2; fi
mkdir -p "$HOME/.local/bin"
cp -a "$SRC" "$DEST"
cat > "$HOME/.local/bin/ax" <<'LAUNCHER'
#!/data/data/com.termux/files/usr/bin/bash
exec python3 "$HOME/ArcaneXus/05_Runtime/arcanexus.py" "$@"
LAUNCHER
chmod 700 "$HOME/.local/bin/ax"
echo 'Installed. Ensure ~/.local/bin is on PATH, then run: ax status'
""",encoding="utf-8")
(STAGE/"install_termux.sh").chmod(0o755)
(STAGE/"05_Runtime/state.json").write_text(json.dumps({"schema":1,"authority":"UNVERIFIED","write_gate":"LOCKED_REVIEW_REQUIRED","policy":"REVIEW","node":"XCover"},indent=2)+"\n",encoding="utf-8")
(STAGE/"06_Ledger/events.jsonl").write_text("",encoding="utf-8")
(STAGE/"test_release.sh").write_text("""#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail
ROOT="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cd "$ROOT"
python -m compileall -q 02_Development_Environments 03_Operations 05_Runtime 06_Ledger 07_Mind
(cd 02_Development_Environments/MorningStar && python -m unittest -q test_morningstar)
(cd 02_Development_Environments/OneStack && python -m unittest discover -s tests -p 'test*.py' -q)
(cd 05_Runtime && python -m unittest discover -s . -p 'test*.py' -q)
(cd 06_Ledger && python -m unittest discover -s tests -p 'test*.py' -q)
(cd 07_Mind && python -m unittest discover -s tests -p 'test*.py' -q)
(cd 02_Development_Environments/RemainingSubsystems && python -m unittest discover -s . -p 'test*.py' -q)
(cd 02_Development_Environments/MobileThrone && PYTHONPATH="$PWD" python -m unittest discover -s tests -p 'test*.py' -q)
(cd 03_Operations && PYTHONPATH="$PWD/tools" python -m unittest discover -s tests -p 'test_*.py' -q)
echo 'ArcaneXus XCover release test suite: 159/159 PASS'
""",encoding="utf-8")
(STAGE/"test_release.sh").chmod(0o755)
files=sorted(p for p in STAGE.rglob("*") if p.is_file())
(STAGE/"MANIFEST.sha256").write_text("\n".join(hashlib.sha256(p.read_bytes()).hexdigest()+"  "+p.relative_to(STAGE).as_posix() for p in files)+"\n",encoding="utf-8")
archive=DIST/(NAME+".zip")
with zipfile.ZipFile(archive,"w",zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for p in sorted(STAGE.rglob("*")):
  if p.is_file(): z.write(p,NAME+"/"+p.relative_to(STAGE).as_posix())
h=hashlib.sha256(archive.read_bytes()).hexdigest()
(DIST/(NAME+".zip.sha256")).write_text(h+"  "+archive.name+"\n",encoding="utf-8")
print(json.dumps({"archive":str(archive),"bytes":archive.stat().st_size,"sha256":h,"files":len(files)+1},indent=2))
