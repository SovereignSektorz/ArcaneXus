# ArcaneXus Sovereign Hive — Architecture Directive
**Date:** 2026-11-18  
**Status:** DESIGN BASELINE — NOT YET IMPLEMENTED  
**Authority:** Human Root Authority remains external to every model and agent.

## 1. Mission
Build one local-first sovereign AI hive that coordinates specialist agents, multiple local and optional external model backends, and a discoverable registry of available tools. The Hive is an orchestration system, not a claim of machine consciousness and not a new root authority.

The system should be maximally capable in analysis, research, coding, simulation, synthesis, and operator assistance. Models may examine controversial or sensitive subjects and return candid analysis within applicable law and platform constraints. "Uncensored" means no artificial requirement that agents agree with a preferred narrative; it does not mean bypassing safety controls, enabling abuse, or granting arbitrary execution.

## 2. Non-negotiable sovereignty model
- Human Root Authority is non-delegable.
- AI consensus is never authorization.
- Model output is untrusted proposal data, not sensor evidence.
- Simulation is not physical validation.
- No model receives ambient shell, filesystem-write, credential, network-administration, or actuator access.
- Tool use is capability-based, least-privilege, logged, scoped, time-bounded, and revocable.
- Read-only tools may run within declared scope. Mutations require policy evaluation and explicit approval where risk warrants it. Destructive, coercive, violent, credential-theft, stealth, and unauthorized-access actions are denied.
- A dead-man/kill-switch state halts new work and cancels active jobs where supported.
- Offline/local operation is the default. External providers are optional adapters, never required authorities.

## 3. Hive topology
One coordinator routes work to specialist agents. Agents are independent proposal producers; none can grant another authority.

### Core council
1. Executive — decomposes the operator's objective into bounded work packages.
2. Explorer — searches local sources, connected knowledge bases, and approved web sources.
3. Validator — checks claims, provenance, assumptions, tests, and contradictions.
4. Economist — evaluates resource use, cost, latency, and trade-offs.
5. Orchestrator — schedules agents and routes model/backend calls.
6. Chronicle — records decisions, provenance, tool receipts, and state transitions.

### Specialist pool (spawned only when needed)
- Architect / systems engineer
- Software engineer / code reviewer
- Security analyst / defensive auditor
- Research scientist / evidence reviewer
- Data analyst
- Documentation and release engineer
- Hardware / device diagnostics analyst
- Network and connectivity analyst
- Build and test engineer
- Simulation analyst

Specialists are logical roles, not separate trusted identities. Each role can be backed by a different model, the same model with a distinct task prompt, or a deterministic tool. Agent count is bounded by device memory and job policy.

## 4. Model fabric
A Model Router selects a backend based on task, measured capability, availability, latency, memory, privacy, and cost. Every backend implements the same adapter contract.

### Known phone backends
- llama.cpp runtime is installed on the XCover.
- Qwen3 0.6B Q4_K_M is available for general lightweight text.
- Qwen2.5-Coder 0.5B Instruct Q4_K_M is available for small coding tasks.
- Qwen3 0.6B experimental refusal-suppressed derivative is available; isolate it as untrusted experimental output.
- Phone RAM is limited. Load one model at a time; keep context and thread counts conservative.

### Future/optional backends
- Ollama API
- llama.cpp server/OpenAI-compatible API
- vLLM
- SGLang
- NVIDIA NIM / TensorRT-LLM on supported NVIDIA hardware
- Other OpenAI-compatible or native provider adapters when deliberately configured

Availability must be detected, not assumed. No model name in a plan means that model is installed. No provider credential is copied into prompts, logs, or model artifacts.

## 5. Universal Tool Registry
The Hive should discover and catalog tools from:
- Local ArcaneXus commands and Python modules
- Termux packages and local services
- Connected Desktop Commander devices
- Git and GitHub integrations
- Filesystem and document connectors
- Notion, Coda, Dropbox, SharePoint, and Outlook when connected and authorized
- Research/search providers
- Health connector only for the user's own health-data requests and under its separate privacy rules
- Other explicitly connected plugins or MCP servers

Each tool entry must declare:
- stable tool ID and provider;
- exact input schema and output schema;
- read/write/network/credential/device/physical-action classifications;
- permitted resource scope;
- authentication and connection state;
- timeout, rate, size, and cost limits;
- reversibility and impact rating;
- audit receipt and error semantics;
- enablement state and required approval level.

