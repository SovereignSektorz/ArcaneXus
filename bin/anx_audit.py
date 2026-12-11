import os, sys, json, socket, shutil, subprocess, importlib.util
from pathlib import Path

home = Path.home()
ax = home / "ArcaneXus"
warns, fails = [], []

print("=== 1. HOST & MEMORY ===")
u = os.uname()
print(f"  {u.nodename} {u.machine} {u.release} (py {sys.version.split()[0]})")
mem = {}
for line in Path("/proc/meminfo").read_text().splitlines():
    k, v = line.split(":", 1)
    mem[k] = v.strip()
for k in ("MemTotal", "MemAvailable", "SwapTotal", "SwapFree"):
    val = mem.get(k, "n/a")
    print(f"  {k}: {val}")
avail_kb = int(mem.get("MemAvailable", "0 kB").split()[0])
if avail_kb and avail_kb < 524288:
    warns.append(f"Low MemAvailable: {avail_kb // 1024} MiB")

print("=== 2. STORAGE ===")
for p in ("/data", "/storage/6E2C-45C2", str(home)):
    if os.path.exists(p):
        try:
            du = shutil.disk_usage(p)
            pct = du.used * 100 // du.total
            print(f"  {p}: {du.free/1e9:.2f} GB free / {du.total/1e9:.2f} GB ({pct}% used)")
            if pct >= 90:
                warns.append(f"Disk high on {p}: {pct}%")
        except OSError as e:
            print(f"  {p}: err {e}")

print("=== 3. PORTS (127.0.0.1) ===")
ports = {1121:"ax-1121",1122:"ax-1122",1124:"ax-1124",1125:"applet",1128:"wiki",1131:"ax-gate",2222:"sshd",8080:"llama-srv",8090:"netboot",11434:"ollama",18121:"rish"}
for p, name in ports.items():
    try:
        with socket.create_connection(("127.0.0.1", p), timeout=0.25):
            st = "OPEN"
    except OSError:
        st = "CLOSED"
    print(f"  :{p:<5} {name:<10} {st}")

print("=== 4. RUNSV ===")
svc_dir = Path(os.environ.get("PREFIX", "/data/data/com.termux/files/usr")) / "var/service"
if svc_dir.exists():
    for s in sorted(svc_dir.iterdir()):
        r = subprocess.run(["sv", "status", str(s)], capture_output=True, text=True, timeout=2)
        print(" ", (r.stdout or r.stderr).strip())
else:
    print("  not in Termux host (proot namespace)")

print("=== 5. BIN SYMLINKS ===")
bin_dir = ax / "bin"
if bin_dir.exists():
    broken = []
    for item in sorted(bin_dir.iterdir()):
        if item.is_symlink() and not item.exists():
            tgt = os.readlink(item)
            broken.append(f"{item.name} -> {tgt}")
    if broken:
        for b in broken:
            print(f"  BROKEN {b}")
            warns.append(f"Broken symlink in bin/: {b}")
    else:
        print("  all bin/ symlinks valid")

print("=== 6. LEDGERS & GATE ===")
ledger = ax / "convergence/ledger.jsonl"
if ledger.exists():
    rows = [json.loads(l) for l in ledger.read_text().splitlines() if l.strip()]
    chain_ok = True
    for i in range(1, len(rows)):
        if rows[i].get("prev_hash") != rows[i-1].get("new_hash"):
            chain_ok = False
            fails.append(f"Hash chain break at index {i}")
    last = rows[-1] if rows else {}
    tk = last.get("tick")
    fc = last.get("file_count")
    dl = last.get("delta_lambda")
    print(f"  convergence/ledger.jsonl: {len(rows)} rows, tick={tk}, files={fc}, delta_lambda={dl}, chain_ok={chain_ok}")
else:
    fails.append("Missing convergence/ledger.jsonl")

cfs = ax / "runtime/converge_fs.py"
if cfs.exists():
    r1 = subprocess.run([sys.executable, str(cfs), "verify_chain", str(ledger)], capture_output=True, text=True, timeout=30)
    r2 = subprocess.run([sys.executable, str(cfs), "--selftest"], capture_output=True, text=True, timeout=30)
    print(f"  converge_fs verify_chain: rc={r1.returncode} {(r1.stdout or r1.stderr).strip().splitlines()[-1:]}")
    print(f"  converge_fs --selftest:   rc={r2.returncode} {(r2.stdout or r2.stderr).strip().splitlines()[-1:]}")
    if r1.returncode != 0:
        fails.append("converge_fs verify_chain failed")
    if r2.returncode != 0:
        fails.append("converge_fs --selftest failed")

truth = ax / "truth/shared_truth.jsonl"
if truth.exists():
    tlines = [l for l in truth.read_text().splitlines() if l.strip()]
    tlast = json.loads(tlines[-1]) if tlines else {}
    tts = tlast.get("ts")
    tkind = tlast.get("kind")
    print(f"  shared_truth.jsonl: {len(tlines)} lines, latest={tts} ({tkind})")
else:
    warns.append("Missing shared_truth.jsonl")

gate = ax / "00_Void/write_gate.json"
print(f"  write_gate.json: {gate.read_text().strip() if gate.exists() else "MISSING"}")

print("=== 7. PYTEST & GIT ===")
if importlib.util.find_spec("pytest"):
    rp = subprocess.run([sys.executable, "-m", "pytest", "-q", str(ax)], capture_output=True, text=True, timeout=120)
    out_line = (rp.stdout or rp.stderr).strip().splitlines()[-1:]
    print(f"  pytest: rc={rp.returncode} {out_line}")
    if rp.returncode != 0:
        fails.append("pytest failed")
else:
    print("  pytest: not installed in this python3")
    warns.append("pytest unavailable in current python3")

if (ax / ".git").exists():
    br = subprocess.run(["git", "-C", str(ax), "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True, text=True).stdout.strip()
    hd = subprocess.run(["git", "-C", str(ax), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    st = subprocess.run(["git", "-C", str(ax), "status", "--short"], capture_output=True, text=True).stdout.splitlines()
    df = subprocess.run(["git", "-C", str(ax), "diff", "--stat"], capture_output=True, text=True).stdout.strip()
    mod = sum(1 for x in st if not x.startswith("??"))
    unt = sum(1 for x in st if x.startswith("??"))
    print(f"  git: {br} @ {hd} (modified={mod}, untracked={unt})")
    if df:
        print(df)

print("=== SUMMARY ===")
print(f"  FAILS={len(fails)} WARNS={len(warns)}")
for f in fails:
    print(f"  [FAIL] {f}")
for w in warns:
    print(f"  [WARN] {w}")
sys.exit(1 if fails else 0)
