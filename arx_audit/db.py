import json
import sqlite3
from pathlib import Path
from .fingerprint import fp
from .transitions import proposed

SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS observation (
 id INTEGER PRIMARY KEY, check_id TEXT NOT NULL, fingerprint TEXT NOT NULL,
 status TEXT NOT NULL, payload TEXT NOT NULL, recorded_at TEXT NOT NULL,
 UNIQUE(check_id, fingerprint));
CREATE TABLE IF NOT EXISTS state (
 check_id TEXT PRIMARY KEY, status TEXT NOT NULL,
 observation_id INTEGER NOT NULL REFERENCES observation(id), since TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS transition (
 id INTEGER PRIMARY KEY, check_id TEXT NOT NULL, from_status TEXT NOT NULL,
 to_status TEXT NOT NULL, observation_id INTEGER NOT NULL REFERENCES observation(id),
 at TEXT NOT NULL);
"""

def connect(path, create=True):
    p = Path(path)
    if not create and not p.exists():
        return None
    if create:
        p.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(p))
    conn.row_factory = sqlite3.Row
    if create:
        conn.executescript(SCHEMA)
    return conn

def plan(conn, observations, now):
    result = []
    for obs in observations:
        row = conn.execute("SELECT state.status AS status, observation.fingerprint AS fingerprint FROM state JOIN observation ON state.observation_id=observation.id WHERE state.check_id=?", (obs.check_id,)).fetchone() if conn else None
        current = row["status"] if row else "unknown"
        digest = fp(obs.payload())
        if row and row["fingerprint"] == digest:
            result.append({"check_id": obs.check_id, "fingerprint": digest, "current": current, "proposed": None, "reason": "unchanged fingerprint"})
            continue
        change = proposed(current, obs.status)
        result.append({"check_id": obs.check_id, "fingerprint": digest, "current": current,
                       "proposed": list(change) if change else None,
                       "reason": "new observation" if change else "same status; evidence refreshed"})
    return result

def persist(conn, observations, now):
    changes = []
    with conn:
        for obs in observations:
            payload = obs.payload()
            digest = fp(payload)
            existing = conn.execute("SELECT id FROM observation WHERE check_id=? AND fingerprint=?", (obs.check_id, digest)).fetchone()
            if existing:
                obs_id = existing["id"]
            else:
                cur = conn.execute("INSERT INTO observation(check_id,fingerprint,status,payload,recorded_at) VALUES(?,?,?,?,?)",
                    (obs.check_id, digest, obs.status, json.dumps(payload, sort_keys=True), now))
                obs_id = cur.lastrowid
            row = conn.execute("SELECT status FROM state WHERE check_id=?", (obs.check_id,)).fetchone()
            old = row["status"] if row else "unknown"
            change = proposed(old, obs.status)
            if change:
                conn.execute("INSERT INTO transition(check_id,from_status,to_status,observation_id,at) VALUES(?,?,?,?,?)",
                             (obs.check_id, old, obs.status, obs_id, now))
                conn.execute("INSERT INTO state(check_id,status,observation_id,since) VALUES(?,?,?,?) "
                    "ON CONFLICT(check_id) DO UPDATE SET status=excluded.status, observation_id=excluded.observation_id, since=excluded.since",
                    (obs.check_id, obs.status, obs_id, now))
                changes.append((obs.check_id, old, obs.status))
            elif row:
                conn.execute("UPDATE state SET observation_id=? WHERE check_id=?", (obs_id, obs.check_id))
            else:
                conn.execute("INSERT INTO state(check_id,status,observation_id,since) VALUES(?,?,?,?)",
                             (obs.check_id, obs.status, obs_id, now))
    return changes
