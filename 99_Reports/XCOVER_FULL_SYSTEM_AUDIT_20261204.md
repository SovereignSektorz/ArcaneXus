# ArcaneXus XCover — Full System Audit and Architecture

**Audit timestamp:** 2026-12-04 (local session)  
**Scope:** Connected Samsung Galaxy XCover Pro, Termux environment, local ArcaneXus workspace, local services, repository state, Windows network-boot staging.  
**Method:** Read-only inspection and test execution. No configuration, source, ledger, service, or boot changes were made.

## Executive result

The XCover is a functioning rootless development/edge node. The ArcaneXus workspace is present, its registered artifact audit reports 32/32 files present, the canonical ledger verifies, and 199 tests passed across the separately invoked current-workspace suites.

This is **not** a production-authorized ArcaneXus OS, a verified multi-node mesh, or a completed Windows PXE deployment. Authority remains UNVERIFIED, policy REVIEW, write gate LOCKED_REVIEW_REQUIRED, execution DISABLED. Dell reachability and iPhone integration were not verified in this session.

## 1. Device and operating environment

| Item | Observed |
|---|---|
| Device | Samsung SM-G715U1 (XCover Pro) |
| Android | 13 / SDK 33 |
| CPU architecture | ARM64 / aarch64 |
| Kernel | 4.14.113-27176471 |
| Android build | G715U1UESKEXB1, user/release-keys |
| Termux identity | uid 10322, unrooted app context |
| Node.js | 24.22.3 |
| Python | 3.14.10 |
| Installed Termux packages | 347 |
| Desktop Commander | 0.3.5 |
| Ollama | 0.40.19 |

### Verified boot and privilege

- ro.boot.verifiedbootstate = green
- ro.boot.vbmeta.device_state = locked
- ro.boot.flash.locked = 1
- ro.boot.warranty_bit = 0
- ro.boot.selinux = enforcing
- ro.debuggable = 0
- Termux runs as Android application UID 10322.
- The Termux `su` file is the standard Termux wrapper; its script searches known root locations and reports no root program. No usable root binary was found in the inspected standard locations.

**Conclusion:** stock locked boot state and rootless Termux operation are verified by the observed properties. This does not prove that every possible privileged component is absent.

## 2. Resource and storage condition

| Resource | Observed |
|---|---:|
| Internal data volume | 52 GB |
| Used | 47 GB |
| Available | 5.1 GB |
| Utilization | 91% |
| RAM total | 3.5 GiB |
| RAM available | 517 MiB |
| Swap total | 4.0 GiB |
| Swap used | 1.8 GiB |
| ArcaneXus workspace | approximately 2.5 GB |
| Shared Downloads | approximately 12 GB |

**Risk:** high storage utilization and low available RAM constrain model inference, builds, extraction, and additional downloads. Do not delete files until release artifacts, source trees, model files, and the Windows installation source have been reconciled.

The ArcaneXus SD-vault symlink exists, but its target resolves to Termux's app-specific external-files directory on volume 6E2C-45C2, not a verified vault directory at the expected name. The expected `~/ArcaneXus_SD_Vault` path is absent. Removable-storage/vault semantics need separate verification.

## 3. Workspace architecture observed

The live workspace is `~/ArcaneXus` (approximately 2.5 GB). Major directories:

- `00_Void` — consolidated governing specification.
- `01_Systems_Architecture` — architecture registry, implementation status, deployment tutorial.
- `02_Development_Environments` — MorningStar, OneStack, MobileThrone, RemainingSubsystems, IPv6 lab.
- `03_Operations` — operational and policy tooling.
- `04_Research_Library` — knowledge compendium.
- `05_Runtime` — operator runtime, command registry, Familiar boundary, SymbioticFabric scaffold.
- `06_Ledger` — canonical SHA-256 chain-v2 ledger.
- `07_Mind` — mind core and Loom snapshot assembler.
- `07_Recovery`, `07_Revenue` — separate folders sharing the 07 prefix.
- `08_Models` — local model assets and metadata.
- `09_Mirror`, `09_Recovery_Snapshots` — separate folders sharing the 09 prefix.
- `13_Release_Governance` — local release build scripts and v1.0.0/v1.0.1 archives.
- `99_Reports` — audit and release reports.

The duplicate numeric prefixes are not a runtime failure, but they are a taxonomy/maintenance inconsistency.

### Logical control and execution boundary

