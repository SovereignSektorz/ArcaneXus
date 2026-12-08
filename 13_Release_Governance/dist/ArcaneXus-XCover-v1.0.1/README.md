# ArcaneXus XCover v1.0.0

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
