# Termux Installation

Clean install: extract ArcaneXus-XCover-v1.0.0.zip, enter the extracted directory in Termux, run bash install_termux.sh, then ax status and ax diagnose.

The installer requires Python 3 and `python-cryptography` and refuses to replace an existing ~/ArcaneXus directory. Install the dependency first with `pkg install python-cryptography`.

Existing workspace: do not run the clean installer. Back up first and update only intended source files. Preserve 05_Runtime/state.json, 06_Ledger/events.jsonl, and 07_Mind state files. Never replace a production ledger with the empty clean-install ledger.

Requirements: Android 13 or compatible, Termux, Python 3.9+, and the Termux package `python-cryptography` for Ed25519 verification. Tested with Python 3.14.10. No root required.
