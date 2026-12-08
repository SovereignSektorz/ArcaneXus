"""Fail-closed T0-T7 governance adapter for the isolated OneStack VM."""
from __future__ import annotations
import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable
from . import ROOT_COORDINATE, PRINCIPLE
from .compiler import compile_source
from .vm import run
from .commit import (
    AuthorityDecision, WriteGateDecision, T6T7Committer,
    T7ProjectionError, ChainV2Store,
)
from .authority import SignedAuthorityEvidenceVerifier

READ_ONLY_VERBS={"status","verify","read","watch","legend","theta"}
SIMULATION_VERBS={"simulate","dry-run"}
KNOWN_ACTORS={ROOT_COORDINATE,"SOV-MS-001","operator","observer"}


@dataclass
class GovernedReceipt:
    status:str
    stages:list[str]=field(default_factory=list)
    abort:dict[str,str]|None=None
    actor:str=""
    program_digest:str=""
    source_hash:str=""
    vm_status:str=""
    scratch:dict[str,int]=field(default_factory=dict)
    committed:list[str]=field(default_factory=list)
    steps:int=0
    ledger_head_before:str|None=None
    ledger_head_after:str|None=None
    commit_receipt:dict[str,Any]|None=None
    projection_receipt:dict[str,Any]|None=None

    def as_dict(self)->dict[str,Any]:
        return {
            "status":self.status,"stages":list(self.stages),"abort":self.abort,
            "actor":self.actor,"program_digest":self.program_digest,
            "source_hash":self.source_hash,"vm_status":self.vm_status,
            "scratch":dict(self.scratch),"committed":list(self.committed),
            "steps":self.steps,"ledger_head_before":self.ledger_head_before,
            "ledger_head_after":self.ledger_head_after,
            "commit_receipt":self.commit_receipt,
            "projection_receipt":self.projection_receipt,
        }


