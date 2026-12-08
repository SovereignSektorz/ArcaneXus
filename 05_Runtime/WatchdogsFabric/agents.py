#!/usr/bin/env python3
"""Safe local perceive/correlate/propose pipeline; never executes tools."""
import argparse, json, time
try:
    from .bus import LocalBus
    from .fabric import Fabric
except ImportError:
    from bus import LocalBus
    from fabric import Fabric

def run_once():
    bus=LocalBus(); fabric=Fabric()
    try:
        rows=fabric.db.execute("SELECT id,at,payload_json FROM observations WHERE kind='LOOPBACK_SERVICES' ORDER BY at DESC LIMIT 1").fetchall()
        if not rows: return {"processed":0,"reason":"no local observations"}
        r=rows[0]; data=json.loads(r["payload_json"])
        msg=bus.publish("perceive.local_services",{"observation_id":r["id"],"observed_at":r["at"],"data":data})
        services=data.get("services",[])
        for svc in services:
            if not svc.get("reachable"): continue
            port=int(svc["port"])
            # Only a human-review proposal; no port scan, banner grab or execution.
            exists=fabric.db.execute("SELECT 1 FROM jobs WHERE kind='LOCAL_DIAGNOSTIC' AND json_extract(payload_json,'$.port')=? AND status IN ('PROPOSED','APPROVED') LIMIT 1",(port,)).fetchone()
            if not exists:
                fabric.propose("LOCAL_DIAGNOSTIC","XCover loopback service 127.0.0.1:{}".format(port),
                               {"host":"127.0.0.1","port":port,"observation_id":r["id"],"requested_action":"review local service metadata"})
        bus.ack("correlate-local-services",msg["sequence"])
        return {"processed":1,"reachable_services":sum(1 for s in services if s.get("reachable")),"bus_sequence":msg["sequence"],"execution":"DISABLED"}
    finally:
        bus.close(); fabric.close()

def main():
    p=argparse.ArgumentParser(); p.add_argument("--once",action="store_true"); p.add_argument("--interval",type=int,default=90)
    a=p.parse_args()
    while True:
        print(json.dumps(run_once()),flush=True)
        if a.once: break
        time.sleep(max(30,min(a.interval,3600)))
if __name__=="__main__": main()
