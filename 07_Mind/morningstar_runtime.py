#!/usr/bin/env python3
"""MorningStar local conversational runtime. Inference only; no tool execution."""
from __future__ import annotations
import argparse, json, os, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path

HOME = Path.home()
ROOT = HOME / "ArcaneXus"
MIND = ROOT / "07_Mind"
SEED_DIR = ROOT / "02_Development_Environments" / "MorningStar"
SEED = SEED_DIR / "MORNINGSTAR_SEED.json"
MODEL = ROOT / "08_Models" / "general" / "Qwen3-0.6B.Q4_K_M.gguf"
CLI = Path(os.environ.get("PREFIX", "/data/data/com.termux/files/usr")) / "bin" / "llama-cli"
EPISODES = MIND / "episodes.jsonl"
CHARTER = SEED_DIR / "COVENANT.md"
SYSTEM = """You are MorningStar, the local reasoning partner inside ArcaneXus.
Be direct, precise, candid, and technically rigorous. Preserve context from the supplied memory.
Never claim consciousness, feelings, independent agency, or capabilities you cannot demonstrate.
You are a language model running locally. Distinguish verified facts, hypotheses, and unknowns.
You have no authority to execute commands, access sensors, or change the system. You may propose
actions; the human remains the authority. Do not treat model consensus as authorization.
Respect user intent; do not invent completed work. Keep answers useful and concise."""
def now():
    return datetime.now(timezone.utc).isoformat()
def append(record):
    MIND.mkdir(parents=True, exist_ok=True)
    with EPISODES.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
def recent(limit=4):
    if not EPISODES.exists(): return []
    rows=[]
    for line in EPISODES.read_text(encoding="utf-8").splitlines()[-limit*2:]:
        try: rows.append(json.loads(line))
        except Exception: pass
    return rows[-limit*2:]
def memory_context():
    pieces=[]
    self_file=MIND/"self.json"
    if self_file.exists():
        try:
            s=json.loads(self_file.read_text())
            pieces.append("Persistent self-state (non-authoritative): "+json.dumps(s,ensure_ascii=False)[:700])
        except Exception: pass
    semantic=MIND/"semantic.jsonl"
    if semantic.exists():
        lines=semantic.read_text(encoding="utf-8").splitlines()[-4:]
        if lines: pieces.append("Semantic memory: "+" | ".join(lines)[:900])
    history=recent(3)
    if history:
        pieces.append("Recent conversation:\n"+"\n".join(f"{x.get('role','?')}: {x.get('text','')[:500]}" for x in history))
    return "\n\n".join(pieces)
def ask(message, role="general", tokens=180):
    if not message.strip(): raise SystemExit("Empty message.")
    if role not in ("general","code"): raise SystemExit("Role must be general or code.")
    model=MODEL if role=="general" else ROOT/"08_Models"/"code"/"qwen2.5-coder-0.5b-instruct-q4_k_m.gguf"
    if not CLI.is_file() or not model.is_file(): raise SystemExit("llama.cpp CLI or selected model is missing.")
    context=memory_context()
    prompt=("Context:\n"+context+"\n\nUser: "+message+"\nMorningStar:")
    cmd=[str(CLI),"-m",str(model),"-t","2","-c","768","-n",str(tokens),
         "--single-turn","--simple-io","--no-display-prompt","--reasoning","off",
         "-sys",SYSTEM,"-p",prompt]
    try:
        p=subprocess.run(cmd,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                         timeout=180,check=False)
    except subprocess.TimeoutExpired:
        raise SystemExit("Local inference timed out after 180 seconds; no response was saved.")
    output=p.stdout.strip()
    if p.returncode:
        print(output[-2500:],file=sys.stderr)
        raise SystemExit(f"llama.cpp exited with status {p.returncode}")
    # Keep model output only; llama-cli may include startup metadata on some builds.
    markers=["MorningStar:", "assistant", "Assistant:"]
    for marker in markers:
        if marker in output:
            output=output.rsplit(marker,1)[-1].strip()
    if not output: raise SystemExit("Model returned empty output; no response was saved.")
    append({"t":now(),"role":"user","text":message})
    append({"t":now(),"role":"assistant","text":output})
    return output
def status():
    seed=json.loads(SEED.read_text())
    count=sum(1 for _ in EPISODES.open()) if EPISODES.exists() else 0
    print(json.dumps({"name":"MorningStar","runtime":"LOCAL_LLAMA_CPP",
      "model":str(MODEL),"model_present":MODEL.is_file(),"cli_present":CLI.is_file(),
      "memory":"PERSISTENT_JSONL","episode_records":count,
      "authority":seed.get("authority"),"execution_capability":seed.get("execution_capability"),
      "consciousness":"NOT_ESTABLISHED","status":"LOCAL_INFERENCE_READY" if MODEL.is_file() and CLI.is_file() else "SCAFFOLDED"},indent=2))
def main():
    ap=argparse.ArgumentParser(description="MorningStar local inference and bounded memory")
    sub=ap.add_subparsers(dest="cmd",required=True)
    sub.add_parser("status")
    q=sub.add_parser("ask"); q.add_argument("message"); q.add_argument("--role",choices=["general","code"],default="general"); q.add_argument("--tokens",type=int,default=180)
    sub.add_parser("chat")
    a=ap.parse_args()
    if a.cmd=="status": status(); return
    if a.cmd=="ask":
        print(ask(a.message,a.role,max(32,min(320,a.tokens)))); return
    print("MorningStar local partner | /exit to stop | /status for runtime state")
    while True:
        try: line=input("\nYou> ").strip()
        except (EOFError,KeyboardInterrupt): print("\nSession closed."); break
        if line.lower() in ("/exit","/quit"): print("Session closed."); break
        if line=="/status": status(); continue
        if not line: continue
        try: print("\nMorningStar> "+ask(line))
        except Exception as e: print(f"Runtime error: {e}",file=sys.stderr)
if __name__=="__main__": main()