class T0T7Adapter:
    """Simulation is the default. Commits require explicit verifier, gate and adapters."""
    def __init__(self, *, ledger_head:Callable[[],str|None]|None=None,
                 authority_verifier:Callable[[dict],AuthorityDecision]|None=None,
                 write_gate:Callable[[dict],WriteGateDecision]|None=None,
                 committer:T6T7Committer|None=None):
        self._ledger_head=ledger_head or ChainV2Store().head
        self._authority_verifier=authority_verifier or SignedAuthorityEvidenceVerifier()
        self._write_gate=write_gate
        self._committer=committer or T6T7Committer()

    def run(self,intent:dict,source:str)->GovernedReceipt:
        r=GovernedReceipt(status="ABORTED")
        try:
            if not isinstance(intent,dict):
                raise ValueError("intent must be an object")
            actor=intent.get("actor","")
            verb=str(intent.get("verb","simulate")).strip().lower()
            expect=intent.get("expect",[])
            if actor not in KNOWN_ACTORS:
                raise _Abort("T0","ACTOR_UNKNOWN","actor is not recognized")
            if verb not in READ_ONLY_VERBS|SIMULATION_VERBS:
                raise _Abort("T1","POLICY_DENY","only read-only and simulation verbs are enabled")
            if not isinstance(expect,list) or any(not isinstance(x,str) or not x for x in expect):
                raise _Abort("T1","EXPECT_INVALID","expect must be a list of non-empty names")
            r.actor=actor
            r.ledger_head_before=self._ledger_head()
            r.stages.append("T0:INTENT_NORMALIZED")
            r.stages.append("T1:POLICY_SIMULATION_ONLY")
            p=compile_source(source)
            source_actor=ROOT_COORDINATE if p.actor=="SOV-MS-001" else p.actor
            request_actor=ROOT_COORDINATE if actor=="SOV-MS-001" else actor
            if source_actor!=request_actor:
                raise _Abort("T2","THETA_ACTOR_MISMATCH","source actor does not match request actor")
            if p.theta and PRINCIPLE not in p.theta:
                raise _Abort("T2","THETA_PRINCIPLE_MISSING","source does not declare principle 00777")
            if any(len(w)!=88 for w in p.words):
                raise _Abort("T2","INV-BOUND","instruction word is not 88 bytes")
            r.stages.append("T2:THETA_INVARIANTS_PASS")
            r.program_digest=p.digest.hex()
            r.source_hash=p.source_hash
            r.stages.append("T3:COMPILE_AND_VALIDATE")
            result=run(p,intent.get("scratch",{}))
            r.vm_status=result.status
            r.scratch=dict(result.scratch)
            r.committed=list(result.committed)
            r.steps=result.steps
            if not result.ok:
                raise _Abort("T4","VM_"+result.status,"scratch simulation did not verify")
            r.stages.append("T4:SCRATCH_SIMULATION")
            if set(r.committed)!=set(expect):
                raise _Abort("T5","OUTPUT_SET_MISMATCH","actual committed names do not equal declared expected names")
            r.ledger_head_after=self._ledger_head()
            if r.ledger_head_before!=r.ledger_head_after:
                raise _Abort("T5","LEDGER_HEAD_CHANGED","ledger head changed during validation")
            r.stages.append("T5:CANDIDATE_VALIDATED")

            scratch_bytes=json.dumps(r.scratch,sort_keys=True,separators=(",",":")).encode()
            candidate={
                "actor":r.actor,"source_hash":r.source_hash,
                "program_digest":r.program_digest,"scratch":r.scratch,
                "scratch_digest":hashlib.sha256(scratch_bytes).hexdigest(),
                "committed":r.committed,
            }
            if self._authority_verifier is None:
                raise _Abort("T6","AUTHORITY_UNVERIFIED","no machine-verifiable 1121 ROOT evidence verifier is configured")
            authority=self._authority_verifier(intent,candidate)
            expected_txid=T6T7Committer.transaction_id(candidate)
            if (not isinstance(authority,AuthorityDecision) or not authority.verified
                    or authority.subject!="1121 ROOT" or authority.scope!="arcanexus.t6.commit"
                    or not authority.evidence_digest or authority.transaction_id!=expected_txid):
                reason=authority.reason if isinstance(authority,AuthorityDecision) else "verifier returned an invalid result"
                raise _Abort("T6","AUTHORITY_UNVERIFIED",reason or "authority evidence is absent, invalid, or not transaction-bound")
            if self._write_gate is None:
                raise _Abort("T6","WRITE_GATE_LOCKED","no independent write-gate decision is configured")
            gate=self._write_gate(intent)
            if not isinstance(gate,WriteGateDecision) or not gate.open or not gate.policy_id:
                raise _Abort("T6","WRITE_GATE_LOCKED","write gate is closed or invalid")
            if self._committer is None:
                raise _Abort("T6","CHAIN_V2_ADAPTER_MISSING","canonical chain-v2 commit adapter is not configured")

            try:
                committed=self._committer.commit(candidate,authority,gate)
            except T7ProjectionError as exc:
                r.commit_receipt=exc.receipt
                r.ledger_head_after=exc.receipt.get("ledger_head")
                r.stages.append("T6:COMMITTED_CHAIN_V2")
                raise _Abort("T7","SHARED_STATE_PUBLISH_FAILED",str(exc))
            except Exception as exc:
                raise _Abort("T6","COMMIT_FAILED",str(exc))
            r.commit_receipt=committed["t6"]
            r.projection_receipt=committed["t7"]
            r.ledger_head_after=committed["t6"]["ledger_head"]
            r.stages.append("T6:COMMITTED_CHAIN_V2")
            r.stages.append("T7:SHARED_STATE_COMMITTED")
            r.status="COMMITTED"
        except _Abort as exc:
            r.abort={"stage":exc.stage,"code":exc.code,"reason":exc.reason}
            r.stages.append(exc.stage+":"+exc.code)
            r.status="BLOCKED_COMMIT" if exc.stage in ("T6","T7") else "ABORTED"
        except Exception as exc:
            r.abort={"stage":"T0-T5","code":"VALIDATION_ERROR","reason":str(exc)}
            r.stages.append("T0-T5:VALIDATION_ERROR")
            r.status="ABORTED"
        return r


class _Abort(Exception):
    def __init__(self,stage:str,code:str,reason:str):
        super().__init__(reason)
        self.stage=stage
        self.code=code
        self.reason=reason
