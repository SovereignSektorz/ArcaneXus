# ArcaneXus Unified Reality Specification
**Document ID:** SPEC-ANX-MAX-001  
**Revision:** 1.0.0  
**Compiled:** 2026-11-16  
**Authority convention:** SOV-MS-001 / 1121 ROOT (semantic identity; not Unix uid 0)  
**Principle:** 00777 — One State, Many Forms, One Identity  
**OMNISCOPE:** Intent = Thought = Action = Reality = Ledger = Memory = 1

> Provenance: compiled from the ArcaneXus MAX architecture supplied by the project owner in this conversation and reconciled against the live XCover repository on 2026-11-16. This is a newly consolidated local specification, not a recovered copy of an older missing file. Historical names and artifacts are retained as lineage. Presence in this document does not prove implementation or deployment.

## 1. Canonical identity
ArcaneXus is the whole unified system. Older competing OS names are historical provenance, not current top-level identities.

| Component | Canonical role |
|---|---|
| ArcaneXus | Unified operating system and system identity |
| OMNISCOPE / 00777 | One-state doctrine |
| anx_kernel | Intended substrate/kernel architecture |
| MorningStar | Internal reasoning, council and governance layer |
| SovSh | Administrative/operator shell |
| SovScript | Declarative/execution language family |
| Theta / ThetaScript | Invariant and symbolic representation layer |
| Loom Weaver | Unified context, knowledge, memory and state abstraction |
| Familiar / AetherLynx | Bounded capability-bearing agent abstraction |
| anx | Unified operator entry point |
| 1121 ROOT | Semantic authority coordinate, never a Unix privilege grant |

Semantic root is not operating-system root. Account identity, a seal string, a model response, a council vote, or SSH access cannot independently authorize host execution.

## 2. System boundaries and invariants
- AI proposes; ArcaneXus evaluates; only a separately authorized bounded capability may execute.
- AI consensus is not authorization.
- Simulation success is not physical truth.
- Model output is not sensor observation.
- Network transport is not identity or authority.
- Software test success does not validate physical research claims.
- Rootless XCover operation is preserved.
- Default authority is UNVERIFIED; policy is REVIEW; write gate is LOCKED_REVIEW_REQUIRED; execution is DISABLED.
- No network listener, remote executor, token issuance, wallet transfer, or physical actuator is enabled by this specification.

## 3. Architectural tiers
1. Cognitive/governance: MorningStar, six-role council, Loom Weaver.
2. Creation/language: Theta, language lineage, SovScript, OneStack representation.
3. Logic/control: T0–T7, policy, telemetry, economy, evidence and governance.
4. Foundation: Debian/Android substrate, storage, IPC, transport and device interfaces.

These tiers are conceptual dependency layers. They are not a claim that every tier is installed on every node.

## 4. MorningStar
The canonical six roles are Executive, Explorer, Validator, Economist, Orchestrator and Chronicle. MorningStar is internal to ArcaneXus and has no independent authority. Current XCover implementation is MS-002 null adapter: proposal/review receipts only, no model inference and no execution capability. Earlier eight-node council/interface experiments remain historical provenance. No claim of machine consciousness is made.

Governance sequence: THINK → APPROVE → EXECUTE → AUDIT. Approval must be explicit, scoped, authenticated, time-bounded and capability-specific before any future executor is enabled.

## 5. Loom Weaver
Loom Weaver is the unified context/knowledge abstraction over identity, memory, context, runtime state, languages, source artifacts, MorningStar, ledger, assets, research and device projections. It is not a separate OS, daemon or authority root. A future implementation must preserve provenance, source identity, versioning and conflict resolution.

## 6. Language and operator fabric
Canonical language family:
- Theta / ThetaScript: invariant and symbolic/meta layer.
- Phoenix Script: transformation/rebirth lineage.
- Squid Script: intermediary routing/extension lineage.
- Dragon Script: guarding/binding meta-glyph lineage.
- Unicorn Script: decoded-language/representation lineage.
- Mermaid Script: decoded-language/representation lineage.
- SovScript: convergent declarative/execution grammar.
- ArcaneXus.OneStack: deterministic binary/VM representation experiment.
- SovSh: operator shell, not a language.
- anx: unified dispatcher/entry point.

