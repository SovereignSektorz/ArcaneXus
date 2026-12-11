import argparse, json, os, pathlib, subprocess, sys, urllib.request
URL = "http://127.0.0.1:11434/api/chat"
MODELS = {"fast": "ax-fast", "coder": "ax-coder", "brain": "ax-brain"}
TOOLS = [
  {"type": "function", "function": {"name": "run_cmd", "description": "Run a bash command in Termux", "parameters": {"type": "object", "properties": {"cmd": {"type": "string"}}, "required": ["cmd"]}}},
  {"type": "function", "function": {"name": "read_file", "description": "Read a text file", "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}}},
  {"type": "function", "function": {"name": "write_file", "description": "Write text to a file", "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "content": {"type": "string"}}, "required": ["path", "content"]}}},
  {"type": "function", "function": {"name": "list_dir", "description": "List files in a directory", "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}}},
  {"type": "function", "function": {"name": "node_status", "description": "Check uptime, runsv services, and local ports", "parameters": {"type": "object", "properties": {}}}}
]
def exec_tool(name, args, auto_yes):
    if name == "read_file":
        p = pathlib.Path(os.path.expanduser(args["path"]))
        return p.read_text(errors="replace")[:12000] if p.exists() else f"not found: {p}"
    if name == "list_dir":
        p = pathlib.Path(os.path.expanduser(args.get("path", ".")))
        return "\n".join(sorted(x.name + ("/" if x.is_dir() else "") for x in p.iterdir())[:200]) if p.is_dir() else f"not a dir: {p}"
    if name == "write_file":
        p = pathlib.Path(os.path.expanduser(args["path"]))
        if not auto_yes and input(f"[allow write {p}? y/N] ").strip().lower() != "y": return "denied by user"
        p.parent.mkdir(parents=True, exist_ok=True); p.write_text(args["content"])
        return f"wrote {len(args["content"])} bytes to {p}"
    if name == "run_cmd":
        cmd = args["cmd"]
        if not auto_yes and input(f"[run: {cmd} ? y/N] ").strip().lower() != "y": return "denied by user"
        r = subprocess.run(["bash", "-lc", cmd], capture_output=True, text=True, timeout=30)
        return (r.stdout + r.stderr)[:8000] or f"exit {r.returncode}"
    if name == "node_status":
        s = "uptime; sv status \"$PREFIX/var/service\"/* 2>/dev/null; for p in 1121 1122 1124 1131 11434; do echo -n \"port $p: \"; curl -s -o /dev/null -m 1 -w \"%{http_code}\\n\" \"http://127.0.0.1:$p/\"; done"
        return subprocess.run(["bash", "-lc", s], capture_output=True, text=True, timeout=15).stdout
    return f"unknown tool: {name}"
def chat(model, msgs, auto_yes):
    for _ in range(8):
        req = urllib.request.Request(URL, data=json.dumps({"model": model, "messages": msgs, "tools": TOOLS, "stream": False}).encode(), headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=120) as r: res = json.loads(r.read().decode())
        msg = res.get("message", {}); msgs.append(msg)
        calls = msg.get("tool_calls") or []
        if not calls: return msg.get("content", "")
        for c in calls:
            fn = c["function"]["name"]; args = c["function"].get("arguments") or {}
            if isinstance(args, str): args = json.loads(args)
            print(f"[tool] {fn}({json.dumps(args)})", file=sys.stderr)
            msgs.append({"role": "tool", "content": exec_tool(fn, args, auto_yes)})
    return "(tool limit reached)"
ap = argparse.ArgumentParser()
ap.add_argument("-m", "--model", default="fast")
ap.add_argument("-y", "--yes", action="store_true")
ap.add_argument("prompt", nargs="*")
a = ap.parse_args()
m = MODELS.get(a.model, a.model)
msgs = []
if a.prompt:
    print(chat(m, [{"role": "user", "content": " ".join(a.prompt)}], a.yes))
else:
    print(f"ax_ai [{m}] ready. Type exit to quit.")
    while True:
        try: q = input("> ").strip()
        except EOFError: break
        if not q or q in ("exit", "quit"): break
        msgs.append({"role": "user", "content": q})
        print(chat(m, msgs, a.yes))