The registry must distinguish AVAILABLE, CONNECTED, AUTHENTICATED, VERIFIED, and ENABLED. These are not interchangeable. Discovery does not grant access. A tool is never called merely because an agent mentions it.

## 6. Capability and execution pipeline
All tool proposals pass:
T0 INTENT → T1 NORMALIZE → T2 AUTHENTICATE → T3 SIMULATE → T4 VALIDATE → T5 AUTHORIZE → T6 EXECUTE → T7 VERIFY + COMMIT.

- Model proposes a typed action.
- Registry validates the exact tool and arguments.
- Policy engine evaluates scope, risk, provenance, and user approval.
- Execution broker obtains a narrow just-in-time capability.
- Tool adapter executes only the approved operation.
- Verifier checks actual postconditions.
- Chronicle records a receipt and result.
- Failed verification does not become success; uncertain outcomes enter REVIEW.

Read-only inspection can be automated within a user-approved scope. External writes, publishing, purchases, deletion, account changes, device control, and physical actions require explicit action-specific approval. No standing "approve everything" grant.

## 7. Model and agent independence
- Agents may disagree; dissent and uncertainty are preserved.
- Validator can reject an Executive or Orchestrator conclusion.
- Chronicle records the model/backend used and relevant prompt/version hashes, not hidden private chain-of-thought.
- The system stores concise rationales, evidence, tool calls, and outcomes.
- Majority vote is advisory only.
- One model cannot rewrite the policy engine, its own tool allowlist, or the authority registry.

## 8. Deployment tiers
### Tier A — XCover edge node
Offline-first, rootless, low-memory. Run one compact model at a time; perform command, device, ledger, and local document tasks. No always-on inference service by default.

### Tier B — Dell compute node
Preferred location for larger local models, concurrent agents, indexing, builds, and GPU acceleration. NVIDIA features are enabled only after the actual GPU and driver stack are inventoried.

### Tier C — optional external providers
Used only when explicitly configured and approved. Data minimization and provider-specific privacy controls apply. The Hive remains functional when all external providers are unavailable.

## 9. Implementation sequence
1. Inventory all existing ArcaneXus commands, connectors, runtimes, model files, and registered devices.
2. Define a versioned Hive manifest and tool-registry schema.
3. Implement read-only discovery adapters and provider health checks.
4. Implement the model adapter contract and llama.cpp phone adapter.
5. Implement the council scheduler with bounded concurrency and memory-aware routing.
6. Add typed tool proposals and policy checks; do not expose arbitrary shell to models.
7. Add approval broker, short-lived capability grants, kill switch, and audit receipts.
8. Add Dell/NVIDIA backend only after host/GPU verification.
9. Run unit, integration, fault-injection, and policy-bypass tests.
10. Promote each component only with evidence and a release manifest.

## 10. Acceptance criteria
- Every known tool is cataloged with exact provider and connection state.
- Every model is labeled by backend, version, file hash or provider ID, and verified capabilities.
- The council can delegate, compare, challenge, and synthesize bounded proposals.
- A model cannot self-authorize, expand its own scope, or invoke an unregistered tool.
- Read-only actions are auditable; mutations require explicit, scoped approval.
- Offline mode works without cloud providers.
- Kill switch, timeouts, malformed outputs, tool failures, and contradictory evidence fail safely.
- Tests demonstrate both allowed workflows and denied boundary violations.

## 11. Current verified starting point
- XCover: Android 13, ARM64, rootless Termux.
- Local llama.cpp runtime and three checksum-verified GGUF files are present.
- Existing MorningStar seed lists the six core council roles but its model adapter remains NULL.
- Existing Familiar registry contains three read-only command definitions; its proposal evaluator does not provide arbitrary shell execution.
- MorningStar seed and defense test suites previously passed 39/39 on this device.
- Dell endpoint is not currently verified as connected; GPU inventory remains pending.
- NVIDIA skill catalog was discovered; no NVIDIA skill was installed.
- This document is a design baseline, not proof that the Hive, model router, full tool registry, or agent scheduler has been implemented.

## Final boundary
**Sovereignty is control over authority, provenance, scope, and execution—not the absence of constraints.** The Hive should be broad in intelligence and tool coverage, explicit in permissions, and incapable of granting itself power.