Do not invent undocumented grammars. Existing source artifacts must be found and inspected before language syntax is declared canonical. Historical transformation chain: physical/digital input → geometric state vectors/tokenized opcodes → symbol primitives → binary representation. This is a design lineage, not a proven physical conversion mechanism.

### OneStack opcode lineage
Known historical opcode names and values:
NOOP 0x00; PUSH 0x01; ADD 0x02; MUL 0x03; READ 0x04; STORE 0x05; COMMIT 0x06; LOOP 0x07; HALT 0x08; JUMP 0x09; VERIFY 0x0A.
An 88-byte payload model is historical compiler lineage only. It is not assumed to be installed or the sole runtime representation.

## 7. T0–T7 transaction model
The MAX working interpretation is:
- T0: capture intent.
- T1: normalize input and apply policy.
- T2: validate Theta/invariant constraints.
- T3: evaluate configured stability gate (Δλ ≤ 0.08 is a project-configured threshold, not a universal physical constant).
- T4: mutate an isolated scratchpad/candidate only.
- T5: validate candidate and required evidence.
- T6: persist a durable evidence record through the existing canonical ledger writer.
- T7: commit approved shared state only after all gates and authorization succeed.

The current XCover runtime does not implement this complete transaction engine. The existing read-only command registry and proposal workflow remain the active safe boundary.

## 8. One-state runtime and data
Intended components include /dev/shm/anx_shm, context CAS, local API socket /run/arcanexus/api.sock, state database, vault, backup/provenance and append-only evidence ledger. These are target architecture unless verified on a specific host.

**Current XCover ledger authority:** 06_Ledger/chain.py, SHA-256 chain-v2 JSONL, with file locking and fsync. It is the only canonical writer in the current repository. Do not add a parallel C/Merkle writer or silently change ledger format. Any future Merkle structure must be a separately specified, tested migration with backward verification.

## 9. Policy, identity and evidence
Evidence states: PROPOSED, DESIGNED, IMPLEMENTED, TESTED, VERIFIED, ACTIVE, BLOCKED, HISTORICAL, EXPERIMENTAL, SUPERSEDED. State transitions require evidence; diagrams do not create PASS. Every report must distinguish source-reported claims from locally observed results.

The semantic identity SOV-MS-001 / 1121 ROOT and historical seal 1121110710060318 are identifiers, not cryptographic authentication. Production identity requires independently provisioned keys, signed challenges, revocation and audit.

## 10. Familiar / AetherLynx
Familiar is the intended bounded capability execution abstraction. AetherLynx is a named Familiar lineage with Recon, Scan and Shield concepts, training/XP/trust/memory model. Current XCover has no live Familiar executor. These abilities are not enabled host privileges.

## 11. Device lattice and network
Intended nodes: Dell XPS 8700 on Debian 13 Trixie; Samsung XCover Pro on rootless Android/Termux; other Android, Apple/macOS, iOS, browser/WASM and future devices. iOS is a console/projection, not the persistent executor. One state is a logical architecture; synchronization, conflict handling and offline operation must be implemented and verified.

Intended transport includes WireGuard wg-matrix0, Dell 10.11.21.1/24, XCover 10.11.21.2/24, UDP 51820, SSH and local transport adapters. Current XCover has no verified mesh connection; Dell is offline/unpaired in the latest session. Never expose unauthenticated APIs on 0.0.0.0; future APIs must bind to loopback or authenticated mesh interfaces and enforce signed requests, replay protection and capability policy.

## 12. Applications and social layer
Planned projections include ArcaneXusPersonal, ArcaneXusDesktop, ArcaneXusKayla, OmniNexus Studio, Social Hub, Identity Service, unified web UI, Android APKs, Apple/macOS and WASM. These are application targets, not verified current deployments. Coven-scoped profiles, trusted connections, posts, groups and messaging remain application design until their implementations and security tests are present.

