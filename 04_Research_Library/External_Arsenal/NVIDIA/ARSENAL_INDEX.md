# ArcaneXus External Arsenal: NVIDIA Skills

Catalog: https://github.com/NVIDIA/skills  
Catalog branch: main; commit observed: 15886223ed6cebd69f2970f2a16da03fd0cd5a35  
Collected: 2026-11-18

## Operating rule

This is a curated reference arsenal, not an auto-execution plugin system. NVIDIA skills are instructions, not authority or executable capabilities. ArcaneXus policy, operator approval, sandbox limits, and audit requirements remain controlling.

## Staged references

| Skill | Fit | State |
|---|---|---|
| nemo-relay-instrument-context-isolation | High: isolate MorningStar agent/request context and prevent cross-agent scope leakage | SOURCE FILES STAGED; resource digest matches OMS bundle; signature chain verification pending; NeMo Relay not installed |
| nemo-relay-plugin-observability | High: structured event visibility and trace/export design for auditability | SOURCE FILES STAGED; resource digest matches OMS bundle; signature chain verification pending; NeMo Relay not installed |
| physicsnemo-discover | Research-only: PhysicsNeMo navigation for scientific ML / physical-system surrogate work | CANDIDATE ONLY; not staged or executed |

Each staged NeMo skill directory contains NVIDIA's original SKILL.md, skill-card.md, BENCHMARK.md, and skill.oms.sig. The NVIDIA root certificate is stored at nv-agent-root-cert.pem.

## Source and integrity records

### nemo-relay-instrument-context-isolation
- Source: https://github.com/NVIDIA/skills/tree/main/skills/nemo-relay-instrument-context-isolation
- SKILL.md Git blob: a62bcc5e1e00ae6ccda905d366af92586fc58369
- Local SHA-256: 3a6faa4fc1f542fd09c3a6dd42dc90241ebb93b59c7099f2a95aa46ebc5952b4
- OMS bundle resource digest: 3a6faa4fc1f542fd09c3a6dd42dc90241ebb93b59c7099f2a95aa46ebc5952b4 (MATCH)
- Benchmark: PASS; 4 tasks; Tier 1 passed with observations; dated 2026-07-15.
- Fit note: specific to NeMo Relay APIs. Do not apply its API names to MorningStar unless Relay is deliberately adopted.

### nemo-relay-plugin-observability
- Source: https://github.com/NVIDIA/skills/tree/main/skills/nemo-relay-plugin-observability
- SKILL.md Git blob: f92808ae1a1fd0414a70ecac54f19022b7aa1d54
- Local SHA-256: cb1898da2c52d61a1c8ee941284dc5be2128839bacfa0e93343b97c7ecca1f41
- OMS bundle resource digest: cb1898da2c52d61a1c8ee941284dc5be2128839bacfa0e93343b97c7ecca1f41 (MATCH)
- Benchmark: PASS; 20 tasks; Tier 3 PASS; dated 2026-07-30.
- Fit note: use synthetic, non-sensitive payloads first; verify sanitization before production export.

### physicsnemo-discover
- Source: https://github.com/NVIDIA/skills/tree/main/skills/physicsnemo-discover
- SKILL.md Git blob: 5455c5c759d78b33c7a166df7ca2900e96c7a536
- NVIDIA OMS subject SHA-256: c473a677a8b6d9412891e8dfdef3087609ad3f0dc7950a9ac24a6b37fb82e647
- Benchmark: PASS; 4 tasks; Tier 1 and Tier 2 passed with observations; dated 2026-05-29.
- Security note: its workflow instructs a shallow clone of NVIDIA/physicsnemo into a temp directory. Do not run on XCover. Consider only on Debian host after it reconnects and resource limits are checked.

## Hardware fit

- XCover Pro: no NVIDIA GPU/CUDA/Jetson environment verified. Keep text-only references; do not install CUDA, TensorRT, DOCA, or large model runtimes on the phone.
- Dell Debian host: offline/unpaired. GPU model and drivers unverified. NVIDIA acceleration remains NOT VERIFIED.
- No repository was cloned and no external code was executed.

## Trust gate

Both staged SKILL.md files have local SHA-256 digests matching their corresponding resource digests inside NVIDIA's downloaded OMS bundles. The detached bundles and NVIDIA root certificate are stored beside the files. Full certificate-chain / signature verification has NOT been run on this device. Treat the skills as REVIEW_REQUIRED until that cryptographic verification and a local code review are complete. A catalog benchmark PASS is not a security guarantee.

## Next safe integration sequence

1. Verify the detached signatures and certificate chain with NVIDIA's documented verifier.
2. Review APIs against the exact installed NeMo Relay version, if any.
3. Design ArcaneXus adapters behind the existing policy engine; no direct execution authority.
4. Add tests for scope isolation, event redaction, exporter lifecycle, and audit correlation.
5. Promote only after operator approval and passing local tests.
