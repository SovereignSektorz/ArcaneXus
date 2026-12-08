#!/usr/bin/env python3
"""ArcaneXus rootless XCover control plane. Proposals never authorize execution."""
from __future__ import annotations
import argparse, hashlib, json, os, platform, socket, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path.home() / "ArcaneXus"
SPEC = ROOT / "00_Void" / "UNIFIED_REALITY_SPEC.md"
STATE = ROOT / "05_Runtime" / "state.json"
LEDGER = ROOT / "06_Ledger" / "events.jsonl"
GUIDE = ROOT / "01_Systems_Architecture" / "XCover_Dell_Termux_Tutorial.md"
SSH_DIR = Path.home() / ".ssh"
SSH_CONFIG = SSH_DIR / "config"
SSH_KEY = SSH_DIR / "arcanexus_xcover_ed25519"

def now():
    return datetime.now(timezone.utc).isoformat()

def load_state():
    if STATE.exists():
        try:
            return json.loads(STATE.read_text())
        except Exception:
            pass
    return {"schema":1,"authority":"UNVERIFIED","write_gate":"LOCKED_REVIEW_REQUIRED","policy":"REVIEW","node":"XCover","created":now()}

def save_state(s):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(s, indent=2) + "\n")
    tmp.replace(STATE)

def event(kind, details):
    # Sole canonical ledger writer. Refuse every append if prior evidence fails verification.
    import sys
    ledger_module = str(LEDGER.parent)
    if ledger_module not in sys.path:
        sys.path.insert(0, ledger_module)
    import chain as ledger_chain
    return ledger_chain.append_event(kind, details, LEDGER)

def status(_=None):
    s = load_state()
    print("ARCANEXUS :: XCover")
    print(f"Root:          {ROOT}")
    print(f"Runtime:       {Path(__file__).resolve()}")
    print(f"Platform:      {platform.platform()} ({platform.machine()})")
    print(f"Python:        {platform.python_version()}")
    print(f"Master spec:   {'PRESENT' if SPEC.is_file() else 'MISSING'}")
    print(f"Authority:     {s.get('authority','UNVERIFIED')}")
    print(f"Policy:        {s.get('policy','REVIEW')}")
    print(f"Write gate:    {s.get('write_gate','LOCKED_REVIEW_REQUIRED')}")
    print("Execution:     DISABLED (no verified capability grant)")
    print(f"Dell SSH:      {'CONFIGURED' if ssh_configured() else 'NOT CONFIGURED'}")

def shutil_which(name):
    from shutil import which
    return which(name)

def diagnose(_=None):
    checks = [
        ("workspace",ROOT.is_dir()), ("master_spec",SPEC.is_file()),
        ("runtime_state",STATE.is_file()), ("ledger",LEDGER.is_file()),
        ("python",sys.version_info >= (3,9)), ("ssh_client",bool(shutil_which("ssh"))),
        ("tmux",bool(shutil_which("tmux"))), ("tutorial",GUIDE.is_file()),
    ]
    for name,ok in checks:
        print(f"{'PASS' if ok else 'MISSING/REVIEW'}  {name}")
    print("Software checks do not establish physical or sensor truth.")

def verify(_=None):
    problems = []
    if not SPEC.is_file(): problems.append("authoritative UNIFIED_REALITY_SPEC.md is absent")
    if not STATE.is_file(): problems.append("runtime state has not been initialized")

    # Listener checks cover only services with verified source entrypoints.
    required_listeners = (("MorningStar API", 1121), ("Ollama", 11434), ("SSH loopback", 2222))
    for label, port in required_listeners:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=1.0):
                print(f"PASS  listener {label} 127.0.0.1:{port}")
        except OSError as exc:
            problems.append(f"{label} listener missing on 127.0.0.1:{port} ({exc.__class__.__name__})")

    # These planned ports have no verified listener implementation in this checkout.
    for port in (1124, 1125, 1127, 1128, 1131):
        print(f"NOT_IMPLEMENTED  planned port {port} (no verified service entrypoint)")

    if problems:
        print("VERIFY: REVIEW_REQUIRED")
        for p in problems: print(f"- {p}")
        return 2
    print("VERIFY: STRUCTURE_AND_LISTENERS_PRESENT; authority still requires explicit validation")
    return 0

