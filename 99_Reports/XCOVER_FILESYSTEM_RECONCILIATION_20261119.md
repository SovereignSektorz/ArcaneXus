# XCover Filesystem Reconciliation — 2026-11-19

**Device:** Samsung SM-G715U1, Android 13, rootless Termux  
**Workspace:** ~/ArcaneXus  
**Method:** Read-only inventory and checksum verification; one status-document append after backup. No source files deleted or overwritten. Google Drive untouched.

## Current live state

- Device online through Remote Desktop Commander.
- Storage: 52 GB total, 22 GB used, 30 GB available.
- Python 3.14.10; Git 2.56.1; rclone 1.76.0; ADB 37.0.0p1-3; SSH client installed.
- `ax status`: Authority UNVERIFIED; Policy REVIEW; write gate LOCKED_REVIEW_REQUIRED; Execution DISABLED; Dell SSH CONFIGURED.
- `ax diagnose`: 8 PASS checks.
- `ax verify`: STRUCTURE_PRESENT; this is not authority validation.
- `00_Void/UNIFIED_REALITY_SPEC.md` exists (141 lines). It is a consolidated local specification, not a recovered original.
- Dell device `VoidSpace` was offline during this scan; Dell filesystem and live SSH reachability were not verified.
- rclone remote name `gdrive:` exists. OAuth remains unresolved; no Drive operation was attempted.

## Implementation status reconciliation

The existing status file contains older statements that the master specification was absent and Dell SSH was not configured. A later section in that same file already supersedes the missing-spec statement. Current live `ax status` reports Dell SSH CONFIGURED. Configuration presence does not prove that the Dell is online or reachable.

Current correction: master spec PRESENT; Dell SSH CONFIGURED locally, remote connection UNVERIFIED because VoidSpace is offline. Historical observations remain historical and were not erased.

## Model checksums

`08_Models/SHA256SUMS` verified with `sha256sum -c`:

- general/Qwen3-0.6B.Q4_K_M.gguf — OK
- code/qwen2.5-coder-0.5b-instruct-q4_k_m.gguf — OK
- experimental/Qwen3-0.6B-Uncensored-Q3_K_M.gguf — OK

## XCover release bundles

Both archive sidecars and all files in both internal manifests verified successfully.

| Bundle | SHA-256 |
|---|---|
| ArcaneXus-XCover-v1.0.0.zip | 203a8a394f2f52fd43f932cf86fe66bc09611a27fd3eaa9035bf80da3512b7bd |
| ArcaneXus-XCover-v1.0.1.zip | c40daa6ea325c2ecfb1be71ab7ec358da87d7c58f1c6b7857c531cf9fcd1874e |

## Shared-storage download inventory

Source: `/storage/emulated/0/Download`. `~/storage/downloads` contained no matching files. Sizes and SHA-256 values:

| File | Bytes | SHA-256 |
|---|---:|---|
| ArcaneXus Complete Full-Stack Graphics Code Generator.py | 30,086 | 5cfe3ed44799891a7b234b880344bc9caf09b7443530b5a3e539a7edd7c3739a |
| ArcaneXus Complete Full-Stack Graphics Code Generator (1).py | 36,856 | 901ab5ddda4d67a9da856b5ae48fae041187e9b67852f821098e51837b70d838 |
| ArcaneXus_Complete_v1_Consolidation_and_Unblock_Dossier.pdf | 201,339 | 98e66b05031f7df74bd04434f0fedb7489ba8bfb6d5088b34eb1cccbd89b506a |
| ArcaneXus_Termux_Dell_Home_Kit.zip | 7,598 | dccdb98266a13a193490d5ff836e26ee43aab88c35500287e92c76555804a989 |
| README_ArcaneXus_USB_Release.txt | 1,047 | 2496aeff56241804029d10d1755e1063e34fe53457c300a8ac35d7c9219955ed |
| ArcaneXus_Dell_Everything_Handoff.zip | 1,197,725 | 9a7d9917f6028d30ca8a75e40f9517fea642511b3ff631bb3d359b237e2202a6 |
| ArcaneXus_Dell_Codebook_and_Handoff.pdf | 125,920 | 37de46da09cbc45cdd2e03b204da7141b8336866d65b9f2ded3b246b06fcb6ca |
| ArcaneXus_Dell_Codebook_and_Handoff-1.pdf | 125,920 | 37de46da09cbc45cdd2e03b204da7141b8336866d65b9f2ded3b246b06fcb6ca |
| ArcaneXus_USB_Release_20261118.zip | 1,230,241,462 | 764a29bbe02a8dc27fcf2daa4eac1d67442444783fbc25fc3f21c248edaef090 |
| ArcaneXus_USB_Release_20261118.zip.sha256 | 101 | a89daaa22db63a3f1e68e7d3c82a4325988a7445f57b8abc412a6ca1db6fc132 |
| ArcaneXus_Dell_Everything_Handoff-1.zip | 6,327,984 | 128bf75e95dd2528de52b498b1755369e29d9054adc62894fa2bac9b3f99a147 |
| ArcaneXus_Dell_Codebook_and_Handoff-2.pdf | 248,270 | e99dd45b9dac66a8b81fa96622e89715c764923bbc96d4e0f289da1be5f5fd89 |
| install_arcanexus_sandisk.sh | 4,266 | 518269dcdbbd8bf0af123d1bd689b135d3d7a93312756d15cd23c1636571e038 |
| INSTALL_ARCANEXUS_SANDISK.txt | 1,063 | 9ae55bb056734b8c0397e8a841f68b6cf214e64ec2793b2e66eb79873cd7f30e |
| ArcaneXus_SanDisk_Installer_Kit_20261118.zip | 3,104 | 6fe26ca86251a742ae27a8f62680501ddc63374d578c5feb064f6901924da89c |
| ArcaneXus_SanDisk_Installer_Kit_20261118.zip.sha256 | 111 | f23456e12c49e760b6f9d895aa01b50a43b36f441b9a8cf98da1e0d02512ee6b |