```mermaid
flowchart TD
  U["Human operator / intent"] --> N["Normalize and validate request"]
  N --> M["MorningStar proposal / council layer"]
  M --> P["Policy and command registry"]
  P --> F["Familiar proposal boundary"]
  F --> S["OneStack compiler"]
  S --> V["Scratch-only VM / simulation"]
  V --> G["T0–T5 validation"]
  G --> A{"Pinned authority + write gate?"}
  A -->|"Absent / invalid"| H["REVIEW_REQUIRED / fail closed"]
  A -->|"Verified, separately provisioned"| C["T6 conditional chain-v2 commit"]
  C --> T["T7 receipt-correlated projection"]
  L[("Canonical SHA-256 chain-v2 ledger")] <--> C
```

**Live interpretation:**

- AI/MorningStar output is a proposal, not authorization.
- The runtime and Familiar surfaces enforce read-only/proposal boundaries.
- OneStack compiles and simulates in bounded scratch memory.
- T6 requires a pinned Ed25519 authority trust root, valid transaction-bound evidence, and an independently configured write-gate provider.
- T7's default target is `/dev/shm/anx_shm`; `/dev/shm` is absent in the inspected Android environment.
- No production write path is currently authorized or enabled.
- SymbioticFabric is explicitly a scaffold/simulation, not an active mesh. It opens no sockets and does not authenticate peers by itself.
- MobileThrone contains scoped engagement and receipt-chain primitives; this audit did not establish a connected second node.

## 4. Runtime and service inventory

Observed active processes/services:

| Service/process | State |
|---|---|
| Ollama `ollama serve` | Running |
| MorningStar CLI | Installed; status command works |
| MorningStar daemon | Not established by this audit |
| SSH daemon | Running under Termux runit |
| SSH agent | Running |
| Desktop Commander remote | Two active process trees observed |
| Python HTTP server | Running, PID 4881 |
| cloudflared runit service | Down |
| tx11 / XFCE services | Down |

Ollama local API version endpoint returned 0.40.19. Installed model tags:

- `morningstar:latest` — approximately 484 MB
- `morningstar-legacy:latest` — approximately 484 MB

The MorningStar CLI reports an Ollama link. No large-model inference benchmark was performed.

Two Desktop Commander remote-agent process trees were visible. The device registry lists one localhost device online and an older localhost registration offline. This may be duplicate agent startup; no process was stopped.

## 5. Desktop Commander security configuration

Observed configuration:

- `allowedDirectories = []`
- `blockedCommands = []`
- `telemetryEnabled = true`
- Default configured shell = Termux Bash
- File read limit = 1,000 lines
- File write limit = 50 lines

**Security finding:** Desktop Commander documents an empty allowedDirectories list as unrestricted filesystem access. With an empty blockedCommands list, no additional command deny-list is configured. This is broad access within the Termux/Android app identity and accessible mounted storage; it does not confer Android root.

The reported system shell metadata identifies Zsh while the active configured default shell is Bash. This is a configuration metadata discrepancy worth reconciling.

## 6. Git and source-control integrity

- Repository: `SovereignSektorz/ArcaneXus`
- Branch: `main`
- HEAD: `88506aa` — “Add guarded XCover convergence and protocol tools”
- Prior commit: `f22e59d` — baseline
- Tracked files: 17
- Working tree: clean
- Remote: GitHub origin configured.

**Critical source-control finding:** the repository `.gitignore` begins with a catch-all ignore rule and selectively allows only `tools/` and `00_Void/`. The currently present runtime, ledger, mind, OneStack, MorningStar, MobileThrone, operations, architecture-status, and release-governance source files are not tracked by Git. They therefore do not appear in the clean working-tree report and are not represented by the current 17-file commit set.

A clean Git status must not be interpreted as a fully version-controlled workspace. This creates a backup, reproducibility, and recovery risk. No Git changes were made.

## 7. Verification results

### Artifact registry

The read-only MAX artifact audit completed:

- Present: 32
- Missing: 0
- Authority: UNVERIFIED
- Policy: REVIEW
- Write gate: LOCKED_REVIEW_REQUIRED
- Execution: DISABLED

### Tests executed in the current workspace

| Suite | Passed |
|---|---:|
| OneStack | 48 |
| SymbioticFabric | 8 |
| Runtime / Registry / Familiar | 27 |
| MorningStar seed | 20 |
| MorningStar defensive controller | 19 |
| MobileThrone | 23 |
| RemainingSubsystems | 7 |
| Operations / Policy | 7 |
| Ledger | 9 |
| Mind / Loom | 18 |
| HP-HVNR / UKC tools | 13 |
| **Total** | **199** |

All 199 tests passed when invoked from their correct package roots. Initial broad discovery attempts for MorningStar, MobileThrone, and Mind produced import errors because those suites require package-specific working directories; the suites were rerun correctly and passed. These are test execution results, not physical-system validation.

