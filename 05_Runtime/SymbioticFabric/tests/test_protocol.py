import copy, unittest
from protocol import make_event, verify_event_integrity, verify_peer_event, compare_vector_clocks, reconcile_snapshots, select_route

class ProtocolTests(unittest.TestCase):
    def test_event_digest_and_tamper(self):
        event=make_event("XCOVER_PRO_EDGE",1,"telemetry.sample",{"temp_c":29.6})
        self.assertTrue(verify_event_integrity(event)["ok"])
        bad=copy.deepcopy(event); bad["payload"]["temp_c"]=99
        self.assertFalse(verify_event_integrity(bad)["ok"])
    def test_authentication_fails_closed_without_verifier(self):
        result=verify_peer_event(make_event("XCOVER_PRO_EDGE",1,"state.proposed",{}))
        self.assertTrue(result["integrity"]); self.assertFalse(result["authenticated"]); self.assertFalse(result["accepted"])
    def test_verifier_must_explicitly_accept(self):
        event=make_event("XCOVER_PRO_EDGE",1,"state.proposed",{})
        self.assertTrue(verify_peer_event(event,lambda _:True)["accepted"])
        self.assertFalse(verify_peer_event(event,lambda _:False)["accepted"])
    def test_vector_clock_order(self):
        self.assertEqual(compare_vector_clocks({"a":2},{"a":1}),"LEFT_DOMINATES")
        self.assertEqual(compare_vector_clocks({"a":1},{"b":1}),"CONCURRENT")
        self.assertEqual(compare_vector_clocks({"a":1},{"a":1}),"EQUAL")
    def test_reconcile_preserves_concurrent_conflict(self):
        a={"schema":"arcanexus.symbiotic.snapshot.v1","values":{"mode":"local"},"clocks":{"mode":{"x":2}}}
        b={"schema":"arcanexus.symbiotic.snapshot.v1","values":{"mode":"remote"},"clocks":{"mode":{"y":1}}}
        out=reconcile_snapshots(a,b)
        self.assertEqual(out["status"],"REVIEW_REQUIRED"); self.assertEqual(len(out["conflicts"]),1)
        self.assertNotIn("mode",out["values"])
    def test_dominating_state_reconciles(self):
        a={"schema":"arcanexus.symbiotic.snapshot.v1","values":{"mode":"old"},"clocks":{"mode":{"x":1}}}
        b={"schema":"arcanexus.symbiotic.snapshot.v1","values":{"mode":"new"},"clocks":{"mode":{"x":2}}}
        out=reconcile_snapshots(a,b)
        self.assertEqual(out["status"],"MERGED"); self.assertEqual(out["values"]["mode"]["value"],"new")
    def test_route_is_candidate_only(self):
        nodes=[{"schema":"arcanexus.symbiotic.node.v1","node_id":"DELL_VOIDSPACE","capabilities":["inference"],"transports":[]}]
        out=select_route("inference",nodes,{"DELL_VOIDSPACE":"ONLINE"})
        self.assertEqual(out["status"],"ROUTE_CANDIDATE"); self.assertFalse(out["authorized"])
    def test_offline_node_has_no_route(self):
        nodes=[{"schema":"arcanexus.symbiotic.node.v1","node_id":"DELL_VOIDSPACE","capabilities":["inference"],"transports":[]}]
        self.assertEqual(select_route("inference",nodes,{"DELL_VOIDSPACE":"OFFLINE"})["status"],"NO_ROUTE")

if __name__ == "__main__": unittest.main()
