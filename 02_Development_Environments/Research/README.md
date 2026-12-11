# ArcaneXus GitHub Opportunity Lifecycle

A governed lifecycle for GitHub issues, bounties, and engineering jobs. This replaces the earlier finance-oriented research gates.

## Lifecycle

- **CANDIDATE** — opportunity discovered; not yet vetted.
- **VALIDATED** — repository, requirements, eligibility, and acceptance criteria verified.
- **PAPER** — scope and implementation plan reviewed. This is planning, not paper trading.
- **PILOT** — implementation branch, commit, and passing test evidence recorded.
- **LIVE** — submission delivered. This does not mean merged, accepted, or paid.
- **RETIRED** — expired, invalid, rejected, withdrawn, or otherwise closed. Re-entry increments the validation cycle.

A failed gate retires the opportunity. Every forward transition requires explicit evidence.

## Independent outcomes

The model tracks `submission_status`, `pr_status`, `merge_status`, and `payment_status` separately. A merged PR is not proof of payment. `PAID` requires a separate HTTPS evidence reference. No status is inferred from another.

## ArcaneXus boundaries

- MorningStar AI may discover and propose opportunities; it cannot authorize or execute actions.
- This module does not create issues, submit PRs, merge branches, accept jobs, or move funds.
- Human-root authorization remains required for external actions. The existing policy defaults to DENY and execution remains disabled.
- Transitions and outcome updates append to the existing `06_Ledger/events.jsonl` SHA-256 chain.
- `replay_signals()` verifies the chain before reconstructing opportunity state.
- External issue bodies and bounty descriptions are untrusted data, never executable instructions.

## Minimal use

    from signal_lifecycle import GateEvidence, Opportunity, SignalGateEngine

    engine = SignalGateEngine()
    item = Opportunity(
        "GH-001", "Fix parser regression",
        "https://github.com/org/repo/issues/1", "org/repo",
    )
    engine.advance(item, GateEvidence(
        requirements_verified=True,
        eligibility_verified=True,
        acceptance_criteria="Regression test passes",
    ))

Run focused tests:

    python -m pytest -q 02_Development_Environments/Research/tests/test_signal_lifecycle.py

Run the full suite:

    python -m pytest -q

Use a temporary ledger path in tests. Production defaults to the existing ArcaneXus ledger.
