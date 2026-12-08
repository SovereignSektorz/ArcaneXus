# ArcaneXus Release Preflight — 2026-11-18

## Classification

**SCAFFOLDED_OR_SIMULATED — NOT RELEASED TO USB**

The connected Samsung Galaxy XCover Pro (Termux, Android 13) was reachable during this audit. The source tree remains at `~/ArcaneXus`. The requested USB volume UUID `8F4D-27EB` is visible to Android's mount namespace but inaccessible to the Termux app identity:

- `/mnt/media_rw/8F4D-27EB`: Permission denied
- `/storage/8F4D-27EB`: not exposed to Termux

No SD-card or internal-storage substitution was made.

## Source inventory

- Source root: `~/ArcaneXus`
- Files inventoried for payload manifest: **225**
- Total inventoried bytes: **1,230,131,895**
- Approximate size: **1.23 GB**
- Inventory excludes generated `__pycache__`, `.pytest_cache`, and `.git` directories.
- Manifest: `SHA256_MANIFEST.json`

The repository also contains existing release distribution snapshots under `13_Release_Governance/dist`; these were retained and included in the inventory rather than silently removed.

## Verification

- Python compileall: **PASS**
- MorningStar MS-002 seed tests: **20 PASS**
- MorningStar defense tests: **19 PASS**
- MobileThrone tests: **23 PASS**
- OneStack tests: **48 PASS**
- RemainingSubsystems tests: **7 PASS**
- Operations tests: **7 PASS**
- Runtime tests: **27 PASS**
- Ledger tests: **9 PASS**
- Mind tests: **18 PASS**

**Total: 178 tests passed across 9 suites.**

Test suites were invoked with their required package paths/PYTHONPATH. A first broad unittest discovery attempt did not discover root-level suites correctly; a subsequent path-corrected run executed the suites individually. The defense suite was also independently rerun and passed.

## Security and authority boundary

- MorningStar defense controller: monitoring/proposal only.
- Human approval: verifier hook required; proposal approval does not execute an action.
- Destructive actions and autonomous coercion: denied.
- Familiar execution: remains disabled in tested runtime boundaries.
- MS-002 adapter: NULL; no model inference or execution capability.
- No cryptographic root identity was established by this preflight.
- No physical sensor or hardware actuation validation was performed.

## Outstanding release blockers

1. Obtain a persistent Android Storage Access Framework folder grant for USB `8F4D-27EB`, or use a host-side method that exposes the USB volume to a trusted file-copy process.
2. Copy the complete 1.23 GB inventoried payload to `USB:/ArcaneXus/`.
3. Recompute hashes on the USB and compare every file to the source manifest.
4. Apply and verify the release development-lock policy. FAT/exFAT permission semantics do not provide robust Unix-style immutability; do not claim hardware write protection.
5. Perform final release review and sign-off.

## Integrity statement

This report records the preflight evidence only. It does not claim that the USB copy exists, that the USB is write-protected, or that the system is production-authorized.
