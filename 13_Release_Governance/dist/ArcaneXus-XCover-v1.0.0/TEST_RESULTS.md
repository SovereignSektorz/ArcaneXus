# XCover v1.0.0 Test Evidence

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
