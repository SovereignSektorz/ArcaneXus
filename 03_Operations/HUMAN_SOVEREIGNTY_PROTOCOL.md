# ArcaneXus Human Sovereignty Protocol

Status: IMPLEMENTED AS AN ISOLATED POLICY EVALUATOR; NOT DEPLOYED AS AN EXECUTION GATE.

The machine-readable contract is `policy/human_sovereignty.v1.json`.
The evaluator is `tools/human_sovereignty.py`. It classifies requests only.
It never invokes a handler, changes state, writes the ledger, or grants authority.

## Invariants

- Human agency and informed, specific consent.
- Privacy by default; institutional accountability without universal surveillance.
- Least privilege, due process, and contestability.
- Scientific integrity: no claims that speculative physics or biology changes are established.
- Reversible changes require a rollback plan.
- Audit-chain hashes establish integrity linkage, not authorship or truth.

## T0-T7 contract

| Stage | Contract |
|---|---|
| T0 Intent | Record the requested objective |
| T1 Normalize | Validate schema and scope |
| T2 Authenticate | Check identity and consent inputs |
| T3 Simulate | Required before any proposed change; not run by this evaluator |
| T4 Validate | Independent validation; not run by this evaluator |
| T5 Authorize | Blocked until authority is independently verified |
| T6 Execute | Disabled |
| T7 Verify + Commit | Blocked because execution is disabled |

## Safety boundary

Unknown and prohibited actions fail closed. Biological research, cognitive support,
and personal-data use require explicit consent and still stop for human review.
Coercive behavior modification, mass surveillance, non-consensual biological
intervention, suppression of dissent, and unverified physics modification are denied.

A valid review result is not permission to act. No rollback operation is implemented;
the evaluator only requires a rollback plan for reversible changes.

## Verification

```bash
python3 -m unittest 03_Operations.tests.test_human_sovereignty -v
python3 -m unittest 03_Operations.tests.test_ax_policy 05_Runtime.test_familiar_engine -v
python3 -m py_compile 03_Operations/tools/human_sovereignty.py
```
