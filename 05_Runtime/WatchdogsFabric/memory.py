#!/usr/bin/env python3
"""Local, provenance-aware memory store. No embeddings or network access."""
from __future__ import annotations
import argparse, hashlib, json, sqlite3, time, uuid
from pathlib import Path
try:
    from .fabric import DEFAULT_DB, Fabric, canon
except ImportError:
    from fabric import DEFAULT_DB, Fabric, canon

MAX_CONTENT = 20000
VALID_STATUS = {"ACTIVE", "SUPERSEDED"}

class MemoryStore:
    def __init__(self, db_path=DEFAULT_DB):
        self.path = Path(db_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(self.path), timeout=10)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS memories(
          memory_id TEXT PRIMARY KEY, category TEXT NOT NULL,
          content TEXT NOT NULL, source TEXT NOT NULL,
          confidence REAL NOT NULL, sensitivity TEXT NOT NULL,
          digest TEXT NOT NULL, status TEXT NOT NULL,
          created_at REAL NOT NULL, supersedes_id TEXT);
        CREATE INDEX IF NOT EXISTS memory_lookup_idx
          ON memories(status, category, created_at);
        CREATE INDEX IF NOT EXISTS memory_digest_idx ON memories(digest);
        """)
        self.db.commit()

    def close(self):
        self.db.close()

    def add(self, category, content, source, confidence=1.0,
            sensitivity="INTERNAL", supersedes_id=None):
        if not isinstance(category, str) or not category.strip() or len(category) > 80:
            raise ValueError("category must be 1-80 characters")
        if not isinstance(content, str) or not content.strip() or len(content) > MAX_CONTENT:
            raise ValueError("content must be 1-20000 characters")
        if not isinstance(source, str) or not source.strip() or len(source) > 240:
            raise ValueError("source must be 1-240 characters")
        if type(confidence) not in (int, float) or not 0 <= confidence <= 1:
            raise ValueError("confidence must be between 0 and 1")
        if sensitivity not in {"PUBLIC", "INTERNAL", "RESTRICTED"}:
            raise ValueError("invalid sensitivity")
        if supersedes_id and not self.db.execute(
            "SELECT 1 FROM memories WHERE memory_id=? AND status='ACTIVE'",
            (supersedes_id,)).fetchone():
            raise KeyError("active memory to supersede not found")
        now = time.time()
        mid = str(uuid.uuid4())
        digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
        self.db.execute(
            "INSERT INTO memories VALUES(?,?,?,?,?,?,?,?,?,?)",
            (mid, category.strip(), content.strip(), source.strip(),
             float(confidence), sensitivity, digest, "ACTIVE", now, supersedes_id))
        if supersedes_id:
            self.db.execute(
                "UPDATE memories SET status='SUPERSEDED' WHERE memory_id=?",
                (supersedes_id,))
        self.db.commit()
        audit = Fabric(self.path)
        try:
            audit._event("MEMORY_ADDED", {
                "memory_id": mid, "category": category.strip(),
                "source": source.strip(), "sensitivity": sensitivity,
                "digest": digest, "supersedes_id": supersedes_id})
            audit.db.commit()
        finally:
            audit.close()
        return {"memory_id": mid, "digest": digest, "status": "ACTIVE"}

    def search(self, term, category=None, limit=50, include_restricted=False):
        if not isinstance(term, str) or len(term) > 240:
            raise ValueError("search term must be at most 240 characters")
        limit = max(1, min(int(limit), 100))
        sql = "SELECT memory_id,category,content,source,confidence,sensitivity,digest,created_at FROM memories WHERE status='ACTIVE' AND (content LIKE ? OR category LIKE ?)"
        args = [f"%{term}%", f"%{term}%"]
        if category:
            sql += " AND category=?"
            args.append(category)
        if not include_restricted:
            sql += " AND sensitivity!='RESTRICTED'"
        sql += " ORDER BY created_at DESC LIMIT ?"
        args.append(limit)
        return [dict(r) for r in self.db.execute(sql, args)]

    def get(self, memory_id):
        row = self.db.execute(
            "SELECT * FROM memories WHERE memory_id=?", (memory_id,)).fetchone()
        if row is None:
            raise KeyError("memory not found")
        return dict(row)

def main():
    p = argparse.ArgumentParser(description="ArcaneXus local memory store")
    sub = p.add_subparsers(dest="action", required=True)
    a = sub.add_parser("add")
    a.add_argument("category"); a.add_argument("content")
    a.add_argument("--source", required=True)
    a.add_argument("--confidence", type=float, default=1.0)
    a.add_argument("--sensitivity", choices=("PUBLIC","INTERNAL","RESTRICTED"), default="INTERNAL")
    s = sub.add_parser("search"); s.add_argument("term"); s.add_argument("--restricted", action="store_true")
    g = sub.add_parser("get"); g.add_argument("memory_id")
    args = p.parse_args(); store = MemoryStore()
    try:
        if args.action == "add":
            result = store.add(args.category,args.content,args.source,args.confidence,args.sensitivity)
        elif args.action == "search":
            result = store.search(args.term,include_restricted=args.restricted)
        else:
            result = store.get(args.memory_id)
        print(json.dumps(result, indent=2))
    finally:
        store.close()

if __name__ == "__main__":
    main()
