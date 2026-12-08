import unittest
from anx.governed import T0T7Adapter

PROGRAM=':theta 00777\n:actor 1121 ROOT\npush 4\nstore a\ncommit a\nhalt\n'

class GovernedAdapterTests(unittest.TestCase):
 def setUp(self):
  self.head='sha256-chain-v2:head-0'
  self.adapter=T0T7Adapter(ledger_head=lambda:self.head)
  self.intent={'actor':'1121 ROOT','verb':'simulate','expect':['a']}
 def test_valid_simulation_stops_before_commit(self):
  r=self.adapter.run(self.intent,PROGRAM)
  self.assertEqual(r.status,'BLOCKED_COMMIT')
  self.assertEqual(r.scratch,{'a':4})
  self.assertEqual(r.committed,['a'])
  self.assertEqual(r.abort['code'],'AUTHORITY_UNVERIFIED')
  self.assertIn('T5:CANDIDATE_VALIDATED',r.stages)
  self.assertEqual(r.ledger_head_before,r.ledger_head_after)
 def test_unknown_actor_denied(self):
  r=self.adapter.run({**self.intent,'actor':'stranger'},PROGRAM)
  self.assertEqual(r.status,'ABORTED')
  self.assertEqual(r.abort['code'],'ACTOR_UNKNOWN')
 def test_source_actor_must_match_request_actor(self):
  source=':theta 00777\n:actor operator\npush 4\nstore a\ncommit a\nhalt\n'
  r=self.adapter.run(self.intent,source)
  self.assertEqual(r.abort['code'],'THETA_ACTOR_MISMATCH')
 def test_mutation_verb_denied(self):
  r=self.adapter.run({**self.intent,'verb':'run'},PROGRAM)
  self.assertEqual(r.abort['code'],'POLICY_DENY')
 def test_output_mismatch_denied(self):
  r=self.adapter.run({**self.intent,'expect':['other']},PROGRAM)
  self.assertEqual(r.abort['code'],'OUTPUT_SET_MISMATCH')
 def test_principle_required_when_theta_declared(self):
  source=':theta NOT-00777\n:actor 1121 ROOT\npush 4\nstore a\ncommit a\nhalt\n'
  r=self.adapter.run(self.intent,source)
  self.assertEqual(r.abort['code'],'THETA_PRINCIPLE_MISSING')
 def test_head_change_detected(self):
  calls=[0]
  def moving_head():
   calls[0]+=1
   return 'head-a' if calls[0]==1 else 'head-b'
  r=T0T7Adapter(ledger_head=moving_head).run(self.intent,PROGRAM)
  self.assertEqual(r.abort['code'],'LEDGER_HEAD_CHANGED')
 def test_bad_expect_shape(self):
  r=self.adapter.run({**self.intent,'expect':'a'},PROGRAM)
  self.assertEqual(r.abort['code'],'EXPECT_INVALID')

if __name__=='__main__':unittest.main(verbosity=2)
