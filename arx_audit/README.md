# ArcaneXus deterministic audit

Python standard-library implementation for Termux. Collectors receive config only; they do not receive a database handle. Collection is read-only. SQLite persistence is isolated in db.py.

Run from the ArcaneXus root:

    python -m arx_audit init
    python -m arx_audit collect --dry-run
    python -m arx_audit collect
    python -m arx_audit state
    python -m arx_audit changes

APK file hashing is informational and intentionally reports unknown; installed package metadata is a separate check and does not prove byte-for-byte APK identity. No command stages Git files, modifies .gitignore, launches the app, or deletes data.
