"""Deterministic, bounded SovScript-to-OneStack compiler."""
import hashlib,re
from dataclasses import dataclass,field
from . import opcodes
from .opcodes import Op
IDENT=re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,79}$")
MNEMONICS={x.name.lower():x for x in Op}
TEXTUAL={Op.PUSH,Op.READ,Op.STORE,Op.COMMIT}
NUMERIC={Op.LOOP,Op.JUMP}
class CompileError(ValueError): pass
@dataclass
class Program:
 words:list; source:str; source_hash:str; theta:list=field(default_factory=list); actor:str="1121 ROOT"
 @property
 def digest(self): return opcodes.digest(self.words)
 def __len__(self): return len(self.words)
def _parse_line(n,raw):
 line=raw.split("#",1)[0].strip()
 if not line:return None
 p=line.split(None,1); mnemonic=p[0].lower(); text=p[1].strip() if len(p)>1 else ""
 if mnemonic not in MNEMONICS: raise CompileError(f"line {n}: unknown mnemonic {mnemonic!r}")
 op=MNEMONICS[mnemonic]
 if op in NUMERIC:
  if not text: raise CompileError(f"line {n}: {mnemonic} needs numeric operand")
  try: value=int(text,0)
  except ValueError: raise CompileError(f"line {n}: invalid integer {text!r}") from None
  if not 0<=value<=65535: raise CompileError(f"line {n}: operand outside uint16")
  return op,value,b""
 if op in TEXTUAL:
  if not text: raise CompileError(f"line {n}: {mnemonic} needs operand")
  if op is Op.PUSH:
   if text.startswith('"') and text.endswith('"') and len(text)>=2:return op,0,text[1:-1].encode()
   try:value=int(text,0)
   except ValueError:return op,0,text.encode()
   if not 0<=value<=65535:raise CompileError(f"line {n}: PUSH outside uint16")
   return op,value,b""
  if not IDENT.fullmatch(text):raise CompileError(f"line {n}: invalid identifier {text!r}")
  return op,0,text.encode("ascii")
 if text:raise CompileError(f"line {n}: {mnemonic} takes no operand")
 return op,0,b""
def compile_source(source):
 theta=[]; actor="1121 ROOT"; words=[]
 for n,raw in enumerate(source.splitlines(),1):
  s=raw.strip()
  if s.startswith(":theta"):theta.append(s[6:].strip());continue
  if s.startswith(":actor"):actor=s[6:].strip() or actor;continue
  item=_parse_line(n,raw)
  if item:
   op,arg,operand=item; words.append(opcodes.encode(op,arg=arg,operand=operand))
 if not words:raise CompileError("empty program")
 if words[-1][0]!=int(Op.HALT):raise CompileError("program must terminate with halt")
 if len(words)<2 or words[-2][0]!=int(Op.VERIFY):words.insert(len(words)-1,opcodes.encode(Op.VERIFY))
 return Program(words,source,hashlib.sha256(source.encode()).hexdigest(),theta,actor)
def compile_file(path):
 with open(path,encoding="utf-8") as f:return compile_source(f.read())