def max_audit(_=None):
    audit = ROOT / "99_Reports" / "max_artifact_audit.py"
    if not audit.is_file():
        print("MAX audit script missing:", audit)
        return 2
    return subprocess.call([sys.executable, str(audit)])

def loom(_=None):
    weaver = ROOT / "07_Mind" / "loom_weaver.py"
    if not weaver.is_file():
        print("Loom Weaver module missing:", weaver)
        return 2
    return subprocess.call([sys.executable, str(weaver)])

def remaining_subsystems(args=None):
    module_dir = ROOT / "02_Development_Environments" / "RemainingSubsystems"
    if str(module_dir) not in sys.path:
        sys.path.insert(0, str(module_dir))
    from remaining_subsystems import AstTagGuard, CoupledSimulatorSuite
    action = getattr(args, "subsystem_action", None) if args is not None else None
    if action == "ast-selftest":
        clean = AstTagGuard.scan_source("system_name = 'ArcaneXus'")[0]
        blocked = not AstTagGuard.scan_source("harvester = 'legacy'")[0]
        print(json.dumps({"clean_pass": clean, "legacy_blocked": blocked}, indent=2))
        return 0 if clean and blocked else 1
    if action == "sim":
        report = CoupledSimulatorSuite(seed=1121).run_all()
        out = ROOT / "99_Reports" / "sim_01_08_report.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(report, indent=2) + "\n")
        tmp.replace(out)
        print(json.dumps({"all_passed": report["all_passed"], "sha256": report["sha256"], "report": str(out)}, indent=2))
        return 0 if report["all_passed"] else 1
    print("Choose: ax subsystems sim | ax subsystems ast-selftest")
    return 2

def familiar(args=None):
    engine = ROOT / "05_Runtime" / "familiar_engine.py"
    if not engine.is_file():
        print("Familiar proposal boundary missing:", engine)
        return 2
    raw = getattr(args, "proposal_json", None) if args is not None else None
    if not raw:
        raw = input('Proposal JSON (command_id, args, scope, reason): ').strip()
    if not raw:
        print("No proposal supplied.")
        return 2
    return subprocess.call([sys.executable, str(engine), raw])

def ledger(_=None):
    if not LEDGER.exists():
        print("Ledger empty.")
        return
    for line in LEDGER.read_text().splitlines()[-30:]:
        print(line)

def init(_=None):
    s = load_state()
    save_state(s)
    event("NODE_INITIALIZED",{"node":"XCover","authority":"UNVERIFIED","write_gate":"LOCKED_REVIEW_REQUIRED"})
    print(f"Initialized state at {STATE}")
    print("Execution remains disabled.")

def ssh_configured():
    if not SSH_CONFIG.exists():
        return False
    try:
        data = SSH_CONFIG.read_text()
        return "Host dell" in data and "HostName " in data and "User " in data
    except Exception:
        return False

def dell_setup(_=None):
    print("DELL SSH PAIRING SETUP")
    print("Enter the Dell's current LAN IP or DNS name. Do not use an old IP unless verified.")
    host = input("Dell hostname/IP: ").strip()
    if not host or any(c.isspace() for c in host):
        print("Cancelled: hostname/IP is required.")
        return 2
    user = input("Dell Linux username: ").strip()
    if not user or any(c.isspace() for c in user):
        print("Cancelled: Linux username is required.")
        return 2
    SSH_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
    existing = SSH_CONFIG.read_text() if SSH_CONFIG.exists() else ""
    lines = existing.splitlines()
    filtered = []
    skip = False
    for line in lines:
        if line.strip().lower() == "host dell":
            skip = True
            continue
        if skip and line and not line[0].isspace():
            skip = False
        if not skip:
            filtered.append(line)
    block = [
        "Host dell", f"    HostName {host}", f"    User {user}",
        f"    IdentityFile {SSH_KEY}", "    IdentitiesOnly yes",
        "    ServerAliveInterval 30", "    ServerAliveCountMax 3",
        "    ConnectTimeout 8",
    ]
    content = "\n".join(filtered).rstrip()
    if content: content += "\n\n"
    content += "\n".join(block) + "\n"
    tmp = SSH_CONFIG.with_suffix(".tmp")
    tmp.write_text(content)
    os.chmod(tmp,0o600)
    tmp.replace(SSH_CONFIG)
    event("DELL_SSH_TARGET_CONFIGURED",{"host":host,"user":user,"alias":"dell"})
    print(f"Saved SSH alias dell in {SSH_CONFIG}")
    print("Next: ax dell keygen, then install the public key on the Dell.")
    return 0

