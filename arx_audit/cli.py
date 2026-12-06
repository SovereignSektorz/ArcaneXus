import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from .collect import collect_all
from .db import connect, plan, persist

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = ROOT / "state" / "arx_audit.sqlite3"
DEFAULT_CFG = {"path": "/data", "repo": str(ROOT),
               "apk": "/sdcard/Download/ArcaneXus-AI-Hub-debug.apk",
               "package": "com.arcanexus.devadmin"}

def main():
    parser = argparse.ArgumentParser(prog="arx-audit")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("init", "collect", "changes", "state"):
        p = sub.add_parser(name)
        p.add_argument("--db", default=str(DEFAULT_DB))
        if name == "collect":
            p.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    if args.command == "init":
        conn = connect(args.db, True); conn.close()
        print(json.dumps({"initialized": args.db}, indent=2)); return
    if args.command == "collect":
        observations = collect_all(DEFAULT_CFG)
        conn = connect(args.db, not args.dry_run)
        try:
            plan_rows = plan(conn, observations, now)
            print(json.dumps({"mode": "dry-run" if args.dry_run else "persist",
                              "observations": [o.payload() for o in observations],
                              "transitions": plan_rows}, indent=2))
            if not args.dry_run:
                print(json.dumps({"applied": persist(conn, observations, now)}, indent=2))
        finally:
            if conn: conn.close()
        return
    conn = connect(args.db, False)
    if conn is None:
        print(json.dumps({"database": args.db, "state": [], "note": "database does not exist"})); return
    try:
        if args.command == "state":
            rows = conn.execute("SELECT state.check_id,state.status,state.since,observation.payload FROM state JOIN observation ON state.observation_id=observation.id ORDER BY state.check_id").fetchall()
        else:
            rows = conn.execute("SELECT check_id,from_status,to_status,at FROM transition ORDER BY id DESC LIMIT 100").fetchall()
        print(json.dumps([dict(r) for r in rows], indent=2))
    finally:
        conn.close()

if __name__ == "__main__":
    main()
