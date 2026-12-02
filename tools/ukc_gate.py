#!/usr/bin/env python3
"""Strict 11-field UKC validator and append-only per-volume SHA-256 chain."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, re
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'04_Research_Library'/'Universal_Knowledge_Compendium'
FIELDS=('entry_id','volume_id','title','epistemic_tier','domain_discipline','claim_statement','evidence_basis','subsystem_binding','operational_boundary','provenance_hash','last_verified_utc')
ID_RE=re.compile(r'^urn:anx:ukc:vol(\d{2}):[a-z0-9][a-z0-9-]*:\d{4,}$')
VOL={x['volume_id']:x for x in json.loads((BASE/'MASTER_INDEX.json').read_text())['volumes']}
class GateError(ValueError): pass
def canonical_hash(entry,prev_hash):
    payload={k:entry[k] for k in FIELDS[:9]}
    payload['prev_hash']=prev_hash
    raw=json.dumps(payload,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
    return hashlib.sha256(raw).hexdigest()
def validate(entry):
    if not isinstance(entry,dict) or set(entry)!=set(FIELDS): raise GateError('entry must contain exactly the 11 required fields')
    for k in FIELDS:
        if k!='operational_boundary' and (not isinstance(entry[k],str) or not entry[k].strip()): raise GateError(f'{k} must be a non-empty string')
    if not isinstance(entry['operational_boundary'],dict): raise GateError('operational_boundary must be an object')
    m=ID_RE.fullmatch(entry['entry_id'])
    if not m or int(m.group(1))<1 or int(m.group(1))>30: raise GateError('entry_id must be a valid VOL-01..VOL-30 URN')
    vol=VOL.get(entry['volume_id'])
    if not vol: raise GateError('unknown volume_id')
    if int(m.group(1))!=int(entry['volume_id'][-2:]): raise GateError('entry_id volume does not match volume_id')
    tier=entry['epistemic_tier']
    if tier not in ('E1','E2','E3','E4','E5') or tier not in vol['allowed_tiers']: raise GateError('tier is not permitted for this volume')
    if not re.fullmatch(r'DISC-(0[1-9]|10)|FRONTIER-[1-3]',entry['domain_discipline']): raise GateError('invalid domain_discipline')
    if not re.fullmatch(r'SUB-(0[1-9]|1[0-9])|LAYER-(0[1-9]|1[0-6])',entry['subsystem_binding']): raise GateError('invalid subsystem_binding')
    b=entry['operational_boundary']
    if b.get('allow_hardware_actuation',False) or b.get('allow_potel_minting',False):
        if tier!='E1': raise GateError('only E1 may request actuation or PoTel; runtime authorization remains separately required')
    if tier in ('E4','E5'):
        if b.get('allow_hardware_actuation',False) or b.get('allow_potel_minting',False): raise GateError('E4/E5 hardware and PoTel isolation')
        if any(s in ('T2','T3','T4','T5','T6','T7') for s in b.get('commit_pipeline_stages',[])): raise GateError('E4/E5 restricted to T0/T1; no commit or execution stages')
    if tier in ('E2','E3') and (b.get('allow_hardware_actuation',False) or b.get('allow_potel_minting',False)): raise GateError('E2/E3 cannot actuate hardware or mint PoTel')
    if not re.match(r'^\d{4}-\d{2}-\d{2}T.*Z\|[^|\s]+$',entry['last_verified_utc']): raise GateError('last_verified_utc must be ISO-8601 UTC|node-signature')
    if not re.fullmatch(r'[0-9a-f]{64}',entry['provenance_hash']): raise GateError('provenance_hash must be lowercase SHA-256 hex')
    return True
def verify_volume(path):
    prev='0'*64; count=0
    for n,line in enumerate(path.read_text(encoding='utf-8').splitlines(),1):
        if not line.strip(): continue
        e=json.loads(line); validate(e)
        expected=canonical_hash(e,prev)
        if e['provenance_hash']!=expected: raise GateError(f'{path.name}:{n}: hash-chain mismatch')
        prev=e['provenance_hash']; count+=1
    return count,prev
def append_entry(entry,base=BASE):
    validate(entry)
    vol=VOL[entry['volume_id']]; d=base/vol['path']; f=d/'entries.jsonl'
    count,prev=verify_volume(f)
    e=dict(entry); e['provenance_hash']=canonical_hash(e,prev)
    with f.open('a',encoding='utf-8') as out: out.write(json.dumps(e,sort_keys=True,separators=(',',':'),ensure_ascii=False)+'\n'); out.flush()
    return e['provenance_hash']
if __name__=='__main__':
    total=0
    for v in VOL.values():
        n,h=verify_volume(BASE/v['path']/'entries.jsonl'); total+=n
    print(f'UKC_GATE_PASS volumes={len(VOL)} entries={total}'); print('NOTE: zero records ingested; hardware/PoTel writes remain separately disabled.')
