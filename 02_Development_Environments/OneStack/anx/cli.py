"""Safe OneStack command-line surface. No command persists or executes host code."""
import argparse,json,sys
from pathlib import Path
from . import VERSION,ROOT_COORDINATE,PRINCIPLE
from .compiler import compile_file
from .governed import T0T7Adapter

def parser():
 p=argparse.ArgumentParser(prog="anx",description="ArcaneXus OneStack compiler and gated simulator")
 sub=p.add_subparsers(dest="command",required=True)
 sub.add_parser("status")
 sub.add_parser("legend")
 c=sub.add_parser("compile");c.add_argument("file")
 s=sub.add_parser("simulate");s.add_argument("file");s.add_argument("--actor",default=ROOT_COORDINATE)
 s.add_argument("--expect",required=True,help="comma-separated expected COMMIT names")
 s.add_argument("--scratch",default="{}",help="JSON object of initial integer scratch values")
 sub.add_parser("selftest")
 return p

def main(argv=None):
 a=parser().parse_args(argv)
 if a.command=="status":
  print(json.dumps({"version":VERSION,"principle":PRINCIPLE,"authority":"UNVERIFIED","write_gate":"LOCKED_REVIEW_REQUIRED","execution":"DISABLED","persistence":"DISABLED"},indent=2));return 0
 if a.command=="legend":
  from .opcodes import table
  print("\n".join(f"0x{k:02X} {v}" for k,v in sorted(table().items())));return 0
 if a.command=="compile":
  p=compile_file(a.file)
  print(json.dumps({"status":"COMPILED_NOT_EXECUTED","words":len(p),"digest":p.digest.hex(),"source_hash":p.source_hash,"actor":p.actor,"theta":p.theta},indent=2));return 0
 if a.command=="simulate":
  p=compile_file(a.file)
  try:scratch=json.loads(a.scratch)
  except json.JSONDecodeError as e:raise SystemExit("invalid --scratch JSON: "+str(e))
  if not isinstance(scratch,dict) or any(not isinstance(k,str) or type(v)is not int for k,v in scratch.items()):
   raise SystemExit("--scratch must be a JSON object with integer values")
  expected=[x.strip() for x in a.expect.split(",") if x.strip()]
  receipt=T0T7Adapter().run({"actor":a.actor,"verb":"simulate","expect":expected,"scratch":scratch},p.source)
  print(json.dumps(receipt.as_dict(),indent=2))
  return 0 if receipt.status=="BLOCKED_COMMIT" and receipt.abort and receipt.abort["code"]=="AUTHORITY_UNVERIFIED" else 2
 if a.command=="selftest":
  import unittest
  suite=unittest.defaultTestLoader.discover(str(Path(__file__).resolve().parent.parent/"tests"))
  result=unittest.TextTestRunner(verbosity=2).run(suite)
  return 0 if result.wasSuccessful() else 1
 return 2

if __name__=="__main__":sys.exit(main())