## 13. Economy and assets
TKZ (TriKoinz) is the public/chain crypto concept. SOV (SovCoin) is the internal accounting layer. PoTel (Proof of Telemetry) is an evidence receipt, not money. Wallet, bounty and revenue components remain gated until core integrity, identity, policy and integration blockers are resolved. No token issuance or payout is authorized by this spec.

## 14. Research and physical models
Research lineage includes MWRO, 1121 Hz, four-node resonance matrix, field-boundary excitation E_b, 2600–3600 μT model envelope, toroidal hardware, magnetic clutch, SPARK-003, HP-HVNR, Tesla boundary-layer research and Harmonic Cage H_n. These are design/model/simulation claims unless independently measured with calibrated instruments, repeatable protocols and documented uncertainty. Never label simulated telemetry as sensor evidence.

## 15. Symbolic and historical provenance
Symbolic sequence: Phoenix rises; Dragon guards; Kraken envelops; Fortress seals. Warlock, Night Judge, Forge Warlock, Astral Circle, Golden Alchemist, Border Witch, Hearth Coven, Scrollbinder, Mindseer, Loom Weaver and HACK GODz Partner are symbolic/persona abstractions, not supernatural host privileges.

Historical provenance includes Infinity/Sovereign naming, Apex/Flip, Shadow/Mirror, Primitive Apex/Identity, Fold Governor, sovereign_root.rs, sovereign_dyad_fold_kernel.rs, SCIS boot experiments, ontology/reality-loop models, Yggdrasil transport investigations and earlier council topologies. Preserve these as historical/experimental branches; do not create competing OS roots.

## 16. Repository domains
Preserve existing paths and provenance. Inspect before renaming, moving or duplicating. Existing domains include 00_Void, 01_Systems_Architecture, 02_Development_Environments, 03_EDGE_RUNTIME, 04_Research_Library, 05_Bounty_Recovery, 06_Wallet_Integration, 07_Revenue, 08_Interface_Standard, 09_AI_Stack_Developer_App, 10_Network_Identity_Mac, 11_Practice_Protocol, 12_Unified_Applications, 13_Release_Governance, 14_Full_Build, archive, bin, config, docs, ledger, runtime and logs. The current XCover repository is a smaller verified subset; do not fabricate missing directories as deployed systems.

## 17. Practice protocol
Inspect → verify → smallest useful change → tests → evidence → cleanup/rollback. Preserve backups before source edits. Do not rebuild what exists. Do not change the ledger format or append audit events for documentation-only work.

## 18. Current XCover evidence snapshot
Observed repository includes:
- 05_Runtime/arcanexus.py, operator_runtime.py, command_registry.py, state and tests.
- 06_Ledger/chain.py, events.jsonl and tests.
- 02_Development_Environments/MorningStar/morningstar_seed.py, seed metadata, covenant, scope, gate profile and tests.
- 07_Mind/mind_core.py, procedural/semantic/self/dream state and tests.
- 01_Systems_Architecture/IMPLEMENTATION_STATUS.md and XCover/Dell tutorial.

Prior recorded test evidence: runtime+registry 19/19; MorningStar 20/20; ledger 5/5; mind 13/13; total 57/57. These are prior recorded results and must be rerun after changes before being called current.

Not verified on XCover: authoritative source recovery, Dell substrate/pairing, WireGuard mesh, local inference, six-agent inference council, Reality Kernel, Familiar executor, /dev/shm/anx_shm, UDS, API services, APK, sensor bus, physical telemetry, wallet/token operations, social applications, ISO builder and production identity provisioning.

## 19. Completion rule
This specification establishes architecture and constraints. It does not grant authority, enable execution, validate physical claims, or mark unbuilt components active. The live repository, tests, runtime checks and external physical evidence determine implementation status.
