#!/usr/bin/env python3
"""Local-first state, durable job queue and human-review boundary.
No shell execution, credential collection, remote scanning or network transmission.
Observations are restricted to configured loopback TCP ports on this device.
"""
from __future__ import annotations
import argparse, hashlib, json, socket, sqlite3, time, uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB = ROOT / "05_Runtime" / "watchdogs_fabric.sqlite3"
DEFAULT_PORTS = (1121, 1125, 1127, 11434)

def canon(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)

class Fabric:
    def __init__(self, db_path=DEFAULT_DB):
        self.path = Path(db_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(self.path), timeout=10)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS nodes(node_id TEXT PRIMARY KEY,label TEXT NOT NULL,status TEXT NOT NULL,last_seen REAL NOT NULL,details_json TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS observations(id TEXT PRIMARY KEY,node_id TEXT NOT NULL,kind TEXT NOT NULL,at REAL NOT NULL,payload_json TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS jobs(job_id TEXT PRIMARY KEY,kind TEXT NOT NULL,scope TEXT NOT NULL,payload_json TEXT NOT NULL,status TEXT NOT NULL,created_at REAL NOT NULL,reviewed_at REAL,reviewed_by TEXT,decision_note TEXT);
        CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY AUTOINCREMENT,event_id TEXT UNIQUE NOT NULL,at REAL NOT NULL,event_type TEXT NOT NULL,payload_json TEXT NOT NULL,previous_hash TEXT NOT NULL,event_hash TEXT UNIQUE NOT NULL);
        """)
        self.db.commit()

    def close(self): self.db.close()

    def _event(self, event_type, payload):
        row = self.db.execute("SELECT event_hash FROM events ORDER BY seq DESC LIMIT 1").fetchone()
        prev = row["event_hash"] if row else "0" * 64
        at = time.time()
        body = {"at": at, "event_type": event_type, "payload": payload, "previous_hash": prev}
        digest = hashlib.sha256(canon(body).encode()).hexdigest()
        self.db.execute("INSERT INTO events(event_id,at,event_type,payload_json,previous_hash,event_hash) VALUES(?,?,?,?,?,?)",
                        (str(uuid.uuid4()), at, event_type, canon(payload), prev, digest))

    def heartbeat(self, node_id="XCOVER_PRO_EDGE", label="ArcaneXus XCover", details=None):
        now = time.time()
        info = details or {"platform": "android-termux", "scope": "local-node"}
        self.db.execute("""INSERT INTO nodes VALUES(?,?,?,?,?) ON CONFLICT(node_id) DO UPDATE SET
          label=excluded.label,status=excluded.status,last_seen=excluded.last_seen,details_json=excluded.details_json""",
          (node_id,label,"ONLINE",now,canon(info)))
        self._event("NODE_HEARTBEAT", {"node_id":node_id,"label":label})
        self.db.commit()
        return {"node_id":node_id,"status":"ONLINE","last_seen":now}

    @staticmethod
    def probe_loopback(port, timeout=0.35):
        if type(port) is not int or not 1 <= port <= 65535:
            raise ValueError("port must be an integer from 1 to 65535")
        s=socket.socket(socket.AF_INET,socket.SOCK_STREAM); s.settimeout(timeout)
        try: return {"host":"127.0.0.1","port":port,"reachable":s.connect_ex(("127.0.0.1",port))==0}
        finally: s.close()

    def observe_local_services(self, ports=DEFAULT_PORTS):
        result={"scope":"loopback-only","services":[self.probe_loopback(p) for p in ports]}
        self.db.execute("INSERT INTO observations VALUES(?,?,?,?,?)",
          (str(uuid.uuid4()),"XCOVER_PRO_EDGE","LOOPBACK_SERVICES",time.time(),canon(result)))
        self._event("LOCAL_OBSERVATION",result); self.db.commit()
        return result

    def propose(self, kind, scope, payload):
        if kind not in {"LOCAL_DIAGNOSTIC","AUTHORIZED_ASSET_REVIEW","SYNC_REQUEST"}:
            raise ValueError("unsupported job kind")
        if not isinstance(scope,str) or not scope.strip() or len(scope)>240:
            raise ValueError("scope must be explicit and at most 240 characters")
        if not isinstance(payload,dict): raise ValueError("payload must be an object")
        jid=str(uuid.uuid4()); now=time.time()
        self.db.execute("INSERT INTO jobs(job_id,kind,scope,payload_json,status,created_at) VALUES(?,?,?,?,?,?)",
          (jid,kind,scope.strip(),canon(payload),"PROPOSED",now))
        self._event("JOB_PROPOSED",{"job_id":jid,"kind":kind,"scope":scope.strip()})
        self.db.commit()
        return {"job_id":jid,"status":"PROPOSED","execution":"NOT_CONFIGURED"}

    def review(self, job_id, decision, reviewer, note=""):
        if decision not in {"APPROVED","DENIED"}: raise ValueError("decision must be APPROVED or DENIED")
        if not isinstance(reviewer,str) or not reviewer.strip(): raise ValueError("reviewer identity required")
        row=self.db.execute("SELECT status FROM jobs WHERE job_id=?",(job_id,)).fetchone()
        if row is None: raise KeyError("job not found")
        if row["status"]!="PROPOSED": raise ValueError("only PROPOSED jobs can be reviewed")
        now=time.time()
        self.db.execute("UPDATE jobs SET status=?,reviewed_at=?,reviewed_by=?,decision_note=? WHERE job_id=?",
          (decision,now,reviewer.strip(),note[:500],job_id))
        self._event("JOB_REVIEWED",{"job_id":job_id,"decision":decision,"reviewer":reviewer.strip()})
        self.db.commit()
        return {"job_id":job_id,"status":decision,"execution":"NOT_CONFIGURED"}

    def status(self):
        nodes=[dict(r) for r in self.db.execute("SELECT node_id,label,status,last_seen FROM nodes ORDER BY node_id")]
        jobs={r["status"]:r["n"] for r in self.db.execute("SELECT status,COUNT(*) n FROM jobs GROUP BY status")}
        n=self.db.execute("SELECT COUNT(*) FROM events").fetchone()[0]
        return {"fabric":"ARCANEXUS_WATCHDOGS_V1","storage":str(self.path),"nodes":nodes,"jobs":jobs,
                "audit_events":n,"execution":"DISABLED","network_scope":"LOCAL_ONLY"}

    def jobs(self, limit=50):
        limit=max(1,min(int(limit),200))
        return [dict(r) for r in self.db.execute("SELECT * FROM jobs ORDER BY created_at DESC LIMIT ?",(limit,))]

    def verify_events(self):
        prev="0"*64
        for r in self.db.execute("SELECT * FROM events ORDER BY seq"):
            body={"at":r["at"],"event_type":r["event_type"],"payload":json.loads(r["payload_json"]),"previous_hash":prev}
            digest=hashlib.sha256(canon(body).encode()).hexdigest()
            if r["previous_hash"]!=prev or r["event_hash"]!=digest: return {"valid":False,"sequence":r["seq"]}
            prev=digest
        n=self.db.execute("SELECT COUNT(*) FROM events").fetchone()[0]
        return {"valid":True,"events":n,"head":prev}

def main():
    p=argparse.ArgumentParser(description="ArcaneXus local awareness fabric")
    p.add_argument("action",choices=("init","status","observe","verify","jobs")); p.add_argument("--db",default=str(DEFAULT_DB))
    a=p.parse_args(); f=Fabric(a.db)
    try:
        if a.action=="init": out=f.heartbeat()
        elif a.action=="status": out=f.status()
        elif a.action=="observe": f.heartbeat(); out=f.observe_local_services()
        elif a.action=="verify": out=f.verify_events()
        else: out=f.jobs()
        print(json.dumps(out,indent=2))
    finally: f.close()
if __name__=="__main__": main()
