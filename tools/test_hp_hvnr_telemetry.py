import unittest,tempfile
from pathlib import Path
import hp_hvnr_telemetry as h
class HpHvnrAdapterTests(unittest.TestCase):
 def payload(self):
  return {'model_id':'HP-HVNR','evidence_class':'SIMULATION','sensor_observation':False,'engine_license_id':'LOCAL_TEST_LICENSE','engine_version':'fixture-0','input_sha256':'0'*64,'outputs':{k:1.0 for k in h.REQUIRED}}
 def test_valid_simulation_receipt_is_non_actuating(self):
  p=self.payload(); p['outputs'].update({'efficiency_fraction':0.84,'cavitation_number':2.3,'torque_nm':64.5})
  with tempfile.TemporaryDirectory() as d:
   path,digest=h.seal(p,d); r=__import__('json').loads(path.read_text()); self.assertEqual(r['evidence_class'],'SIMULATION'); self.assertFalse(r['hardware_actuation']); self.assertFalse(r['potel_minting']); self.assertEqual(len(digest),64)
 def test_sensor_claim_rejected(self):
  p=self.payload(); p['sensor_observation']=True
  with self.assertRaises(ValueError): h.validate(p)
 def test_incomplete_outputs_rejected(self):
  p=self.payload(); p['outputs'].pop('torque_nm')
  with self.assertRaises(ValueError): h.validate(p)
 def test_cavitation_guard_rejected(self):
  p=self.payload(); p['outputs']['cavitation_number']=0.1
  with self.assertRaises(ValueError): h.validate(p)
 def test_torque_guard_rejected(self):
  p=self.payload(); p['outputs']['torque_nm']=451
  with self.assertRaises(ValueError): h.validate(p)
 def test_missing_license_rejected(self):
  p=self.payload(); p['engine_license_id']=''
  with self.assertRaises(ValueError): h.validate(p)
if __name__=='__main__': unittest.main(verbosity=2)
