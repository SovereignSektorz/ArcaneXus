# Security and Trust Boundaries

- Project seal and identity strings are not cryptographic private keys.
- No private signing key, API token, SSH private key, live user state, or production ledger history is included.
- Authority is not inferred from username, seal, AI response, or GitHub access.
- Execution is disabled by default. Do not enable host execution without provisioned keys, pinned trust root, scoped grants, expiry/revocation, and audit.
- Keep APIs loopback-only unless authenticated transport is separately reviewed.
- Simulation is not physical validation.
- Report vulnerabilities privately to the repository maintainer before public disclosure.
