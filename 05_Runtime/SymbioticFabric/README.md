# ArcaneXus SymbioticFabric

Status: SCAFFOLDED_OR_SIMULATED — not an active mesh.

This milestone adds offline-safe protocol primitives: node-manifest validation, event integrity hashes, fail-closed peer-authentication hooks, vector-clock comparison, conflict-preserving state reconciliation, and capability-based route-candidate selection.

Safety boundary:
- No sockets, listeners, background services, timers, package installs, or remote execution.
- No private keys are generated or copied.
- Node manifests cannot self-assert verified identity or authority.
- SHA-256 proves content integrity only; it is not a digital signature or peer authentication.
- Peer events are rejected by default unless a separately configured verifier explicitly accepts them.
- Route selection returns a candidate only; it does not authorize or execute work.
- Concurrent state changes are preserved as REVIEW_REQUIRED; no last-write-wins overwrite.
- The canonical 06_Ledger/chain.py format and writer are untouched.

Run tests from the ArcaneXus root:
PYTHONPATH=05_Runtime/SymbioticFabric python -m unittest discover -s 05_Runtime/SymbioticFabric/tests -v

Next integration gate: both nodes online, independently provisioned Ed25519 node identities, pinned trust and revocation records, authenticated transport, replay protection, and review of the existing sync implementation. No node is a permanent master; human authority remains non-delegable.
