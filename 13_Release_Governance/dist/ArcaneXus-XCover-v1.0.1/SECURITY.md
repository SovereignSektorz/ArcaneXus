# Security and Trust Boundaries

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
