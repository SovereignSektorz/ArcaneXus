import json
import tempfile
import unittest
from pathlib import Path
from operator_runtime import TurnError, parse_turn, run_turn

def turn(tool="ledger.verify", args=None, dry=True, conf=0.8):
    return json.dumps({"think": "bounded check", "tool": tool, "args": args or {},
                       "dry": dry, "conf": conf})

class OperatorContractTests(unittest.TestCase):
    def test_valid_turn_parses(self):
        self.assertEqual(parse_turn(turn())["tool"], "ledger.verify")

    def test_rejects_markdown_fence(self):
        fence = chr(96) * 3
        with self.assertRaises(TurnError):
            parse_turn(fence + "json\n" + turn() + "\n" + fence)

    def test_rejects_extra_key(self):
        obj = json.loads(turn()); obj["shell"] = "id"
        with self.assertRaises(TurnError): parse_turn(json.dumps(obj))

    def test_rejects_missing_key(self):
        obj = json.loads(turn()); del obj["conf"]
        with self.assertRaises(TurnError): parse_turn(json.dumps(obj))

    def test_rejects_unknown_tool(self):
        with self.assertRaises(TurnError):
            parse_turn(turn(tool="shell.exec", args={"cmd": "id"}))

    def test_rejects_unknown_argument(self):
        with self.assertRaises(TurnError):
            parse_turn(turn(tool="ledger.verify", args={"path": "/etc/passwd"}))

    def test_rejects_bool_as_confidence(self):
        with self.assertRaises(TurnError):
            parse_turn(turn(conf=True))

    def test_rejects_out_of_range_confidence(self):
        with self.assertRaises(TurnError):
            parse_turn(turn(conf=1.1))

    def test_rejects_bool_as_port(self):
        with self.assertRaises(TurnError):
            parse_turn(turn(tool="probe.loopback", args={"port": True}))

    def test_rejects_bad_port(self):
        with self.assertRaises(TurnError):
            parse_turn(turn(tool="probe.loopback", args={"port": 70000}))

    def test_dry_run_does_not_execute(self):
        result = run_turn(turn(), halt_file=Path("/definitely/not/there"))
        self.assertEqual(result["status"], "DRY_RUN_VALIDATED")
        self.assertFalse(result["executed"])

    def test_halt_prevents_execution(self):
        with tempfile.TemporaryDirectory() as td:
            halt = Path(td) / ".ax_halt"
            halt.touch()
            result = run_turn("not even JSON", halt_file=halt)
            self.assertEqual(result["status"], "HALTED")
            self.assertFalse(result["executed"])

    def test_safe_probe_is_loopback_only(self):
        result = run_turn(turn(tool="probe.loopback", args={"port": 1121}, dry=False),
                          halt_file=Path("/definitely/not/there"))
        self.assertEqual(result["result"]["scope"], "loopback")

if __name__ == "__main__":
    unittest.main()
