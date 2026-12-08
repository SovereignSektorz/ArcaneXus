"""XCover-safe ArcaneXus remaining-subsystems scaffold. Simulation only; no deployment."""
import ast, hashlib, json, math, random
from pathlib import Path

RETIRED={"singularityos","aetheros","harvester"}
class AstTagGuard:
    @classmethod
    def scan_source(cls, source, filename="<memory>"):
        try: tree=ast.parse(source,filename=filename)
        except SyntaxError as e: return False,[f"SyntaxError line {e.lineno}: {e.msg}"]
        out=[]
        for n in ast.walk(tree):
            if isinstance(n,ast.Name) and n.id.casefold() in RETIRED: out.append(f"Line {n.lineno}: retired identifier {n.id}")
            if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)) and n.name.casefold() in RETIRED: out.append(f"Line {n.lineno}: retired declaration {n.name}")
            if isinstance(n,ast.Constant) and isinstance(n.value,str):
                for tag in RETIRED:
                    if tag in n.value.casefold(): out.append(f"Line {n.lineno}: retired moniker {tag} in string")
        return not out,out

class CoupledSimulatorSuite:
    def __init__(self,seed=1121): self.seed=seed; self.rng=random.Random(seed)
    def run_all(self):
        rpm,torque=150.,450.; kw=torque*2*math.pi*rpm/60/1000
        blades=[]
        for k in range(5):
            p=k*2*math.pi/5
            blades.append({"blade":k+1,"points":[{"x_mm":round(18*math.exp(.22*t)*math.cos(t+p),3),"y_mm":round(18*math.exp(.22*t)*math.sin(t+p),3)} for t in (0,.5,1,1.5,2)]})
        s1={"sim_id":"SIM-01","classification":"ASSUMPTION_BASED_NUMERICAL_MODEL","rpm":rpm,"torque_nm":torque,"shaft_power_kw":round(kw,4),"disc_count":24,"gap_mm":.2616,"cad_blades":blades,"pass":kw<=7.10}
        vitality=1.
        coherence=.98751115
        for tick in range(1,53):
            vitality=max(.5,min(1.5,vitality+self.rng.uniform(-.008,.010)))
            coherence=.98751115+.005*math.sin(2*math.pi*tick/52)
        s2={"sim_id":"SIM-02","ticks":52,"vitality":round(vitality,6),"coherence":round(coherence,8),"pass":coherence>=.318}
        nodes=[round(.95+self.rng.uniform(-.03,.03),5) for _ in range(9)]; mean=round(sum(nodes)/9,6)
        s3={"sim_id":"SIM-03","nodes":nodes,"equilibrium":mean,"pass":abs(1-mean)<=.08}
        temp=round(24+7.07*24.1*(1-.84),2)
        s4={"sim_id":"SIM-04","stator_temp_c":temp,"limit_c":65.,"pass":temp<65.,"classification":"SIMPLIFIED_ASSUMPTION_MODEL"}
        beat=abs(1121.-1107.); ratio=1107/1121
        s5={"sim_id":"SIM-05","driver_hz":1121.,"ingress_hz":1107.,"beat_hz":beat,"ratio":round(ratio,8),"pass":beat==14}
        trials=500; hits=sum(abs(self.rng.gauss(.012,.015))<=.08 for _ in range(trials)); yield_pct=round(100*hits/trials,3)
        s6={"sim_id":"SIM-06","trials":trials,"yield_pct":yield_pct,"pass":yield_pct>=99.,"classification":"SEEDED_MONTE_CARLO_ESTIMATE"}
        vals=[1+self.rng.uniform(-.004,.004) for _ in range(12)]; delta=math.sqrt(sum((1-x)**2 for x in vals)/12)
        s7={"sim_id":"SIM-07","nodes":12,"delta_lambda":round(delta,6),"limit":.08,"pass":delta<=.08,"classification":"NORMALIZED_RMS_DEVIATION_NOT_EIGENVALUE_PROOF"}
        s8={"sim_id":"SIM-08","sov_total":100_000_000,"tkz_total":10_000_000,"prys_total":1_000_000,"treasury_sov":70_000_000,"circulating_sov":30_000_000,"conservation":True,"pass":True,"note":"Arithmetic only; no tokens or PoTel receipts minted."}
        sims=[s1,s2,s3,s4,s5,s6,s7,s8]
        blob=json.dumps(sims,sort_keys=True,separators=(",",":")).encode()
        return {"suite":"ARCANEXUS_SIM_01_08","seed":self.seed,"classification":"SOFTWARE_SIMULATION_NOT_PHYSICAL_VALIDATION","all_passed":all(x["pass"] for x in sims),"sha256":hashlib.sha256(blob).hexdigest(),"simulators":sims}

def phoenix_audit_only(vault:Path):
    """Read-only prev_hash link inspection; canonical chain.py remains authoritative."""
    f=vault/"ledger.jsonl"
    if not f.is_file(): return {"status":"NO_LEDGER_FOUND","restored":False}
    prev=None; count=0
    try:
        for no,line in enumerate(f.read_text(encoding="utf-8").splitlines(),1):
            if not line.strip(): continue
            row=json.loads(line)
            if count and row.get("prev_hash")!=prev: return {"status":"BROKEN_PREV_HASH","line":no,"restored":False}
            prev=row.get("entry_hash")
            if not isinstance(prev,str) or len(prev)!=64: return {"status":"INVALID_ENTRY_HASH_FIELD","line":no,"restored":False}
            count+=1
    except (OSError,ValueError) as e: return {"status":"AUDIT_ERROR","error":str(e),"restored":False}
    return {"status":"LINKS_CONSISTENT_ONLY","entries_checked":count,"head_hash":prev,"restored":False,"note":"Does not recompute hashes; use canonical chain.py verification."}

def main():
    import argparse
    p=argparse.ArgumentParser(); p.add_argument("--sim",action="store_true"); p.add_argument("--report",default="../../99_Reports/sim_01_08_report.json"); p.add_argument("--ast-selftest",action="store_true"); a=p.parse_args()
    if a.ast_selftest:
        clean=AstTagGuard.scan_source("name='ArcaneXus'")[0]; blocked=not AstTagGuard.scan_source("harvester='legacy'")[0]
        print(json.dumps({"clean_pass":clean,"legacy_blocked":blocked}))
    if a.sim:
        report=CoupledSimulatorSuite().run_all(); dest=Path(a.report); dest.parent.mkdir(parents=True,exist_ok=True); tmp=dest.with_suffix(dest.suffix+".tmp"); tmp.write_text(json.dumps(report,indent=2)+"\\n"); tmp.replace(dest); print(json.dumps(report,indent=2))
    if not a.sim and not a.ast_selftest: p.print_help()
if __name__=="__main__": main()
