#!/usr/bin/env python3
"""Small provenance-aware SQLite entity graph; no external ingestion."""
from __future__ import annotations
import json, sqlite3, time, uuid
from pathlib import Path
try:
    from .fabric import DEFAULT_DB, canon
except ImportError:
    from fabric import DEFAULT_DB, canon

class KnowledgeGraph:
    def __init__(self, db_path=DEFAULT_DB):
        self.db=sqlite3.connect(str(db_path),timeout=10)
        self.db.row_factory=sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS entities(
          entity_id TEXT PRIMARY KEY,kind TEXT NOT NULL,name TEXT NOT NULL,
          attributes_json TEXT NOT NULL,source TEXT NOT NULL,first_seen REAL NOT NULL,
          last_seen REAL NOT NULL,UNIQUE(kind,name));
        CREATE TABLE IF NOT EXISTS edges(
          edge_id TEXT PRIMARY KEY,source_id TEXT NOT NULL REFERENCES entities(entity_id),
          relation TEXT NOT NULL,target_id TEXT NOT NULL REFERENCES entities(entity_id),
          source TEXT NOT NULL,observed_at REAL NOT NULL,UNIQUE(source_id,relation,target_id,source));
        CREATE INDEX IF NOT EXISTS entity_name_idx ON entities(name);
        CREATE INDEX IF NOT EXISTS edge_source_idx ON edges(source_id);
        """)
        self.db.commit()
    def close(self): self.db.close()
    def add_entity(self,kind,name,attributes=None,source="local-observation"):
        if not isinstance(kind,str) or not kind.strip() or len(kind)>64: raise ValueError("invalid entity kind")
        if not isinstance(name,str) or not name.strip() or len(name)>240: raise ValueError("invalid entity name")
        if not isinstance(source,str) or not source.strip() or len(source)>240: raise ValueError("provenance source required")
        if attributes is not None and not isinstance(attributes,dict): raise ValueError("attributes must be an object")
        now=time.time(); attrs=canon(attributes or {})
        row=self.db.execute("SELECT entity_id FROM entities WHERE kind=? AND name=?",(kind.strip(),name.strip())).fetchone()
        if row:
            eid=row["entity_id"]
            self.db.execute("UPDATE entities SET attributes_json=?,source=?,last_seen=? WHERE entity_id=?",(attrs,source,now,eid))
        else:
            eid=str(uuid.uuid4())
            self.db.execute("INSERT INTO entities VALUES(?,?,?,?,?,?,?)",(eid,kind.strip(),name.strip(),attrs,source,now,now))
        self.db.commit(); return eid
    def add_edge(self,source_id,relation,target_id,source="local-observation"):
        if not isinstance(relation,str) or not relation.strip() or len(relation)>80: raise ValueError("invalid relation")
        for eid in (source_id,target_id):
            if not self.db.execute("SELECT 1 FROM entities WHERE entity_id=?",(eid,)).fetchone(): raise KeyError("edge endpoint not found")
        edge_id=str(uuid.uuid4())
        self.db.execute("INSERT OR IGNORE INTO edges VALUES(?,?,?,?,?,?)",(edge_id,source_id,relation.strip(),target_id,source,time.time()))
        self.db.commit(); return edge_id
    def search(self,term,limit=50):
        limit=max(1,min(int(limit),200))
        rows=self.db.execute("SELECT * FROM entities WHERE name LIKE ? OR kind LIKE ? ORDER BY last_seen DESC LIMIT ?",(f"%{term}%",f"%{term}%",limit))
        return [dict(r) for r in rows]
    def neighborhood(self,entity_id):
        entity=self.db.execute("SELECT * FROM entities WHERE entity_id=?",(entity_id,)).fetchone()
        if not entity: raise KeyError("entity not found")
        edges=self.db.execute("""SELECT e.*,a.name source_name,b.name target_name FROM edges e
          JOIN entities a ON a.entity_id=e.source_id JOIN entities b ON b.entity_id=e.target_id
          WHERE e.source_id=? OR e.target_id=?""",(entity_id,entity_id))
        return {"entity":dict(entity),"edges":[dict(r) for r in edges]}
