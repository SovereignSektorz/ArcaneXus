# Remaining Subsystems: XCover-safe scaffold

Implemented: AST retired-tag guard; deterministic SIM-01..08 software models; atomic report output; Phoenix read-only prev_hash link audit; unit tests.

Not deployed: SovSh Rev 4 replacement console; systemd fleet (Termux is not a systemd host); bare-metal kernel/UKI/ISO (supplied boot code is only a stub and ISO commands were comments); PXE/WireGuard/nftables (supplied firewall policy is default-drop and unsafe without a complete reviewed ruleset); commercial trial licensing (the supplied HMAC key is the public project seal, not a secret).

Phoenix audit is not a substitute for the canonical SHA-256 chain-v2 verifier. Simulator PASS means only that encoded software checks passed under assumptions. It does not establish measured fluid, thermal, field, spectral, hardware, token, or PoTel behavior.

Run: python -m unittest -v; python remaining_subsystems.py --ast-selftest; python remaining_subsystems.py --sim
