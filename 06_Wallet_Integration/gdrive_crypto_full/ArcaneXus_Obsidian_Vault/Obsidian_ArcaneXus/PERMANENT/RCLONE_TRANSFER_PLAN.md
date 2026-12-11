# ArcaneXus rclone Transfer Plan

Status: STAGED LOCALLY; REMOTE NOT CONFIGURED ON XCover; NO CLOUD TRANSFER COMPLETED.

## Source

`/storage/emulated/0/ArcaneXus/PERMANENT`

Contents:
- `ARCANEXUS_CANONICAL_SYSTEM.md`
- `MODEL_REGISTRY.md`
- `BACKUP_2026-12-03/` with original source documents, final registry, canonical record, and SHA-256 manifest.

## Intended destination

`gdrive:ArcaneXus/PERMANENT`

This destination is a proposed scoped folder only. Confirm the remote and inspect existing destination contents before writing.

## Safe transfer sequence

1. Confirm `rclone listremotes` includes `gdrive:`.
2. Inspect destination: `rclone lsf gdrive:ArcaneXus/PERMANENT --recursive`.
3. Dry run only: `rclone copy /storage/emulated/0/ArcaneXus/PERMANENT gdrive:ArcaneXus/PERMANENT --checksum --dry-run --create-empty-src-dirs`.
4. Review every planned create/overwrite. Do not overwrite unrelated or conflicting files without review.
5. Execute the same scoped `rclone copy` without `--dry-run` only after review.
6. Verify: `rclone check /storage/emulated/0/ArcaneXus/PERMANENT gdrive:ArcaneXus/PERMANENT --checksum`.

Do not use `rclone sync`, `--delete`, or broad Drive-root operations. Do not copy or print the rclone credential file. The Dell's previously configured remote must be accessed on the Dell itself, or the XCover must be authorized through a separate OAuth setup.
