#!/usr/bin/env python3
"""One governed path: intent envelope -> capability policy -> OneStack T0-T7.
Fail-closed. Policy pass never authorizes execution by itself."""
from __future__ import annotations
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "02_Development_Environments" / "OneStack"))
from capability_policy import evaluate_policy, PolicyEvaluationError

def run_governed(envelope, source, *, now=None, adapter=None):
    receipt = {"intent_id": envelope.get("intent_id"), "policy": None, "onestack": None,
               "execution": "NOT_PERFORMED", "authorization": "NOT_GRANTED", "status": "DENIED"}
    try:
        policy = evaluate_policy(envelope, now=now)
    except PolicyEvaluationError as exc:
        receipt["policy"] = {"decision": "DENIED", "reason": str(exc)}
        return receipt
    receipt["policy"] = policy
    if policy["decision"] != "POLICY_ALLOWED":
        return receipt
    if adapter is None:
        from anx.governed import T0T7Adapter
        adapter = T0T7Adapter()
    intent = {"actor": "1121 ROOT", "verb": "simulate",
              "expect": envelope.get("args", {}).get("expect", [])}
    result = adapter.run(intent, source)
    receipt["onestack"] = result.as_dict() if hasattr(result, "as_dict") else dict(result)
    receipt["status"] = receipt["onestack"].get("status", "UNKNOWN")
    return receipt