def dell_keygen(_=None):
    if SSH_KEY.exists():
        print(f"Key already exists: {SSH_KEY}")
        print(f"Public key: {SSH_KEY}.pub")
        return 0
    SSH_DIR.mkdir(mode=0o700,parents=True,exist_ok=True)
    cmd = ["ssh-keygen","-t","ed25519","-a","64","-f",str(SSH_KEY),"-C","arcanexus-xcover"]
    print("Creating an Ed25519 SSH key. You will be prompted for an optional passphrase.")
    return subprocess.call(cmd)

def dell_connect(_=None):
    if not ssh_configured():
        print("Dell target not configured. Run: ax dell setup")
        return 2
    if not SSH_KEY.exists():
        print("SSH key missing. Run: ax dell keygen")
        return 2
    return subprocess.call(["ssh","-t","dell","bash -lc 'hostname; uname -a; uptime; exec bash -l'"])

def dell_copy_key(_=None):
    if not ssh_configured():
        print("Run: ax dell setup")
        return 2
    pub = Path(str(SSH_KEY)+".pub")
    if not pub.exists():
        print("Run: ax dell keygen")
        return 2
    print("Copy this complete public-key line to the Dell user's ~/.ssh/authorized_keys:")
    print(pub.read_text().strip())
    print("On Dell: chmod 700 ~/.ssh && chmod 600 ~/.ssh/authorized_keys")
    return 0

def tutorial(_=None):
    if GUIDE.is_file():
        print(GUIDE.read_text())
    else:
        print("Tutorial file missing. Expected:", GUIDE)

def menu(_=None):
    actions = {
        "1":("Status",status), "2":("Diagnostics",diagnose),
        "3":("Verification",verify), "4":("Dell setup",dell_setup),
        "5":("Dell SSH key",dell_keygen), "6":("Show public key for Dell",dell_copy_key),
        "7":("Connect to Dell",dell_connect), "8":("Full tutorial",tutorial),
        "9":("Recent ledger",ledger), "10":("MAX artifact audit",max_audit),
        "11":("Loom Weaver snapshot",loom),
        "12":("Familiar proposal review",familiar),
        "13":("Remaining subsystem suite",remaining_subsystems),
    }
    while True:
        print("\n+----------------------------------+")
        print("|          ARCANEXUS :: AX         |")
        print("+----------------------------------+")
        for k,(label,_) in actions.items(): print(f" {k}. {label}")
        print(" 0. Exit menu")
        choice = input("\nSelect: ").strip()
        if choice == "0":
            print("Menu closed.")
            return 0
        item = actions.get(choice)
        if not item:
            print("Invalid selection.")
            continue
        print()
        try: item[1]()
        except KeyboardInterrupt: print("\nCancelled.")
        input("\nPress ENTER to return to menu...")

def operations_controller(args=None):
    ops_root = ROOT / "03_Operations"
    script = ops_root / "tools" / "ax_ops.py"
    if not script.is_file():
        print("Operations Controller missing:", script)
        return 2
    env = os.environ.copy()
    tools_dir = str(script.parent)
    env["PYTHONPATH"] = tools_dir + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    command = [sys.executable, str(script), "--root", str(ROOT)]
    if getattr(args, "json", False): command.append("--json")
    if getattr(args, "write_report", False): command.append("--write-report")
    return subprocess.call(command, env=env)

