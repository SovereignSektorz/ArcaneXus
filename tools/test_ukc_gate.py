import unittest, tempfile, json
from pathlib import Path
import ukc_gate as g
class GateTests(unittest.TestCase):
 def entry(self,tier='E4',volume='VOL-19'):
  return {'entry_id':'urn:anx:ukc:vol19:test-entry:0001','volume_id':volume,'title':'Test model','epistemic_tier':tier,'domain_discipline':'DISC-03','claim_statement':'A bounded test claim.','evidence_basis':'test-fixture:sha256-placeholder','subsystem_binding':'SUB-19','operational_boundary':{'allow_hardware_actuation':False,'allow_potel_minting':False,'commit_pipeline_stages':['T0','T1']},'provenance_hash':'0'*64,'last_verified_utc':'2026-11-19T00:00:00Z|TEST_NODE'}
 def test_schema_exactly_11(self):
  e=self.entry(); del e['title']
  with self.assertRaises(g.GateError): g.validate(e)
 def test_e4_sandbox_allowed(self): self.assertTrue(g.validate(self.entry()))
 def test_e4_actuation_denied(self):
  e=self.entry(); e['operational_boundary']['allow_hardware_actuation']=True
  with self.assertRaises(g.GateError): g.validate(e)
 def test_e5_t7_denied(self):
  e=self.entry('E4'); e['operational_boundary']['commit_pipeline_stages']=['T7']
  with self.assertRaises(g.GateError): g.validate(e)
 def test_volume_tier_restriction(self):
  e=self.entry('E5','VOL-01'); e['entry_id']='urn:anx:ukc:vol01:test-entry:0001'
  with self.assertRaises(g.GateError): g.validate(e)
 def test_append_and_chain(self):
  with tempfile.TemporaryDirectory() as t:
   base=Path(t); slug=g.VOL['VOL-19']['path']; d=base/slug; d.mkdir(); (d/'entries.jsonl').touch()
   e=self.entry(); h=g.append_entry(e,base); self.assertEqual(len(h),64)
   n,head=g.verify_volume(d/'entries.jsonl'); self.assertEqual(n,1); self.assertEqual(head,h)
 def test_hash_tamper_detected(self):
  with tempfile.TemporaryDirectory() as t:
   base=Path(t); slug=g.VOL['VOL-19']['path']; d=base/slug; d.mkdir(); (d/'entries.jsonl').touch()
   g.append_entry(self.entry(),base); f=d/'entries.jsonl'; x=json.loads(f.read_text()); x['claim_statement']='tampered'; f.write_text(json.dumps(x)+'\n')
   with self.assertRaises(g.GateError): g.verify_volume(f)
if __name__=='__main__': unittest.main(verbosity=2)
