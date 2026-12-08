# Level 1 Prime Node Execution Report — 2026-12-06

## Result
**PARTIAL — Level 1 is not closed.** The XCover is online, the audit CI and local audit tests pass, Ollama exposes its local API and eight models, and the Google Drive rclone remote is authenticated. Production authority, the six HACK GODz gates, first inference, exact APK installation/launch, and mesh activation remain unverified or blocked.

## Live XCover evidence
- Device: Samsung SM-G715U1, Android 13, ARM64; Python 3.14.10.
- Internal storage after targeted cache cleanup: 4.0 GB free of 52 GB (93% used).
- SD volume: /storage/6E2C-45C2; 116 GB total, 63 GB used, 54 GB available (54%).
- Available RAM at final check: 688,728 kB; free swap: 2,200,680 kB.
- ax status: master spec PRESENT; Authority UNVERIFIED; Policy REVIEW; Write gate LOCKED_REVIEW_REQUIRED; Execution DISABLED.
- ax verify: STRUCTURE_PRESENT; explicit authority validation still required.

## Audit CI and tests
- GitHub commit: 016139ee22228c87e4e9d6ba7eda526aeb1921db.
- GitHub Actions run 47684205312, workflow arx_audit CI: completed SUCCESS.
- CI job compiled arx_audit and passed all 4 unit tests.
- Local py_compile: PASS.
- Local unittest discovery: 4/4 PASS.
- Local arx_audit collect completed with exit 0; no state transitions were applied (applied=[]).
- Read-only collector still reports storage threshold FAIL (92.6% at collection time), APK artifact identity FAIL, and APK identity values UNKNOWN. The downloaded APK is not byte-identical to the installed package.

## HACK GODz and Prime Node
- The December 4 HACK GODz manifest contains 15 staged items; all 15 staged files match their recorded SHA-256 hashes.
- The corresponding 15 planned runtime destinations are all absent. The plan log explicitly says runtime untouched.
- GATE.profile remains DEFAULT=OFFLINE, AUTHORITY=NONE, EXECUTION_CAPABILITY=false, POLICY=REVIEW.
- No verified six-gate closure or Prime Node promotion record was found in the searched operational/runtime/governance paths.
- No promotion or authority override was attempted.

## Ollama
- Local API endpoint 127.0.0.1:11434 responds to /api/tags.
- Eight models listed: six anx council models, morningstar:latest, morningstar-legacy:latest.
- No model is currently loaded according to ollama ps.
- Two bounded CLI inference attempts produced no response; the first timed out after 45 seconds, and the second was stopped after no model load was observed. **First inference is NOT VERIFIED.**
- Inference was not forced further on this low-memory device.

## APK
- Downloaded artifact: /sdcard/Download/ArcaneXus-AI-Hub-debug.apk; size 8,848,783 bytes; SHA-256 ee2659f6767e39e6db3ae7e8a3fbaa49ecd208a2f9b82d7172bfd2e35fce8e7a.
- Build config identifies applicationId com.arcanexus.devadmin, versionCode 3, versionName 3.0-MORNINGSTAR.
- An installed com.arcanexus.devadmin versionCode 3 exists, but installed base.apk SHA-256 is 211a6828da780bad3761988823ce1e88261779acd06b768b7e74fd4d6137304f. It is not byte-identical to the downloaded artifact.
- Downloaded and installed APK signing certificate SHA-256 digests match: c442f7ae70b9cb396cda4476ea1d3c4ec98df0a60b421eaab0f115db65986ef5.
- pm install -r could not read the APK from shared storage. termux-open accepted a package-installer handoff, but the installed package hash remained unchanged. Exact artifact installation and launch are NOT VERIFIED.

## Drive, rclone, and mesh
- rclone remote gdrive: is configured and authenticated; rclone about completed successfully: 400 GiB total, 20.228 GiB used, 367.999 GiB free, 11.773 GiB other, 2 KiB trashed.
- rclone emitted a notice that the shared Google Drive client ID is being retired during 2026; configure a user-owned client ID before relying on long-term continuity.
- WireGuard interface inspection returned Permission denied. No usable local WireGuard config directory was found. Tailscale is not installed.
- No listeners were observed via ss on ports 1121, 1124, 1125, 1127, 1128, or 1131. The Ollama HTTP API on 11434 is reachable.
- Mesh activation and peer connectivity are NOT VERIFIED.

## SD vault reconciliation
- SD vault: 332 files, approximately 51 MB.
- No identical SHA-256 content matches were found between the SD vault and the internal ArcaneXus tree.
- Treat the SD vault as a separate archive, not as a verified duplicate or complete backup.

## Storage cleanup performed
- Confirmed no Gradle daemon was running.
- Removed only the regenerable Gradle 8.9 transforms cache (367 MB).
- Retained Gradle dependency artifacts, npm/Desktop Commander package caches, project source, models, APKs, ledgers, wallet data, and user documents.
- Internal free space increased from approximately 3.7 GB to 4.0 GB. No source or user files were deleted.

## Remaining blockers
1. Internal storage remains at 93% used; the target threshold is not met.
2. The six HACK GODz gates remain unclosed; authority is NONE and execution remains disabled.
3. Prime Node promotion is not authorized or verified.
4. Ollama model inference did not complete.
5. The exact downloaded APK is not installed/launched; Android installer handoff requires on-device confirmation.
6. WireGuard/mesh ports and peer connectivity remain unconfigured or unverified.
7. The 15 staged HACK GODz files remain at their staging locations; their planned runtime destinations are missing.

## Change control
No Git staging, commit, push, reset, cleanup of source files, wallet access, bounty comments, transfers, signing, authority override, or destructive synchronization was performed.
