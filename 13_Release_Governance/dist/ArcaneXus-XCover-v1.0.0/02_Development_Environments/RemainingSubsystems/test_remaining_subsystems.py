import tempfile,unittest
from pathlib import Path
from remaining_subsystems import AstTagGuard,CoupledSimulatorSuite,phoenix_audit_only
class Tests(unittest.TestCase):
 def test_ast_clean(self): self.assertTrue(AstTagGuard.scan_source("x='ArcaneXus'")[0])
 def test_ast_blocks(self): self.assertFalse(AstTagGuard.scan_source("harvester='AetherOS'")[0])
 def test_syntax(self): self.assertFalse(AstTagGuard.scan_source("if :")[0])
 def test_sim_deterministic(self): self.assertEqual(CoupledSimulatorSuite().run_all(),CoupledSimulatorSuite().run_all())
 def test_eight_pass(self):
  r=CoupledSimulatorSuite().run_all(); self.assertEqual(len(r["simulators"]),8); self.assertTrue(r["all_passed"])
 def test_phoenix_missing(self):
  with tempfile.TemporaryDirectory() as d: self.assertEqual(phoenix_audit_only(Path(d))["status"],"NO_LEDGER_FOUND")
 def test_phoenix_read_only(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d); (p/"ledger.jsonl").write_text('{"entry_hash":"'+"a"*64+'"}\\n'); (p/"backup_snapshot.json").write_text('{"state":{"x":1}}')
   self.assertFalse(phoenix_audit_only(p)["restored"]); self.assertFalse((p/"mrl_state.json").exists())
if __name__=="__main__": unittest.main()
