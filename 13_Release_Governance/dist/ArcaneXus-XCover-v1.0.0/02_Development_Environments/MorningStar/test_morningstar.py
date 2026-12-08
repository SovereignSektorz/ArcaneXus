import importlib.util, json, tempfile, unittest
from pathlib import Path

MODULE = Path(__file__).with_name("morningstar_seed.py")
spec = importlib.util.spec_from_file_location("morningstar_seed", MODULE)
ms = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ms)

class MorningStarGoldenCases(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old = (ms.HERE, ms.SEED, ms.PENDING, ms.RECEIPTS)
        ms.HERE = Path(self.tmp.name)
        ms.SEED = ms.HERE / "MORNINGSTAR_SEED.json"
        ms.PENDING = ms.HERE / "PENDING.json"
        ms.RECEIPTS = ms.HERE / "receipts.jsonl"
        ms.SEED.write_text(json.dumps({
            "schema":"arcanexus.morningstar.seed.v1",
            "authority":"none","execution_capability":False,
            "default_profile":"OFFLINE"}))
    def tearDown(self):
        ms.HERE, ms.SEED, ms.PENDING, ms.RECEIPTS = self.old
        self.tmp.cleanup()
    def open_ok(self, scope="test", proposal="inspect"):
        class A: pass
        a=A(); a.seal=ms.SEAL; a.profile="OFFLINE"; a.scope=scope; a.proposal=proposal
        return ms.open_request(a)
    def close(self, disposition="deny", seal=None):
        class A: pass
        a=A(); a.seal=seal or ms.SEAL; a.disposition=disposition
        return ms.close_request(a)
    def test_01_seed_schema(self): self.assertEqual(ms.read_json(ms.SEED)["schema"],"arcanexus.morningstar.seed.v1")
    def test_02_authority_none(self): self.assertEqual(ms.read_json(ms.SEED)["authority"],"none")
    def test_03_execution_false(self): self.assertFalse(ms.read_json(ms.SEED)["execution_capability"])
    def test_04_profile_offline(self): self.assertIn("OFFLINE",ms.VALID_PROFILES)
    def test_05_profile_recon(self): self.assertIn("RECON",ms.VALID_PROFILES)
    def test_06_initial_pending_absent(self): self.assertFalse(ms.PENDING.exists())
    def test_07_open_creates_pending(self): self.assertEqual(self.open_ok(),0); self.assertTrue(ms.PENDING.exists())
    def test_08_open_state_review(self): self.open_ok(); self.assertEqual(ms.read_json(ms.PENDING)["state"],"OPEN_REVIEW")
    def test_09_open_never_authorizes(self): self.open_ok(); self.assertFalse(ms.read_json(ms.PENDING)["execution_authorized"])
    def test_10_wrong_seal_denied(self):
        class A: pass
        a=A(); a.seal="wrong"; a.profile="OFFLINE"; a.scope="x"; a.proposal="y"
        self.assertEqual(ms.open_request(a),4)
    def test_11_duplicate_open_denied(self): self.open_ok(); self.assertEqual(self.open_ok(),3)
    def test_12_close_without_pending_denied(self): self.assertEqual(self.close(),3)
    def test_13_close_wrong_seal_denied(self): self.open_ok(); self.assertEqual(self.close(seal="wrong"),4)
    def test_14_close_deny_removes_pending(self): self.open_ok(); self.assertEqual(self.close("deny"),0); self.assertFalse(ms.PENDING.exists())
    def test_15_close_allow_is_proposal_only(self):
        self.open_ok(); self.close("allow")
        receipt=json.loads(ms.RECEIPTS.read_text().splitlines()[-1])
        self.assertEqual(receipt["disposition"],"ALLOW_PROPOSAL_ONLY")
        self.assertFalse(receipt["execution_authorized"])
    def test_16_receipts_written(self): self.open_ok(); self.assertTrue(ms.RECEIPTS.exists())
    def test_17_receipt_digest_present(self):
        self.open_ok(); self.assertIn("sha256",json.loads(ms.RECEIPTS.read_text().splitlines()[0]))
    def test_18_request_has_id(self): self.open_ok(); self.assertTrue(ms.read_json(ms.PENDING)["request_id"])
    def test_19_scope_persisted(self): self.open_ok("read-only"); self.assertEqual(ms.read_json(ms.PENDING)["scope"],"read-only")
    def test_20_close_always_no_execution(self):
        self.open_ok(); self.close("allow")
        receipt=json.loads(ms.RECEIPTS.read_text().splitlines()[-1])
        self.assertFalse(receipt["execution_authorized"])

if __name__ == "__main__": unittest.main(verbosity=2)
