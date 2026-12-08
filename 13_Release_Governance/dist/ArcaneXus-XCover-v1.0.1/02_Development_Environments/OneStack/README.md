# ArcaneXus OneStack development toolchain

This package contains the deterministic OneStack compiler, bounded scratch VM,
and fail-closed T0-T7 adapter. It is a development integration, not an activated
production executor.

## Commands

Run from this directory:

```sh
python -m anx status
python -m anx legend
python -m anx compile programs/genesis.sov
python -m anx simulate programs/genesis.sov --expect derived
python -m anx selftest
```

- `compile` produces a deterministic 88-byte-word payload summary.
- `simulate` executes only in scratch memory and validates the candidate.
- The default adapter reads the real canonical ledger head through
  `06_Ledger/chain.py::verify_chain`.
- `anx/authority.py` verifies transaction-bound Ed25519 evidence using OpenSSL,
  a pinned public-key fingerprint, exact `1121 ROOT` subject/scope, and a
  maximum 300-second validity window. No public key, trust pin, or signed grant
  is provisioned on this device, so the verifier currently denies T6.
- T6 uses the existing SHA-256 chain-v2 writer's conditional append contract:
  expected-head comparison, process lock, duplicate transaction-key rejection,
  append, fsync, and post-append verification.
- T7 publishes an atomic JSON projection correlated to the T6 receipt. The
  projection is a file-backed state projection, not a POSIX shared-memory
  mapping. Its default target is `/dev/shm/anx_shm`.
- The write-gate provider is intentionally NOT configured. No boolean flag or
  CLI command can grant authority or open the gate.
- On Android/Termux, `/dev/shm` is absent in the inspected XCover environment.
  T7 preflight therefore blocks before T6 can append.
- Tests exercise successful T6/T7 using temporary test ledgers and projection
  files. They do not authorize or modify the production ledger.

## Current operational gate

Authority: `UNVERIFIED`  
Write gate: `LOCKED_REVIEW_REQUIRED`  
Execution: `DISABLED`  
Production persistence: `DISABLED`

The canonical `06_Ledger/chain.py` SHA-256 chain-v2 remains the sole ledger.
No Merkle ledger, second writer, service, network listener, or live executor is
introduced by this integration.
