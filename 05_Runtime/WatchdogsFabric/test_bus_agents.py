import tempfile, unittest
from pathlib import Path
try:
    from .bus import LocalBus
    from .fabric import Fabric
except ImportError:
    from bus import LocalBus
    from fabric import Fabric

class BusTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.db=Path(self.tmp.name)/"bus.db"
        self.bus=LocalBus(self.db)
    def tearDown(self): self.bus.close(); self.tmp.cleanup()
    def test_publish_read_ack(self):
        m=self.bus.publish("perceive.test",{"value":7})
        got=self.bus.read("agent-a")
        self.assertEqual(got[0]["payload"]["value"],7)
        self.bus.ack("agent-a",m["sequence"])
        self.assertEqual(self.bus.read("agent-a"),[])
    def test_subject_filter(self):
        self.bus.publish("perceive.port",{"port":1121})
        self.bus.publish("result.job",{"ok":True})
        self.assertEqual(len(self.bus.read("agent-b",["perceive.>"])),1)
    def test_reject_invalid_subject(self):
        with self.assertRaises(ValueError): self.bus.publish("execute.*",{})
    def test_bus_does_not_create_executor(self):
        f=Fabric(self.db)
        try:
            f.heartbeat()
            self.assertEqual(f.status()["execution"],"DISABLED")
        finally: f.close()
if __name__=="__main__": unittest.main()
