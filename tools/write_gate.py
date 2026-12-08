import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "02_Development_Environments" / "OneStack"))
from anx.commit import WriteGateDecision
def write_gate(intent):
    cfg = json.loads((Path(__file__).resolve().parents[1] / "00_Void/write_gate.json").read_text())
    return WriteGateDecision(bool(cfg.get("open")), cfg.get("policy_id", ""), "manual gate")
