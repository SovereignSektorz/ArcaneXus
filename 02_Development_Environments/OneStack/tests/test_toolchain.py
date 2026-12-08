import unittest
from anx.opcodes import Op, WORD, PayloadOverflow, encode, decode, digest, table
from anx.compiler import CompileError, compile_source
from anx.vm import run, VMStatus

class OpcodeTests(unittest.TestCase):
 def test_fixed_word_and_table(self):
  self.assertEqual(len(encode(Op.NOOP)),WORD);self.assertEqual(len(table()),11)
 def test_roundtrip(self):
  self.assertEqual(decode(encode(Op.STORE,operand="counter")),(Op.STORE,0,0,b"counter"))
 def test_operand_limit(self):
  with self.assertRaises(PayloadOverflow):encode(Op.PUSH,operand="x"*81)
  self.assertEqual(len(encode(Op.PUSH,operand="x"*80)),88)
 def test_bad_padding(self):
  w=bytearray(encode(Op.NOOP));w[-1]=1
  with self.assertRaises(ValueError):decode(bytes(w))
 def test_digest_deterministic(self):
  words=[encode(Op.NOOP),encode(Op.HALT)]
  self.assertEqual(digest(words),digest(words))

class CompilerTests(unittest.TestCase):
 def test_verify_injected(self):
  p=compile_source("push 2\npush 3\nadd\nstore total\ncommit total\nhalt\n")
  self.assertEqual(p.words[-2][0],int(Op.VERIFY))
 def test_verify_not_duplicated(self):
  p=compile_source("push 1\nverify\nhalt\n")
  self.assertEqual(sum(w[0]==int(Op.VERIFY) for w in p.words),1)
 def test_missing_halt_rejected(self):
  with self.assertRaises(CompileError):compile_source("push 1\n")
 def test_unknown_opcode_rejected(self):
  with self.assertRaises(CompileError):compile_source("invented\nhalt\n")
 def test_numeric_bounds(self):
  with self.assertRaises(CompileError):compile_source("jump 65536\nhalt\n")
 def test_genesis_compiles(self):
  from pathlib import Path
  p=compile_source((Path(__file__).resolve().parents[1] / "programs/genesis.sov").read_text())
  self.assertEqual(p.actor,"1121 ROOT");self.assertEqual(len(p),11)

class VMTests(unittest.TestCase):
 def test_arithmetic(self):
  p=compile_source("push 2\npush 3\nadd\nstore total\ncommit total\nhalt\n")
  r=run(p);self.assertTrue(r.ok);self.assertEqual(r.scratch["total"],5)
 def test_step_limit(self):
  p=compile_source("noop\njump 0\nhalt\n")
  self.assertEqual(run(p,max_steps=20).status,VMStatus.STEP_LIMIT)
 def test_stack_fault(self):
  self.assertEqual(run(compile_source("add\nhalt\n")).status,VMStatus.STACK_FAULT)
 def test_jump_fault(self):
  self.assertEqual(run(compile_source("jump 99\nhalt\n")).status,VMStatus.JUMP_FAULT)
 def test_verify_corruption(self):
  p=compile_source("push 1\nhalt\n");p.words[-2]=encode(Op.NOOP)
  self.assertEqual(run(p).status,VMStatus.UNVERIFIED)
 def test_input_scratch_is_not_mutated(self):
  source={"x":4};p=compile_source("read x\nstore y\nhalt\n");run(p,source)
  self.assertEqual(source,{"x":4})
 def test_genesis_vm_is_deterministic_and_scratch_only(self):
  from pathlib import Path
  p=compile_source((Path(__file__).resolve().parents[1] / "programs/genesis.sov").read_text())
  result=run(p)
  self.assertTrue(result.ok)
  self.assertEqual(result.scratch["derived"],1120)
  self.assertEqual(result.scratch["root"],1121)
 def test_deterministic(self):
  p=compile_source("push 9\nstore x\ncommit x\nhalt\n")
  self.assertEqual(run(p).scratch_digest(),run(p).scratch_digest())

if __name__=="__main__":unittest.main(verbosity=2)
