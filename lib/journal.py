#!/data/data/com.termux/files/usr/bin/python
import datetime, fcntl, hashlib, json, os, pathlib, sys
ROOT = pathlib.Path.home() / "ArcaneXus"
JDIR, SDIR = ROOT/"journal", ROOT/"state"
JDIR.mkdir(exist_ok=True); SDIR.mkdir(exist_ok=True)
def files(): return sorted(JDIR.glob("*.jsonl"))
def verify():
    prev, count = "GENESIS", 0
    for path in files():
        data = path.read_bytes()
        for n, raw in enumerate(data.splitlines(), 1):
            try: obj=json.loads(raw)
            except Exception as e: raise ValueError(f"JSON {path.name}:{n}: {e}")
            if obj.get("prev") != prev:
                raise ValueError(f"CHAIN BREAK {path.name}:{n}; expected {prev}, got {obj.get('prev')}")
            # Legacy journal writer hashed each complete line including its newline.
            prev=hashlib.sha256(raw+b"\n").hexdigest()
            count += 1
    return count, prev
def append(iid,event,payload=""):
    lock=(SDIR/"journal.lock").open("a+")
    try:
        fcntl.flock(lock,fcntl.LOCK_EX)
        count,prev=verify()
        now=datetime.datetime.now(datetime.timezone.utc).isoformat()
        rec={"ts":now,"intent":iid,"event":event,
             "payload_sha256":hashlib.sha256(payload.encode()).hexdigest(),"prev":prev}
        line=json.dumps(rec,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
        path=JDIR/(now[:7]+".jsonl")
        with path.open("ab") as out:
            out.write(line+b"\n"); out.flush(); os.fsync(out.fileno())
        return hashlib.sha256(line+b"\n").hexdigest()
    finally:
        fcntl.flock(lock,fcntl.LOCK_UN); lock.close()
if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1]=="verify":
        n,h=verify(); print(f"PASS journal_records={n} head={h}")
    elif len(sys.argv)>=3: print(append(sys.argv[1],sys.argv[2],sys.argv[3] if len(sys.argv)>3 else ""))
    else: raise SystemExit("journal.py verify | INTENT EVENT [PAYLOAD]")
