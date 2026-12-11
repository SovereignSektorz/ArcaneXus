import fcntl,hashlib,json,os
from pathlib import Path
GENESIS="0"*64
def digest(record): return hashlib.sha256(json.dumps(record,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
def verify(path):
    if not path.exists(): return {"valid":True,"entries":0,"head":GENESIS,"state":"EMPTY_VALID"}
    previous,count=GENESIS,0
    with path.open() as stream:
        for n,line in enumerate(stream,1):
            if not line.strip(): continue
            try: record=json.loads(line)
            except json.JSONDecodeError as e: return {"valid":False,"line":n,"reason":"JSON:"+e.msg}
            claimed=record.pop("record_hash",None)
            if record.get("sequence")!=count+1 or record.get("previous_hash")!=previous: return {"valid":False,"line":n,"reason":"CHAIN_LINK_INVALID"}
            actual=digest(record)
            if claimed!=actual: return {"valid":False,"line":n,"reason":"RECORD_HASH_MISMATCH"}
            previous,count=actual,count+1
    return {"valid":True,"entries":count,"head":previous,"state":"VALID"}
def append(path,event):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.with_suffix(path.suffix+".lock").open("a+") as lock:
        fcntl.flock(lock.fileno(),fcntl.LOCK_EX)
        state=verify(path)
        if not state["valid"]: raise RuntimeError("LEDGER_INTEGRITY_FAILURE")
        record={"sequence":state["entries"]+1,"previous_hash":state["head"],"event":event}
        record["record_hash"]=digest(record)
        with path.open("a") as stream:
            stream.write(json.dumps(record,sort_keys=True,separators=(",",":"))+"\n")
            stream.flush(); os.fsync(stream.fileno())
        fcntl.flock(lock.fileno(),fcntl.LOCK_UN)
    return {"sequence":record["sequence"],"record_hash":record["record_hash"]}


class Ledger:
    """Small object adapter over the existing hash-chained local ledger."""
    def __init__(self, path):
        self.path = Path(path)
    def commit(self, event):
        return append(self.path, event)