### Canonical ledger

Final post-test verification:

- `ok = true`
- Mode: `sha256-chain-v2`
- Record count: 9
- Head: `8e220bb24f6d0fa47177fbc36e3d9ebbdc9c7e85cd1a6efa0fc8628a28d4dfb0`

The ledger remained valid after the test runs. No production ledger append was performed by this audit.

### Existing ArcaneXus CLI

- `ax status`: authority UNVERIFIED; policy REVIEW; write gate locked; execution disabled.
- `ax diagnose`: 8/8 software/environment checks PASS.
- `ax verify`: STRUCTURE_PRESENT only.
- `ax max-audit`: 32/32 registered artifacts present.
- `morningstar status`: command works; Ollama link shown; location not configured for sunrise calculation.

## 8. Windows 11 network-boot staging

Observed staging root:

`/storage/6E2C-45C2/Android/data/com.termux/files/pxe-win11/iso`

Present files include:

- `snponly.efi`
- `wimboot`
- `boot.ipxe`
- `boot/bcd`
- `boot/boot.sdi`
- `sources/boot.wim` — approximately 507 MB
- `sources/install.esd` — approximately 3.91 GB

The Python HTTP server (PID 4881) is serving this directory on `0.0.0.0:8080`. Local loopback HTTP checks returned 200 for the root and `boot.ipxe`.

**Not complete as a network-boot system:**

- The status file explicitly says DHCP/PXE boot-file handoff is not configured on Android or the router.
- No DHCP/TFTP/PXE handoff service was observed in the process inventory.
- The current iPXE script requests `wimboot` and `boot.wim`, but does not explicitly provide the BCD and boot.sdi files present in the staging tree.
- The recorded address `192.168.1.54` is embedded in the status file and iPXE script; this audit could not independently confirm that it is the XCover's current address.
- The status file describes LAN-router DHCP, not a verified USB-tether DHCP/PXE setup.

**Conclusion:** Windows installation files are staged and the HTTP file server responds locally. Network boot handoff and the complete WinPE-to-Setup path remain unverified/incomplete. The HTTP server is bound to all local interfaces and has no authentication; restrict it to the intended private network while it is in use.

## 9. Blockers and priority order

1. **Source preservation:** define an explicit Git allowlist/ignore policy and bring essential local source into version control without overwriting or deleting anything.
2. **Storage headroom:** inventory the largest files and identify safe duplicates before cleanup; retain Windows installation sources and release artifacts.
3. **Desktop Commander scope:** decide whether unrestricted directory access and an empty command blocklist are intentional; review duplicate agent processes.
4. **PXE completion:** confirm current tether/LAN addressing, configure the appropriate DHCP/PXE handoff, correct the iPXE WinPE file set, and test the WinPE-to-Setup path.
5. **Authority provisioning:** independently provision and verify the Ed25519 trust anchor, signed short-lived transaction evidence, and write-gate policy before considering T6.
6. **T7 platform adaptation:** design and test a supported Android projection target rather than assuming `/dev/shm` exists.
7. **Fleet integration:** independently verify Dell reachability, WireGuard, node identity, and iPhone constraints before claiming a multi-node system.
8. **Documentation freshness:** update the implementation status and release readiness documents; their observed modification dates are November 2026 and they do not describe the current December Git/workspace state.

## 10. Final classification

| Area | Classification |
|---|---|
| XCover rootless host | LIVE_VERIFIED |
| Termux / Node / Python | LIVE_VERIFIED |
| ArcaneXus registered artifacts | PRESENT 32/32 |
| Current selected software tests | TESTED 199/199 |
| Canonical ledger | LIVE_VERIFIED |
| MorningStar local CLI / Ollama connection | LIVE_VERIFIED |
| OneStack scratch compiler / VM | TESTED |
| SymbioticFabric | SCAFFOLDED_OR_SIMULATED |
| Production authority | UNVERIFIED |
| T6 production commit | DISABLED |
| T7 shared-state projection on Android | BLOCKED |
| Windows HTTP file staging | LIVE_VERIFIED |
| Windows DHCP/PXE boot handoff | NOT CONFIGURED / UNVERIFIED |
| Dell / multi-node mesh | NOT VERIFIED |
| Physical HP-HVNR / aetheric validation | NOT ESTABLISHED BY SOFTWARE TESTS |

**Audit boundary:** this report covers the connected XCover and its accessible local workspace. It does not certify Dell, iPhone, remote GitHub state, external network routing, or physical experimental hardware.
