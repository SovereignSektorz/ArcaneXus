#!/usr/bin/env python3
"""Human review CLI. Approval is a record only; no executor is attached."""
import argparse, json
try:
    from .fabric import Fabric
except ImportError:
    from fabric import Fabric

def main():
    p=argparse.ArgumentParser(description="Review MorningStar proposals")
    sub=p.add_subparsers(dest="action",required=True)
    sub.add_parser("list")
    for name in ("approve","deny"):
        s=sub.add_parser(name); s.add_argument("job_id"); s.add_argument("--reviewer",required=True); s.add_argument("--note",default="")
    a=p.parse_args(); f=Fabric()
    try:
        if a.action=="list":
            rows=f.jobs(100)
            print(json.dumps([{"job_id":r["job_id"],"kind":r["kind"],"scope":r["scope"],"status":r["status"],"payload":json.loads(r["payload_json"])} for r in rows],indent=2))
        else:
            result=f.review(a.job_id,"APPROVED" if a.action=="approve" else "DENIED",a.reviewer,a.note)
            print(json.dumps(result,indent=2))
    finally: f.close()
if __name__=="__main__": main()
