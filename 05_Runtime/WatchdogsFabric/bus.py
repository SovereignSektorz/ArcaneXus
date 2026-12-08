#!/usr/bin/env python3
"""Durable local SQLite message bus. Loopback/local process only."""
import json, sqlite3, time, uuid
from pathlib import Path
try:
    from .fabric import DEFAULT_DB, canon
except ImportError:
    from fabric import DEFAULT_DB, canon

class LocalBus:
    def __init__(self, db_path=DEFAULT_DB):
        self.db=sqlite3.connect(str(db_path),timeout=10)
        self.db.row_factory=sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS bus_messages(
          seq INTEGER PRIMARY KEY AUTOINCREMENT,message_id TEXT UNIQUE NOT NULL,
          subject TEXT NOT NULL,payload_json TEXT NOT NULL,created_at REAL NOT NULL);
        CREATE INDEX IF NOT EXISTS bus_subject_seq ON bus_messages(subject,seq);
        CREATE TABLE IF NOT EXISTS bus_offsets(
          consumer TEXT PRIMARY KEY,last_seq INTEGER NOT NULL DEFAULT 0,updated_at REAL NOT NULL);
        """)
        self.db.commit()
    def close(self): self.db.close()
    def publish(self,subject,payload):
        if not isinstance(subject,str) or not subject or len(subject)>180 or any(x in subject for x in (" ","*")):
            raise ValueError("invalid subject")
        if not isinstance(payload,dict): raise ValueError("payload must be an object")
        mid=str(uuid.uuid4())
        cur=self.db.execute("INSERT INTO bus_messages(message_id,subject,payload_json,created_at) VALUES(?,?,?,?)",
                            (mid,subject,canon(payload),time.time()))
        self.db.commit()
        return {"message_id":mid,"sequence":cur.lastrowid,"subject":subject}
    def read(self,consumer,subjects=None,limit=50):
        if not isinstance(consumer,str) or not consumer.strip(): raise ValueError("consumer name required")
        limit=max(1,min(int(limit),200))
        row=self.db.execute("SELECT last_seq FROM bus_offsets WHERE consumer=?",(consumer,)).fetchone()
        last=row["last_seq"] if row else 0
        rows=self.db.execute("SELECT * FROM bus_messages WHERE seq>? ORDER BY seq LIMIT ?",(last,limit)).fetchall()
        if subjects:
            rows=[r for r in rows if any(r["subject"]==s or r["subject"].startswith(s[:-1]) for s in subjects if s.endswith(">")) or r["subject"] in subjects]
        return [{"sequence":r["seq"],"message_id":r["message_id"],"subject":r["subject"],"payload":json.loads(r["payload_json"]),"created_at":r["created_at"]} for r in rows]
    def ack(self,consumer,sequence):
        if type(sequence) is not int or sequence<0: raise ValueError("invalid sequence")
        self.db.execute("""INSERT INTO bus_offsets(consumer,last_seq,updated_at) VALUES(?,?,?)
          ON CONFLICT(consumer) DO UPDATE SET last_seq=MAX(last_seq,excluded.last_seq),updated_at=excluded.updated_at""",
          (consumer,sequence,time.time()))
        self.db.commit()
    def publish_observations(self):
        rows=self.db.execute("SELECT id,at,payload_json FROM observations WHERE kind='LOOPBACK_SERVICES' ORDER BY at").fetchall()
        n=0
        for r in rows:
            payload=json.loads(r["payload_json"])
            self.publish("perceive.local_services",{"observation_id":r["id"],"observed_at":r["at"],"data":payload})
            n+=1
        return n