The USB release and SanDisk installer-kit sidecars both verify OK. Two Dell Codebook PDFs are byte-identical (same size and hash); this is a duplicate pair, not deleted. The two Dell Everything Handoff ZIPs have different hashes and are not assumed duplicates.

## Stray directory

Literal path `~/ArcaneXus/{` exists. It contains no entries and occupies one directory block (reported 3.5 KB). It was not removed. Removal is deferred for explicit approval.

## Phantom-touch / ADB status

- `adb devices -l` returned no paired or connected devices.
- Therefore ADB `dumpsys input`, overlay app-op, and accessibility diagnostics were not run.
- No `fix_xcover_phantom_touch.sh` was found in Termux home or shared Downloads.
- No touch settings, overlay permissions, accessibility services, or device configuration were modified.

## Test-discovery note

A root-level `python -m unittest discover -s . -p 'test*.py'` found zero tests because the repository's tests are organized in nested project directories. This command is not evidence that tests passed or failed. Previously recorded test counts remain historical until their specific suites are rerun.

## Safety / mutation record

- Backup created: `01_Systems_Architecture/IMPLEMENTATION_STATUS.md.pre_filesystem_reconcile_20261119.bak`.
- This report created.
- `IMPLEMENTATION_STATUS.md` receives an appended current-state correction only; prior history is preserved.
- No source files, release archives, model files, downloaded files, or the empty stray directory were deleted or altered.
- No Google Drive synchronization or OAuth reconnect was attempted.
- Authority, policy, write gate, and execution state remain unchanged.

## Stage 2 execution attempt — 2026-11-19

- Drive root and `ArcaneXus/sync_hub/` listings both failed: rclone reported `empty token found`. No dry-run or live copy was possible; no source files were copied or overwritten.
- Live SHA-256 verification against `08_Models/SHA256SUMS` passed for all three models:
  - general: `7af3fdf842f87b24672f8a7f1dd50404043f0bfb71093ff91c31d2b49df4631d`
  - code: `5a3b97e03ffaadeefa9aac749669a28b13ac6a30391c96f9633f78af4045b483`
  - experimental: `34d03546d2c9c61e496038d7be48dd591b6a7dbc3b7c5636840cf88e06a2600e`
- `ax diagnose`: 8/8 PASS. `ax models list`: all three models checksum OK.
- Started code-model `llama-server` using `~/.local/bin/ax-models serve code`, PID 12111, bound to `127.0.0.1:1131`. `/health` HTTP 200; unauthenticated `/v1/models` HTTP 401; authenticated `/v1/models` HTTP 200.
- Ports 1124 and 1125 refused loopback connections; no launch implementation was found in searched runtime/operations paths.
- ADB has no paired/connected device. Phantom-touch script not found in scanned paths; mitigation not run.
- `~/ArcaneXus/{` exists and is empty; retained unchanged.
- Backup of implementation status before this addendum: `01_Systems_Architecture/IMPLEMENTATION_STATUS.md.pre_stage2_execution_20261119.bak`.
