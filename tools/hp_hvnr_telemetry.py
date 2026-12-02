#!/usr/bin/env python3
"""Validate licensed-engine output and seal a SIMULATION-only receipt; no solver or actuation."""
from pathlib import Path
import argparse, datetime, hashlib, json, uuid
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'04_Research_Library'/'HP_HVNR_PreBuild'
CONTRACT=json.loads((BASE/'contracts/model_contract.json').read_text())
REQUIRED=set(CONTRACT['required_engine_outputs'])
def sha(b): return hashlib.sha256(b).hexdigest()
def validate(payload):
    if not isinstance(payload,dict): raise ValueError('payload must be a JSON object')
    if payload.get('model_id')!='HP-HVNR': raise ValueError('model_id must be HP-HVNR')
    if payload.get('evidence_class')!='SIMULATION': raise ValueError('only SIMULATION evidence is accepted')
    if payload.get('sensor_observation') is True: raise ValueError('simulated outputs cannot claim sensor observation')
    out=payload.get('outputs')
    if not isinstance(out,dict) or not REQUIRED.issubset(out): raise ValueError('required coupled model outputs are incomplete')
    for k in REQUIRED:
        v=out[k]
        if not isinstance(v,(int,float)) or isinstance(v,bool): raise ValueError(f'{k} must be numeric')
    if out['efficiency_fraction']<0 or out['efficiency_fraction']>1: raise ValueError('efficiency_fraction must be in [0,1]')
    if out['cavitation_number']<CONTRACT['safety_invariants']['cavitation_number_minimum']: raise ValueError('cavitation guard violated')
    if out['torque_nm']>CONTRACT['safety_invariants']['torque_limit_nm']: raise ValueError('torque guard violated')
    if payload.get('engine_license_id','').strip()=='': raise ValueError('engine_license_id required; adapter does not grant a license')
    if payload.get('engine_version','').strip()=='': raise ValueError('engine_version required')
    return True
def seal(payload,out_dir):
    validate(payload)
    raw=json.dumps(payload,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
    receipt={'schema':'anx.potel.simulation-receipt.v1','receipt_id':'urn:anx:hp-hvnr:sim:'+uuid.uuid4().hex,'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'model_id':'HP-HVNR','engine_version':payload['engine_version'],'engine_license_id':payload['engine_license_id'],'evidence_class':'SIMULATION','classification':'SCAFFOLDED_OR_SIMULATED','input_sha256':payload.get('input_sha256'),'output_payload_sha256':sha(raw),'outputs':payload['outputs'],'limits':CONTRACT['safety_invariants'],'hardware_actuation':False,'potel_minting':False,'production_ledger_write':False,'sensor_observation_claim':False,'note':'Local simulation receipt only; not a PoTel token, physical measurement, or production ledger event.'}
    b=json.dumps(receipt,sort_keys=True,indent=2).encode()+b'\n'; out_dir=Path(out_dir); out_dir.mkdir(parents=True,exist_ok=True); p=out_dir/(receipt['receipt_id'].split(':')[-1]+'.json'); p.write_bytes(b); return p,sha(b)
if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('payload'); ap.add_argument('--out',default=str(BASE/'receipts')); a=ap.parse_args()
    data=json.loads(Path(a.payload).read_text()); p,h=seal(data,a.out); print(f'SIMULATION_RECEIPT={p}\nSHA256={h}\nNO_POTEL_MINTED=TRUE')
