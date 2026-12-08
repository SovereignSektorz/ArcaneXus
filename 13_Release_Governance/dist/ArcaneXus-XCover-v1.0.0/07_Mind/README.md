# ArcaneXus Mind Primitives

Status: SCAFFOLDED_OR_SIMULATED. This module is additive and is not yet wired into
the MorningStar operator loop.

- mind_core.py: bounded salience, semantic pruning, Brier calibration, drive E,
  dream promotion gate, and identity/fork detection.
- tests: deterministic unit tests.
- The canonical ledger remains owned by 05_Runtime/arcanexus.py; this module
  never appends to it and never executes tools.
- Identity initialization is explicit and refuses to overwrite an existing
  lineage record. Charter or seed changes are detected as a fork.
- Operational metrics do not establish subjective consciousness.
