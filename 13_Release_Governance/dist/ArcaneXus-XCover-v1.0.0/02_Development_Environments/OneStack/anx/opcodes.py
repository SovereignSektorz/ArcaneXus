"""Recovered OneStack 88-byte instruction word."""
import hashlib, struct
from enum import IntEnum
WORD=88
OPERAND_MAX=80
HEADER=struct.Struct(">BBHI")
DIGEST_DOMAIN=b"\x01payload"
class Op(IntEnum):
 NOOP=0x00; PUSH=0x01; ADD=0x02; MUL=0x03; READ=0x04; STORE=0x05; COMMIT=0x06; LOOP=0x07; HALT=0x08; JUMP=0x09; VERIFY=0x0A
class PayloadOverflow(ValueError): pass
def encode(op,arg=0,flags=0,operand=b""):
 op=op if isinstance(op,Op) else Op(op)
 if isinstance(operand,str): operand=operand.encode("utf-8")
 if not isinstance(operand,bytes): raise TypeError("operand must be bytes or str")
 if len(operand)>OPERAND_MAX: raise PayloadOverflow(f"{len(operand)} > {OPERAND_MAX} bytes")
 if not 0<=arg<=65535: raise ValueError("arg outside uint16")
 if not 0<=flags<=255: raise ValueError("flags outside uint8")
 return HEADER.pack(int(op),flags,arg,len(operand))+operand.ljust(OPERAND_MAX,b"\0")
def decode(word):
 if len(word)!=WORD: raise ValueError(f"word must be {WORD} bytes")
 op,flags,arg,length=HEADER.unpack_from(word)
 if length>OPERAND_MAX: raise ValueError("oplen exceeds 80")
 if any(word[8+length:]): raise ValueError("non-zero operand padding")
 return Op(op),flags,arg,word[8:8+length]
def digest(words):
 h=hashlib.sha256(); h.update(DIGEST_DOMAIN)
 for word in words:
  if len(word)!=WORD: raise ValueError("non-88-byte word")
  decode(word); h.update(word)
 return h.digest()
def table(): return {int(op):op.name for op in Op}
