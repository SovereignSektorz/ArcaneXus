#!/usr/bin/env python3
"""Bounded local observer loop. No remote targets and no action execution."""
import argparse, signal, time
try:
    from .fabric import Fabric
    from .knowledge_graph import KnowledgeGraph
    from .agents import run_once as correlate_once
except ImportError:
    from fabric import Fabric
    from knowledge_graph import KnowledgeGraph
    from agents import run_once as correlate_once

running=True
def stop(_sig,_frame):
    global running
    running=False

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--interval",type=int,default=90)
    p.add_argument("--once",action="store_true")
    a=p.parse_args()
    interval=max(30,min(a.interval,3600))
    signal.signal(signal.SIGTERM,stop); signal.signal(signal.SIGINT,stop)
    f=Fabric(); g=KnowledgeGraph()
    try:
        while running:
            f.heartbeat()
            snapshot=f.observe_local_services()
            node=g.add_entity("device","XCOVER_PRO_EDGE",{"role":"reference-node"},"local-heartbeat")
            for svc in snapshot["services"]:
                name="tcp/{}".format(svc["port"])
                sid=g.add_entity("local-service",name,svc,"loopback-observation")
                g.add_edge(node,"LOCAL_SERVICE",sid,"loopback-observation")
            correlated=correlate_once()
            print("WATCHDOGS_TICK services={} correlation={} at={}".format(len(snapshot["services"]),correlated,int(time.time())),flush=True)
            if a.once: break
            deadline=time.monotonic()+interval
            while running and time.monotonic()<deadline:
                time.sleep(min(2,deadline-time.monotonic()))
    finally:
        g.close(); f.close()
if __name__=="__main__": main()
