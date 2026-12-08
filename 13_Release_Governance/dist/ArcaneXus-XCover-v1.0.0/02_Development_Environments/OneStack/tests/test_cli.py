import json,subprocess,sys,unittest
from pathlib import Path
BASE=Path(__file__).resolve().parent.parent
class CliTests(unittest.TestCase):
 def run_cli(self,*args):
  return subprocess.run([sys.executable,"-m","anx",*args],cwd=BASE,text=True,capture_output=True)
 def test_status_is_fail_closed(self):
  r=self.run_cli("status");self.assertEqual(r.returncode,0,r.stderr)
  data=json.loads(r.stdout);self.assertEqual(data["authority"],"UNVERIFIED")
  self.assertEqual(data["write_gate"],"LOCKED_REVIEW_REQUIRED")
 def test_simulate_does_not_commit(self):
  r=self.run_cli("simulate","programs/genesis.sov","--expect","derived")
  self.assertEqual(r.returncode,0,r.stderr)
  data=json.loads(r.stdout);self.assertEqual(data["status"],"BLOCKED_COMMIT")
  self.assertEqual(data["abort"]["code"],"AUTHORITY_UNVERIFIED")
 def test_compile_only(self):
  r=self.run_cli("compile","programs/genesis.sov");self.assertEqual(r.returncode,0,r.stderr)
  self.assertEqual(json.loads(r.stdout)["status"],"COMPILED_NOT_EXECUTED")
if __name__=="__main__":unittest.main(verbosity=2)
