# v1.0.0 Release Scope and Acceptance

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
