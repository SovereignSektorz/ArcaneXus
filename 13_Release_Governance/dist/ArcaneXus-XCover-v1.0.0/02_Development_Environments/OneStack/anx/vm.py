"""Deterministic OneStack VM. Scratch-only; no persistence or host effects."""
import hashlib
from dataclasses import dataclass,field
from . import opcodes
from .opcodes import Op
MAX_STEPS_DEFAULT=4096
STACK_MAX=256
class VMStatus:
 VERIFIED="VERIFIED"; UNVERIFIED="UNVERIFIED"; STEP_LIMIT="STEP_LIMIT"; STACK_FAULT="STACK_FAULT"; JUMP_FAULT="JUMP_FAULT"
@dataclass
class Result:
 status:str; scratch:dict; committed:list=field(default_factory=list); steps:int=0; trace:list=field(default_factory=list)
 @property
 def ok(self):return self.status==VMStatus.VERIFIED
 def scratch_digest(self):
  body="\n".join(f"{k}={self.scratch[k]}" for k in sorted(self.scratch))
  return hashlib.sha256(body.encode()).hexdigest()
def run(program,scratch=None,max_steps=MAX_STEPS_DEFAULT):
 if not isinstance(max_steps,int) or max_steps<1:raise ValueError("max_steps must be positive")
 pad=dict(scratch or {}); stack=[]; loops=[]; committed=[]; trace=[]; verified=False; steps=0; pc=0; words=program.words; expected=program.digest
 def fault(s):return Result(s,pad,committed,steps,trace)
 while True:
  if steps>=max_steps:return fault(VMStatus.STEP_LIMIT)
  if not 0<=pc<len(words):return fault(VMStatus.JUMP_FAULT)
  op,_flags,arg,operand=opcodes.decode(words[pc]); steps+=1
  try:name=operand.decode("utf-8","strict")
  except UnicodeDecodeError:return fault(VMStatus.STACK_FAULT)
  if op is Op.NOOP:pc+=1
  elif op is Op.PUSH:
   if len(stack)>=STACK_MAX:return fault(VMStatus.STACK_FAULT)
   if operand:value=int.from_bytes(operand[:8].ljust(8,b"\\0"),"big",signed=True)
   else:value=arg
   stack.append(value);pc+=1
  elif op in (Op.ADD,Op.MUL):
   if len(stack)<2:return fault(VMStatus.STACK_FAULT)
   b=stack.pop();a=stack.pop();v=a+b if op is Op.ADD else a*b
   if not -(2**63)<=v<2**63:return fault(VMStatus.STACK_FAULT)
   stack.append(v);pc+=1
  elif op is Op.READ:
   if len(stack)>=STACK_MAX:return fault(VMStatus.STACK_FAULT)
   stack.append(pad.get(name,0));pc+=1
  elif op is Op.STORE:
   if not stack:return fault(VMStatus.STACK_FAULT)
   pad[name]=stack.pop();pc+=1
  elif op is Op.COMMIT:
   if name not in pad:pad[name]=stack.pop() if stack else 0
   if name not in committed:committed.append(name)
   pc+=1
  elif op is Op.LOOP:
   if loops and loops[-1][0]==pc:
    start,count=loops.pop();count-=1
    if count>0:loops.append((start,count));pc=start+1
    else:pc+=1
   else:
    if len(loops)>=64:return fault(VMStatus.STACK_FAULT)
    if arg>0:loops.append((pc,arg))
    pc+=1
  elif op is Op.JUMP:pc=arg
  elif op is Op.VERIFY:
   verified=opcodes.digest(words)==expected;trace.append(f"VERIFY {'pass' if verified else 'fail'}@{pc}");pc+=1
  elif op is Op.HALT:
   trace.append(f"HALT@{pc}");return Result(VMStatus.VERIFIED if verified else VMStatus.UNVERIFIED,pad,committed,steps,trace)
  else:return fault(VMStatus.UNVERIFIED)