def action_policy(args=None):
    script = ROOT / "03_Operations" / "tools" / "ax_policy.py"
    if not script.is_file():
        print("Action policy module missing:", script)
        return 2
    command = [sys.executable, str(script), getattr(args, "policy_command", "list")]
    action = getattr(args, "action", None)
    if action: command.append(action)
    if getattr(args, "json", False): command.append("--json")
    return subprocess.call(command)

def mobile_throne(args=None):
    module_root = ROOT / "02_Development_Environments" / "MobileThrone"
    if not (module_root / "canon_mobile" / "cli.py").is_file():
        print("Mobile Throne module missing:", module_root)
        return 2
    env = os.environ.copy()
    env["PYTHONPATH"] = str(module_root) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    argv = list(getattr(args, "throne_args", []) or ["status"])
    return subprocess.call([sys.executable, "-m", "canon_mobile.cli", *argv], env=env)

def main():
    p = argparse.ArgumentParser(prog="ax",description="ArcaneXus rootless XCover control plane")
    sub = p.add_subparsers(dest="cmd")
    commands = [
        ("status",status,"Show verified local state"), ("diagnose",diagnose,"Check workspace and tools"),
        ("verify",verify,"Verify required architecture files"), ("ledger",ledger,"Show recent audit events"),
        ("init",init,"Initialize safe local state"), ("menu",menu,"Open interactive ArcaneXus menu"),
        ("tutorial",tutorial,"Show the XCover-to-Dell tutorial"),
        ("max-audit",max_audit,"Audit ArcaneXus MAX artifact presence"),
        ("loom",loom,"Build read-only unified state snapshot"),
        ("familiar",familiar,"Validate a bounded proposal without executing it"),
        ("ops",operations_controller,"Run read-only operations inventory"),
        ("policy",action_policy,"Classify action risk; does not authorize execution"),
        ("throne",mobile_throne,"Mobile Throne signed-chain verifier and scope guard"),
    ]
    for name,fn,helptext in commands:
        q = sub.add_parser(name,help=helptext)
        q.set_defaults(fn=fn)
    sub.choices["familiar"].add_argument("proposal_json", nargs="?", help="Proposal JSON object")
    sub.choices["ops"].add_argument("--json", action="store_true", help="print machine-readable report")
    sub.choices["ops"].add_argument("--write-report", action="store_true", help="write a timestamped local report")
    sub.choices["policy"].add_argument("policy_command", nargs="?", choices=["list", "check"], default="list")
    sub.choices["policy"].add_argument("action", nargs="?")
    sub.choices["policy"].add_argument("--json", action="store_true")
    sub.choices["throne"].add_argument("throne_args", nargs=argparse.REMAINDER)
    rs = sub.add_parser("subsystems", help="Run safe remaining-subsystem checks")
    rs_sub = rs.add_subparsers(dest="subsystem_action")
    for action, helptext in [("sim", "Run deterministic SIM-01..08 and write report"),
                             ("ast-selftest", "Run AST retired-moniker guard self-test")]:
        q = rs_sub.add_parser(action, help=helptext)
        q.set_defaults(fn=remaining_subsystems)
    d = sub.add_parser("dell",help="Dell SSH pairing and operations")
    ds = d.add_subparsers(dest="dell_cmd")
    for name,fn,helptext in [
        ("setup",dell_setup,"Configure the Dell SSH target"),
        ("keygen",dell_keygen,"Create an XCover SSH key"),
        ("copy-key",dell_copy_key,"Display public key for Dell installation"),
        ("connect",dell_connect,"Connect to Dell"),
    ]:
        q = ds.add_parser(name,help=helptext)
        q.set_defaults(fn=fn)
    a = p.parse_args()
    if not a.cmd: return menu()
    if not hasattr(a,"fn"):
        p.print_help()
        return 0
    result = a.fn(a)
    return result if isinstance(result,int) else 0

if __name__ == "__main__":
    raise SystemExit(main())
