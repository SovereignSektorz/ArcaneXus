# MorningStar Defensive Monitoring

Status: **SCAFFOLDED_OR_SIMULATED**. This package records evidence and defensive
proposals. It is not an actuator, security authority, or physical safety system.

## Safety contract

- A live heartbeat is required before arming or using the controller.
- Heartbeat expiry enters the terminal POSTMORTEM -> DEAD teardown path.
- DEAD cannot be revived in the same object. Recovery requires a new instance
  after an independent operator recovery procedure.
- Evidence source IDs are distinct labels, not proof of independent sensors.
- Confidence is a Bayesian-style model score, not a physical truth claim.
- False-positive budget is restored from the verified audit chain across restarts.
- Audit corruption prevents startup.
- All actions are proposals. approve() authorizes a proposal for external
  policy review only; it never executes it.
- Human approval fails closed unless an application supplies an authenticated
  approval_verifier.
- Destructive actions, coercion, credential revocation, wiping, spoofing, and
  physical actuation are not in the action registry.
- Secret deletion at shutdown is prohibited.

## Minimal use

    from defense import Config, MorningStar

    ms = MorningStar(Config(audit_path="morningstar.defense.audit.jsonl"))
    try:
        ms.heartbeat()
        ms.arm()
        ms.anomaly("network.ids", weight=0.8)
        ms.anomaly("host.audit", weight=0.9)
        print(ms.snapshot())
        proposal = ms.act("close_egress")
        print(proposal)  # PENDING_HUMAN_REVIEW; executes=False
    finally:
        ms.close()

For a human-reviewed proposal, configure approval_verifier with the
application's authenticated identity provider. The verifier receives the
credential, immutable action metadata, and one-time proposal nonce. Do not
replace it with a boolean flag, hard-coded token, or model-generated approval.

## Tests

Run from this directory:

    python -m unittest -v

The tests cover heartbeat enforcement, terminal teardown, state progression,
evidence validation, corroboration, false-positive persistence, approval
failure modes, prohibited actions, audit-chain restart, and tamper detection.

## Integration boundary

MorningStar may produce a proposal. The ArcaneXus Reality Kernel and policy
engine must independently evaluate it. Human approval is not a substitute for
policy evaluation, authorization, or execution verification. No actuator
adapter is provided by this package.
