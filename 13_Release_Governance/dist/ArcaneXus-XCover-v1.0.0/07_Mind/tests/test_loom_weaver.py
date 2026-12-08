import importlib.util
import tempfile
import unittest
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / 'loom_weaver.py'
spec = importlib.util.spec_from_file_location('loom_weaver', MODULE)
loom = importlib.util.module_from_spec(spec)
spec.loader.exec_module(loom)

class LoomSnapshotTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old_root = loom.ROOT
        loom.ROOT = Path(self.tmp.name)
        (loom.ROOT / '05_Runtime').mkdir(parents=True)
        (loom.ROOT / '05_Runtime/state.json').write_text('{"authority":"UNVERIFIED"}')
        (loom.ROOT / '02_Development_Environments/MorningStar').mkdir(parents=True)
        (loom.ROOT / '02_Development_Environments/MorningStar/MORNINGSTAR_SEED.json').write_text('{"authority":"none"}')
        (loom.ROOT / '06_Ledger').mkdir()
        (loom.ROOT / '06_Ledger/events.jsonl').write_text('')
    def tearDown(self):
        loom.ROOT = self.old_root
        self.tmp.cleanup()
    def test_snapshot_identity_is_canonical(self):
        snap = loom.build_snapshot()
        self.assertEqual(snap['identity']['system'], 'ArcaneXus')
        self.assertEqual(snap['identity']['principle'], '00777')
    def test_snapshot_is_read_only_mode(self):
        self.assertEqual(loom.build_snapshot()['mode'], 'READ_ONLY_SNAPSHOT')
    def test_authority_never_granted_by_snapshot(self):
        snap = loom.build_snapshot()
        self.assertEqual(snap['authority'], 'UNVERIFIED')
        self.assertEqual(snap['execution'], 'DISABLED')
    def test_present_source_has_sha256(self):
        result = loom.file_record('05_Runtime/state.json')
        self.assertEqual(result['status'], 'PRESENT')
        self.assertEqual(len(result['sha256']), 64)
    def test_missing_source_is_reported(self):
        self.assertEqual(loom.file_record('missing.file')['status'], 'MISSING')

if __name__ == '__main__':
    unittest.main(verbosity=2)
