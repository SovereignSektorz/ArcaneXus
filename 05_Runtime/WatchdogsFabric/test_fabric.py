import tempfile, unittest
from pathlib import Path
try:
    from .fabric import Fabric
except ImportError:
    from fabric import Fabric

class FabricTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.f=Fabric(Path(self.tmp.name)/"fabric.db")
    def tearDown(self):
        self.f.close(); self.tmp.cleanup()
    def test_heartbeat_and_status(self):
        self.f.heartbeat()
        self.assertEqual(self.f.status()["nodes"][0]["status"],"ONLINE")
        self.assertEqual(self.f.status()["execution"],"DISABLED")
    def test_loopback_port_validation(self):
        self.assertEqual(self.f.probe_loopback(1)["host"],"127.0.0.1")
        with self.assertRaises(ValueError): self.f.probe_loopback(True)
    def test_proposal_review_does_not_execute(self):
        j=self.f.propose("LOCAL_DIAGNOSTIC","XCover loopback only",{"ports":[1121]})
        self.assertEqual(j["status"],"PROPOSED")
        r=self.f.review(j["job_id"],"APPROVED","SOV-MS-001","Reviewed")
        self.assertEqual(r["execution"],"NOT_CONFIGURED")
    def test_rejects_unbounded_job(self):
        with self.assertRaises(ValueError): self.f.propose("SHELL_EXEC","anything",{})
    def test_event_chain(self):
        self.f.heartbeat(); self.f.propose("SYNC_REQUEST","local queue only",{})
        self.assertTrue(self.f.verify_events()["valid"])
    def test_cannot_review_twice(self):
        j=self.f.propose("SYNC_REQUEST","local",{})
        self.f.review(j["job_id"],"DENIED","operator")
        with self.assertRaises(ValueError): self.f.review(j["job_id"],"APPROVED","operator")
if __name__=="__main__": unittest.main()
