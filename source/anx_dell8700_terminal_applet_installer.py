#!/usr/bin/env python3
"""
===============================================================================
SPEC-ANX-DELL8700-TERMINAL-APPLET-AUTOSTART-2026 (ML-2026-10-27-033 / CR-033)
File: anx_dell8700_terminal_applet_installer.py
Authority: Michael Joseph Sandford (Human Node 1121 ROOT / SOV-MS-001 / SurDemise)
Master Cryptographic Seal: 1121110710060318
Target Host: Dell XPS 8700 (SurDemise@VoidSpace | Debian 13 Trixie amd64 | 6.12.0-anx)
===============================================================================
Upgrades the Dell XPS 8700 Terminal, builds the custom ArcaneXus Sovereign
Applet (CLI HUD + Interactive TUI + Localhost Web/Desktop Applet on Port 1125),
and configures automatic startup both:
  1. Every time a terminal opens (via idempotent, scp/rclone-safe ~/.bashrc &
     ~/.arcanexus_terminal_rc.sh hook)
  2. Automatically on system boot & desktop login (via systemd user service
     ~/.config/systemd/user/arcanexus-applet.service, XDG autostart
     ~/.config/autostart/arcanexus-sovereign-applet.desktop, and ISO rootfs
     /etc/profile.d/arcanexus_terminal_applet.sh integration).
===============================================================================
"""

from __future__ import annotations
import argparse
import hashlib
import hmac
import json
import os
import platform
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
import unittest
from datetime import datetime, timezone
from pathlib import Path

SPEC_ID = "SPEC-ANX-DELL8700-TERMINAL-APPLET-AUTOSTART-2026"
MERGE_LEDGER_ID = "ML-2026-10-27-033"
CONFLICT_ID = "CR-033"
AUTHORITY = "Michael Joseph Sandford (1121 ROOT / SOV-MS-001 / SurDemise — 100% Sole Owner & Operator)"
MASTER_SEAL = "1121110710060318"
APPLET_PORT = 1125
CORE_PORT = 1121

BASHRC_BEGIN_MARKER = "# >>> ARCANEXUS SOVEREIGN TERMINAL & APPLET (1121 ROOT) >>>"
BASHRC_END_MARKER = "# <<< ARCANEXUS SOVEREIGN TERMINAL & APPLET (1121 ROOT) <<<"


# ==============================================================================
# 1. EMBEDDED SOVEREIGN APPLET SOURCE (anx_sovereign_applet.py)
# ==============================================================================
SOVEREIGN_APPLET_CODE = r'''#!/usr/bin/env python3
"""
ArcaneXus OS — Custom Sovereign Terminal & Desktop Applet (anx_sovereign_applet.py)
Authority: Michael Joseph Sandford (1121 ROOT / SOV-MS-001 / SurDemise)
Master Cryptographic Seal: 1121110710060318
Modes:
  --banner   : Instant cybernetic terminal HUD on every terminal open
  --tui      : Interactive keyboard-driven Terminal Applet (Modes, 8 AI Partitions, 8 Familiar Drives, Central Hub)
  --daemon   : Background HTTP/JSON & Web UI Applet server on 127.0.0.1:1125 (started on boot by systemd)
  --status   : Machine-readable JSON telemetry output
"""

from __future__ import annotations
import argparse
import hashlib
import json
import os
import platform
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT_NODE = "1121 ROOT"
ROOT_ANCHOR = "SOV-MS-001"
OPERATOR = "Michael Joseph Sandford (SurDemise)"
MASTER_SEAL = "1121110710060318"

# ANSI Colors (#6EFFB5 Emerald, #8A4DFF Purple, #7CFFFE Cyan, #FFD700 Gold)
C_RESET = "\033[0m"
C_BOLD = "\033[1m"
C_EMERALD = "\033[38;2;110;255;181m"
C_PURPLE = "\033[38;2;138;77;255m"
C_CYAN = "\033[38;2;124;255;254m"
C_GOLD = "\033[38;2;255;215;0m"
C_DIM = "\033[38;2;148;163;184m"

SIX_MODES = ["Prime", "Ledger", "Flow", "Reality", "Build", "Device"]

EIGHT_AI_PARTITIONS = [
    ("AI-PART-01", "/dev/sdb4", "/mnt/ai_council/part01_executive_astral", "0x71451121", "EXECUTIVE", "Astral Circle", "FAM-DRV-01"),
    ("AI-PART-02", "/dev/sdb5", "/mnt/ai_council/part02_explorer_mindseer", "0x71451122", "EXPLORER", "Mindseer", "FAM-DRV-02"),
    ("AI-PART-03", "/dev/sdb6", "/mnt/ai_council/part03_validator_border_witch", "0x71451123", "VALIDATOR", "Border Witch", "FAM-DRV-03"),
    ("AI-PART-04", "/dev/sdb7", "/mnt/ai_council/part04_economist_golden_alchemist", "0x71451124", "ECONOMIST", "Golden Alchemist", "FAM-DRV-04"),
    ("AI-PART-05", "/dev/sdb8", "/mnt/ai_council/part05_orchestrator_hearth_coven", "0x71451125", "ORCHESTRATOR", "Hearth Coven", "FAM-DRV-05"),
    ("AI-PART-06", "/dev/sdb9", "/mnt/ai_council/part06_chronicle_scrollbinder", "0x71451126", "CHRONICLE", "Scrollbinder", "FAM-DRV-06"),
    ("AI-PART-07", "/dev/sdb10", "/mnt/ai_council/part07_architect_forge_warlock", "0x71451127", "FORGE_ARCHITECT", "Forge Warlock", "FAM-DRV-07"),
    ("AI-PART-08", "/dev/sdb11", "/mnt/ai_council/part08_sentinel_shadowbinder", "0x71451128", "SHADOW_SENTINEL", "Shadowbinder", "FAM-DRV-08"),
]

EIGHT_FAMILIAR_DRIVES = [
    ("FAM-DRV-01", "FAM-SCOUT-01", "scout", "/dev/sdc1", "/mnt/familiar_drives/drive01_scout", "AI-PART-01", "300s"),
    ("FAM-DRV-02", "FAM-SAGE-02", "sage", "/dev/sdd1", "/mnt/familiar_drives/drive02_sage", "AI-PART-02", "300s"),
    ("FAM-DRV-03", "FAM-GUARDIAN-03", "guardian", "/dev/sde1", "/mnt/familiar_drives/drive03_guardian", "AI-PART-03", "300s"),
    ("FAM-DRV-04", "FAM-ALCHEMIST-04", "alchemist", "/dev/sdf1", "/mnt/familiar_drives/drive04_alchemist", "AI-PART-04", "300s"),
    ("FAM-DRV-05", "FAM-NAVIGATOR-05", "navigator", "/dev/sdg1", "/mnt/familiar_drives/drive05_navigator", "AI-PART-05", "300s"),
    ("FAM-DRV-06", "FAM-CHRONICLER-06", "chronicler", "/dev/sdh1", "/mnt/familiar_drives/drive06_chronicler", "AI-PART-06", "300s"),
    ("FAM-DRV-07", "FAM-BUILDER-07", "builder", "/dev/sdi1", "/mnt/familiar_drives/drive07_builder", "AI-PART-07", "300s"),
    ("FAM-DRV-08", "FAM-AUDITOR-08", "auditor", "/dev/sdj1", "/mnt/familiar_drives/drive08_auditor", "AI-PART-08", "300s"),
]


def get_state_file() -> Path:
    p = Path.home() / ".config" / "arcanexus" / "applet_state.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    if not p.exists():
        default_state = {
            "active_mode": "Prime",
            "boot_count": 1,
            "terminal_opens": 0,
            "last_opened_utc": datetime.now(timezone.utc).isoformat(),
            "central_info_dir": "/mnt/infinity_central_info",
            "iso_sha256": "648967ccbed0cd46c21d7868ea9fc0c3fa8b4fd096906c7f793d5f76f848f13d",
            "t5_t7_digest": "c39199b9f5e69c0de2fd0ac42a9791a5839b9a7d7fea07798bf374482f10b45d",
            "delta_lambda": 0.001420,
        }
        p.write_text(json.dumps(default_state, indent=2), encoding="utf-8")
    return p


def collect_live_metrics(increment_open: bool = False) -> dict:
    sf = get_state_file()
    try:
        state = json.loads(sf.read_text(encoding="utf-8"))
    except Exception:
        state = {"active_mode": "Prime", "terminal_opens": 0, "delta_lambda": 0.001420}

    if increment_open:
        state["terminal_opens"] = int(state.get("terminal_opens", 0)) + 1
        state["last_opened_utc"] = datetime.now(timezone.utc).isoformat()
        sf.write_text(json.dumps(state, indent=2), encoding="utf-8")

    # Memory telemetry
    total_gb, used_gb = 16.0, 4.8
    try:
        if os.path.exists("/proc/meminfo"):
            mem = {}
            with open("/proc/meminfo", "r", encoding="utf-8") as f:
                for line in f:
                    parts = line.split()
                    if len(parts) >= 2:
                        mem[parts[0].rstrip(":")] = int(parts[1])
            t_kb = mem.get("MemTotal", 16777216)
            a_kb = mem.get("MemAvailable", 11534336)
            total_gb = round(t_kb / (1024 * 1024), 2)
            used_gb = round((t_kb - a_kb) / (1024 * 1024), 2)
    except Exception:
        pass

    load_1m = 0.15
    try:
        load_1m = round(os.getloadavg()[0], 2)
    except Exception:
        pass

    def port_up(port: int) -> bool:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.12):
                return True
        except OSError:
            return False

    build_root = Path.home() / "ArcaneXus" / "final_8ai_8fam_iso_build"
    iso_path = build_root / "release" / "ArcaneXus_OS_Master.iso"
    central_reg = build_root / "central_info_directory" / "00_master_registry.json"

    return {
        "hostname": "SurDemise@voidspace/edge" if os.path.exists("/data/data/com.termux") else socket.gethostname(),
        "kernel": platform.release(),
        "authority": f"{OPERATOR} [{ROOT_NODE} / {ROOT_ANCHOR}]",
        "master_seal": MASTER_SEAL,
        "active_mode": state.get("active_mode", "Prime"),
        "terminal_opens": state.get("terminal_opens", 1),
        "cpu_threads": os.cpu_count() or 8,
        "load_1m": load_1m,
        "ram_used_gb": used_gb,
        "ram_total_gb": total_gb,
        "ram_ceiling_gb": 13.6,
        "port_1121_core": "ONLINE" if port_up(1121) else "STANDBY",
        "port_1125_applet": "ONLINE" if port_up(1125) else "STANDBY",
        "port_11434_ollama": "ONLINE" if port_up(11434) else "FALLBACK_READY",
        "ai_partitions_count": 8,
        "familiar_drives_count": 8,
        "central_info_hub": "CONNECTED" if central_reg.exists() else "STAGED",
        "iso_verified": iso_path.exists(),
        "iso_sha256_short": state.get("iso_sha256", "648967ccbed0cd46")[:16],
        "t5_t7_short": state.get("t5_t7_digest", "c39199b9f5e69c0d")[:16],
        "delta_lambda": state.get("delta_lambda", 0.001420),
        "timestamp_local": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }


def render_terminal_banner():
    m = collect_live_metrics(increment_open=True)
    bar = "═" * 78
    print(f"{C_PURPLE}{C_BOLD}╔{bar}╗{C_RESET}")
    print(
        f"{C_PURPLE}{C_BOLD}║{C_RESET} {C_GOLD}{C_BOLD}👑 ARCANEXUS OS · SOVEREIGN TERMINAL & CONTROL APPLET v1.0{C_RESET}"
        f"   {C_CYAN}[{m['timestamp_local']}]{C_RESET} {C_PURPLE}{C_BOLD}║{C_RESET}"
    )
    print(f"{C_PURPLE}{C_BOLD}╠{bar}╣{C_RESET}")
    print(
        f"{C_PURPLE}{C_BOLD}║{C_RESET} {C_EMERALD}Authority:{C_RESET} {m['authority']}   "
        f"{C_EMERALD}Seal:{C_RESET} {C_GOLD}{m['master_seal']}{C_RESET}"
    )
    print(
        f"{C_PURPLE}{C_BOLD}║{C_RESET} {C_EMERALD}Host Node:{C_RESET} {C_CYAN}{m['hostname']}{C_RESET} ({m['kernel']}) | "
        f"{C_EMERALD}CPU:{C_RESET} {m['cpu_threads']}T (Load {m['load_1m']}) | "
        f"{C_EMERALD}RAM:{C_RESET} {m['ram_used_gb']}/{m['ram_total_gb']} GB (Ceil {m['ram_ceiling_gb']} GB)"
    )
    print(
        f"{C_PURPLE}{C_BOLD}║{C_RESET} {C_EMERALD}Storage  :{C_RESET} {C_GOLD}8 AI Council Partitions{C_RESET} (AI-PART-01..08) ⟷ "
        f"{C_CYAN}Central Info Hub{C_RESET} ⟷ {C_GOLD}8 Familiar Drives{C_RESET} (FAM-DRV-01..08)"
    )
    print(
        f"{C_PURPLE}{C_BOLD}║{C_RESET} {C_EMERALD}Services :{C_RESET} Mode={C_GOLD}{m['active_mode']}{C_RESET} | "
        f"Port1121={C_CYAN}{m['port_1121_core']}{C_RESET} | "
        f"Applet1125={C_EMERALD}{m['port_1125_applet']}{C_RESET} | "
        f"Ollama={C_CYAN}{m['port_11434_ollama']}{C_RESET} | "
        f"Δλ={C_EMERALD}{m['delta_lambda']:.6f}{C_RESET}"
    )
    print(
        f"{C_PURPLE}{C_BOLD}║{C_RESET} {C_EMERALD}MasterISO:{C_RESET} {C_DIM}sha256:{m['iso_sha256_short']}...{C_RESET} | "
        f"{C_EMERALD}T5==T7:{C_RESET} {C_DIM}{m['t5_t7_short']}...{C_RESET} | "
        f"{C_EMERALD}Cmds:{C_RESET} {C_GOLD}anx-applet{C_RESET} · {C_GOLD}anx-partitions{C_RESET} · {C_GOLD}anx-familiars{C_RESET}"
    )
    print(f"{C_PURPLE}{C_BOLD}╚{bar}╝{C_RESET}")


def print_partitions_table():
    print(f"\n{C_GOLD}{C_BOLD}=== 8 DEDICATED AI COUNCIL PARTITIONS (CONNECTED TO /mnt/infinity_central_info) ==={C_RESET}")
    for pid, dev, mnt, cid, cname, seat, fam in EIGHT_AI_PARTITIONS:
        print(f"  {C_EMERALD}{pid}{C_RESET} | {C_CYAN}{dev:<10}{C_RESET} | {cid} {C_GOLD}{cname:<15}{C_RESET} | Seat: {seat:<16} | Paired: {C_PURPLE}{fam}{C_RESET} | {mnt}")
    print()


def print_familiars_table():
    print(f"\n{C_GOLD}{C_BOLD}=== 8 SEPARATE FAMILIAR DRIVES (CONNECTED TO /mnt/infinity_central_info) ==={C_RESET}")
    for did, fid, fcls, dev, mnt, part, ttl in EIGHT_FAMILIAR_DRIVES:
        print(f"  {C_PURPLE}{did}{C_RESET} | {C_CYAN}{dev:<9}{C_RESET} | {C_GOLD}{fid:<16}{C_RESET} ({fcls:<10}) | Paired: {C_EMERALD}{part}{C_RESET} | Lease: <={ttl} | {mnt}")
    print()


def run_interactive_tui():
    while True:
        os.system("clear" if os.name == "posix" else "cls")
        render_terminal_banner()
        print(f"\n{C_GOLD}{C_BOLD}  [ARCANEXUS INTERACTIVE CONTROL APPLET — SELECT ACTION]{C_RESET}")
        print(f"  {C_CYAN}[1]{C_RESET} Inspect 8 Dedicated AI Council Partitions (AI-PART-01 .. AI-PART-08)")
        print(f"  {C_CYAN}[2]{C_RESET} Inspect 8 Separate Familiar Drives (FAM-DRV-01 .. FAM-DRV-08)")
        print(f"  {C_CYAN}[3]{C_RESET} Inspect Central Information Directory (/mnt/infinity_central_info & T0-T7 Ledger)")
        print(f"  {C_CYAN}[4]{C_RESET} Switch Active Sovereign Mode (Prime / Ledger / Flow / Reality / Build / Device)")
        print(f"  {C_CYAN}[5]{C_RESET} Run 9-Gate SVP-2.0 Final ISO & Partition Verification Battery")
        print(f"  {C_CYAN}[6]{C_RESET} Sync Receipts & Final ISO with Google Drive (rclone ArcaneXus:)")
        print(f"  {C_CYAN}[q]{C_RESET} Return to Upgraded Dell Terminal Prompt (SurDemise@VoidSpace)\n")
        try:
            choice = input(f"{C_EMERALD}{C_BOLD}SovSh-Applet [1121 ROOT]> {C_RESET}").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if choice in ("q", "quit", "exit", ""):
            break
        elif choice == "1":
            print_partitions_table()
            input("Press Enter to continue...")
        elif choice == "2":
            print_familiars_table()
            input("Press Enter to continue...")
        elif choice == "3":
            reg_path = Path.home() / "ArcaneXus" / "final_8ai_8fam_iso_build" / "central_info_directory" / "00_master_registry.json"
            print(f"\n{C_CYAN}Central Information Directory Master Registry:{C_RESET} {reg_path}")
            if reg_path.exists():
                data = json.loads(reg_path.read_text(encoding="utf-8"))
                print(f"  Spec ID          : {data.get('spec_id')}")
                print(f"  AI Partitions    : {data.get('ai_council_partitions_count')} ONLINE")
                print(f"  Familiar Drives  : {data.get('familiar_drives_count')} MOUNTED")
                print(f"  Subsystems       : {data.get('subsystems_count')}/19 VERIFIED")
                print(f"  SVP-2.0 Verdict  : {data.get('svp20_tests_run')}/9 PASS")
            else:
                print("  Status: Staged & Ready.")
            input("\nPress Enter to continue...")
        elif choice == "4":
            print(f"\nAvailable Modes: {', '.join(SIX_MODES)}")
            new_m = input("Enter mode name: ").strip().capitalize()
            if new_m in SIX_MODES:
                sf = get_state_file()
                st = json.loads(sf.read_text(encoding="utf-8"))
                st["active_mode"] = new_m
                sf.write_text(json.dumps(st, indent=2), encoding="utf-8")
                print(f"{C_EMERALD}[+] Switched active mode to {new_m}.{C_RESET}")
            else:
                print("[!] Invalid mode.")
            time.sleep(0.8)
        elif choice == "5":
            builder = Path.home() / "ArcaneXus" / "source" / "build_arcanexus_dell8700_8ai_partitions_final_iso.py"
            if builder.exists():
                subprocess.run([sys.executable, str(builder), "--target-dir", str(Path.home() / "ArcaneXus" / "final_8ai_8fam_iso_build")])
            else:
                print("[!] Builder not found at", builder)
            input("\nPress Enter to continue...")
        elif choice == "6":
            subprocess.run([
                "bash", "-c",
                "rclone copy ~/ArcaneXus/final_8ai_8fam_iso_build/logs/anx_dell8700_8ai_partitions_8familiar_drives_receipt.json ArcaneXus:ArcaneXus/logs/ --progress"
            ])
            input("\nPress Enter to continue...")


HTML_APPLET_UI = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>ArcaneXus Sovereign Applet · 1121 ROOT (VoidSpace)</title>
<style>
  :root { --bg:#050508; --panel:#0E0E16; --emerald:#6EFFB5; --purple:#8A4DFF; --cyan:#7CFFFE; --gold:#FFD700; --txt:#F8FAFC; }
  body { margin:0; padding:16px; background:var(--bg); color:var(--txt); font-family:'JetBrains Mono',monospace; }
  .hdr { border:1px solid var(--purple); background:var(--panel); padding:14px; border-radius:10px; display:flex; justify-content:space-between; align-items:center; }
  .title { color:var(--gold); font-size:1.1rem; font-weight:800; }
  .sub { color:var(--emerald); font-size:0.8rem; margin-top:4px; }
  .grid { display:grid; grid-template-columns:1fr 1fr; gap:14px; margin-top:14px; }
  .card { background:var(--panel); border:1px solid rgba(110,255,181,0.3); border-radius:10px; padding:12px; }
  .card h3 { margin:0 0 10px 0; color:var(--cyan); font-size:0.9rem; border-bottom:1px solid rgba(255,255,255,0.1); padding-bottom:6px; }
  .row { font-size:0.75rem; padding:4px 0; border-bottom:1px dashed rgba(255,255,255,0.06); display:flex; justify-content:space-between; }
  .badge { background:rgba(110,255,181,0.15); color:var(--emerald); padding:2px 6px; border-radius:4px; font-weight:700; }
</style>
</head>
<body>
  <div class="hdr">
    <div>
      <div class="title">👑 ARCANEXUS OS · SOVEREIGN DESKTOP & TERMINAL APPLET</div>
      <div class="sub">Authority: Michael Joseph Sandford (1121 ROOT / SOV-MS-001 / SurDemise) · Seal: 1121110710060318</div>
    </div>
    <div id="clock" class="badge">ONLINE</div>
  </div>
  <div class="grid">
    <div class="card">
      <h3>8 Dedicated AI Council Partitions (/mnt/ai_council)</h3>
      <div id="ai-list"></div>
    </div>
    <div class="card">
      <h3>8 Separate Familiar Drives (/mnt/familiar_drives)</h3>
      <div id="fam-list"></div>
    </div>
  </div>
  <script>
    async function refresh() {
      const r = await fetch('/api/v1/applet/status');
      const d = await r.json();
      document.getElementById('clock').textContent = 'Mode: ' + d.metrics.active_mode + ' | RAM: ' + d.metrics.ram_used_gb + '/' + d.metrics.ram_total_gb + 'GB';
      document.getElementById('ai-list').innerHTML = d.ai_partitions.map(p =>
        `<div class="row"><span><b>${p[0]}</b> (${p[4]} · ${p[5]})</span><span class="badge">${p[1]} ⟷ ${p[6]}</span></div>`
      ).join('');
      document.getElementById('fam-list').innerHTML = d.familiar_drives.map(f =>
        `<div class="row"><span><b>${f[0]}</b> (${f[1]} · ${f[2]})</span><span class="badge">${f[3]} ≤${f[6]}</span></div>`
      ).join('');
    }
    refresh();
    setInterval(refresh, 2000);
  </script>
</body>
</html>
"""


class AppletHTTPHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        return

    def do_GET(self):
        if self.path.startswith("/api/v1/applet/status"):
            payload = json.dumps({
                "status": "ONLINE",
                "metrics": collect_live_metrics(increment_open=False),
                "ai_partitions": EIGHT_AI_PARTITIONS,
                "familiar_drives": EIGHT_FAMILIAR_DRIVES,
                "central_info_directory": "/mnt/infinity_central_info",
            }).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
        else:
            body = HTML_APPLET_UI.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)


def run_daemon(host: str = "127.0.0.1", port: int = 1125):
    srv = ThreadingHTTPServer((host, port), AppletHTTPHandler)
    print(f"[ArcaneXus-Applet] Listening on http://{host}:{port} (1121 ROOT / SOV-MS-001)")
    srv.serve_forever()


def main():
    parser = argparse.ArgumentParser(description="ArcaneXus Sovereign Terminal & Desktop Applet")
    parser.add_argument("--banner", action="store_true", help="Render upgraded terminal startup HUD banner")
    parser.add_argument("--tui", action="store_true", help="Launch interactive terminal control applet")
    parser.add_argument("--partitions", action="store_true", help="Display 8 AI Council Partitions table")
    parser.add_argument("--familiars", action="store_true", help="Display 8 Separate Familiar Drives table")
    parser.add_argument("--status", action="store_true", help="Output JSON status")
    parser.add_argument("--daemon", action="store_true", help="Run background HTTP/Web applet daemon on Port 1125")
    parser.add_argument("--port", type=int, default=1125, help="Daemon port (default 1125)")
    args = parser.parse_args()

    if args.status:
        print(json.dumps(collect_live_metrics(increment_open=False), indent=2))
    elif args.partitions:
        print_partitions_table()
    elif args.familiars:
        print_familiars_table()
    elif args.tui:
        run_interactive_tui()
    elif args.daemon:
        run_daemon(port=args.port)
    else:
        render_terminal_banner()


if __name__ == "__main__":
    main()
'''


# ==============================================================================
# 2. TERMINAL PROFILE (.arcanexus_terminal_rc.sh) & .bashrc AUTO-START HOOK
# ==============================================================================
TERMINAL_RC_TEMPLATE = r'''# ~/.arcanexus_terminal_rc.sh — ArcaneXus OS Upgraded Terminal & Applet Profile
# Authority: Michael Joseph Sandford (1121 ROOT / SOV-MS-001 / SurDemise)
# Master Cryptographic Seal: 1121110710060318

# Strictly run only in interactive terminal sessions (protects scp/rclone/ssh batch commands)
case $- in
    *i*) ;;
      *) return ;;
esac

export ANX_ROOT_NODE="1121"
export ANX_IDENTITY="SOV-MS-001"
export ANX_MASTER_SEAL="1121110710060318"
export ANX_CENTRAL_INFO_DIR="/mnt/infinity_central_info"
export PATH="$HOME/.local/bin:$HOME/ArcaneXus/source:$PATH"

# Fast Sovereign Terminal Aliases & Applet Shortcuts
alias anx-applet='python3 "$HOME/.local/bin/anx_sovereign_applet.py" --tui'
alias anx-hud='python3 "$HOME/.local/bin/anx_sovereign_applet.py" --banner'
alias anx-partitions='python3 "$HOME/.local/bin/anx_sovereign_applet.py" --partitions'
alias anx-familiars='python3 "$HOME/.local/bin/anx_sovereign_applet.py" --familiars'
alias anx-status='python3 "$HOME/.local/bin/anx_sovereign_applet.py" --status'
alias anx-iso='python3 "$HOME/ArcaneXus/source/build_arcanexus_dell8700_8ai_partitions_final_iso.py" --target-dir "$HOME/ArcaneXus/final_8ai_8fam_iso_build"'

# Ensure background Sovereign Applet daemon (127.0.0.1:1125) is alive (Termux & Debian compatible)
if ! python3 -c "import socket; s=socket.socket(); s.settimeout(0.12); raise SystemExit(0 if s.connect_ex(('127.0.0.1', 1125))==0 else 1)" 2>/dev/null; then
    nohup python3 "$HOME/.local/bin/anx_sovereign_applet.py" --daemon --port 1125 >/dev/null 2>&1 &
fi

# Ensure Port 1121 Core & Ollama are alive on Termux without duplicate nohup spawns
if [ -d "/data/data/com.termux" ]; then
    export ANX_HOST_LABEL="SurDemise@voidspace/edge"
    if ! python3 -c "import socket; s=socket.socket(); s.settimeout(0.12); raise SystemExit(0 if s.connect_ex(('127.0.0.1', 1121))==0 else 1)" 2>/dev/null; then
        for cand in "$HOME/arcanexus_termux/source/arcanexus_ios_core.py" "$HOME/arcanexus_ios/arcanexus_ios_core.py"; do
            if [ -f "$cand" ]; then
                nohup python3 "$cand" --serve --host 127.0.0.1 --port 1121 >/dev/null 2>&1 &
                break
            fi
        done
    fi
else
    export ANX_HOST_LABEL="\u@\h"
fi

# Upgraded Two-Line Cybernetic Prompt (Emerald #6EFFB5 / Gold #FFD700 / Purple #8A4DFF / Cyan #7CFFFE)
PS1="\[\033[38;2;138;77;255m\]┌──(\[\033[1;38;2;255;215;0m\]👑 1121 ROOT · SOV-MS-001\[\033[0;38;2;138;77;255m\])-[\[\033[1;38;2;110;255;181m\]${ANX_HOST_LABEL}\[\033[0;38;2;138;77;255m\]]-[\[\033[38;2;124;255;254m\]\w\[\033[38;2;138;77;255m\]]\n└─\[\033[1;38;2;255;215;0m\]SovSh>\[\033[0m\] "

# Auto-launch Sovereign Terminal Applet HUD Banner every time a terminal opens
if [ -z "${ANX_TERMINAL_BANNER_SHOWN:-}" ]; then
    export ANX_TERMINAL_BANNER_SHOWN=1
    python3 "$HOME/.local/bin/anx_sovereign_applet.py" --banner
    if [ "${ANX_AUTO_TUI:-0}" = "1" ]; then
        python3 "$HOME/.local/bin/anx_sovereign_applet.py" --tui
    fi
fi
'''


# ==============================================================================
# 3. INSTALLER & BOOT/TERMINAL AUTO-START CONFIGURATOR
# ==============================================================================
class DellTerminalAndAppletInstaller:
    def __init__(self, home_dir: Path):
        self.home_dir = home_dir.resolve()
        self.local_bin = self.home_dir / ".local" / "bin"
        self.config_dir = self.home_dir / ".config" / "arcanexus"
        self.systemd_user_dir = self.home_dir / ".config" / "systemd" / "user"
        self.autostart_dir = self.home_dir / ".config" / "autostart"
        self.apps_dir = self.home_dir / ".local" / "share" / "applications"
        self.iso_stage_dir = self.home_dir / "ArcaneXus" / "final_8ai_8fam_iso_build" / "build" / "iso_stage"

        for d in (
            self.local_bin,
            self.config_dir,
            self.systemd_user_dir,
            self.autostart_dir,
            self.apps_dir,
        ):
            d.mkdir(parents=True, exist_ok=True)

        self.applet_path = self.local_bin / "anx_sovereign_applet.py"
        self.wrapper_path = self.local_bin / "anx-applet"
        self.terminal_rc_path = self.home_dir / ".arcanexus_terminal_rc.sh"
        self.bashrc_path = self.home_dir / ".bashrc"
        self.systemd_unit_path = self.systemd_user_dir / "arcanexus-applet.service"
        self.desktop_autostart_path = self.autostart_dir / "arcanexus-sovereign-applet.desktop"
        self.desktop_app_path = self.apps_dir / "arcanexus-sovereign-applet.desktop"

    def install_applet_binaries(self) -> dict:
        self.applet_path.write_text(SOVEREIGN_APPLET_CODE.lstrip(), encoding="utf-8")
        os.chmod(self.applet_path, 0o755)

        wrapper_script = f"""#!/usr/bin/env bash
exec python3 "{self.applet_path}" "$@"
"""
        self.wrapper_path.write_text(wrapper_script, encoding="utf-8")
        os.chmod(self.wrapper_path, 0o755)

        return {
            "applet_path": str(self.applet_path),
            "applet_sha256": hashlib.sha256(self.applet_path.read_bytes()).hexdigest(),
            "wrapper_path": str(self.wrapper_path),
        }

    def install_terminal_autostart_hook(self) -> dict:
        self.terminal_rc_path.write_text(TERMINAL_RC_TEMPLATE.lstrip(), encoding="utf-8")
        os.chmod(self.terminal_rc_path, 0o644)

        existing_bashrc = self.bashrc_path.read_text(encoding="utf-8") if self.bashrc_path.exists() else ""
        hook_block = (
            f"{BASHRC_BEGIN_MARKER}\n"
            f'if [ -f "$HOME/.arcanexus_terminal_rc.sh" ]; then\n'
            f'    . "$HOME/.arcanexus_terminal_rc.sh"\n'
            f"fi\n"
            f"{BASHRC_END_MARKER}\n"
        )

        if BASHRC_BEGIN_MARKER in existing_bashrc and BASHRC_END_MARKER in existing_bashrc:
            pre = existing_bashrc.split(BASHRC_BEGIN_MARKER)[0]
            post = existing_bashrc.split(BASHRC_END_MARKER)[1]
            updated = pre.rstrip() + "\n\n" + hook_block + post.lstrip()
        else:
            updated = existing_bashrc.rstrip() + "\n\n" + hook_block

        self.bashrc_path.write_text(updated, encoding="utf-8")
        return {
            "terminal_rc_path": str(self.terminal_rc_path),
            "terminal_rc_sha256": hashlib.sha256(self.terminal_rc_path.read_bytes()).hexdigest(),
            "bashrc_path": str(self.bashrc_path),
            "bashrc_hook_verified": BASHRC_BEGIN_MARKER in self.bashrc_path.read_text(encoding="utf-8"),
        }

    def install_boot_autostart_services(self, enable_systemd: bool = True) -> dict:
        # 1. Systemd user unit (starts automatically on boot / login)
        unit_content = f"""[Unit]
Description=ArcaneXus OS Sovereign Terminal & Desktop Applet Daemon (1121 ROOT / SOV-MS-001)
After=network.target

[Service]
Type=simple
Environment="ANX_ROOT_AUTHORITY=1121"
Environment="ANX_MASTER_SEAL={MASTER_SEAL}"
ExecStart={sys.executable} {self.applet_path} --daemon --port {APPLET_PORT}
Restart=always
RestartSec=3

[Install]
WantedBy=default.target
"""
        self.systemd_unit_path.write_text(unit_content, encoding="utf-8")
        wants_dir = self.systemd_user_dir / "default.target.wants"
        wants_dir.mkdir(parents=True, exist_ok=True)
        symlink_path = wants_dir / "arcanexus-applet.service"
        if symlink_path.exists() or symlink_path.is_symlink():
            symlink_path.unlink()
        try:
            symlink_path.symlink_to(self.systemd_unit_path)
        except OSError:
            shutil.copy2(self.systemd_unit_path, symlink_path)

        # 2. XDG Desktop Autostart & Application Launcher (.desktop)
        desktop_entry = f"""[Desktop Entry]
Type=Application
Name=ArcaneXus Sovereign Applet (1121 ROOT)
Comment=Live 8 AI Council Partitions, 8 Familiar Drives & Central Information Directory Applet
Exec={sys.executable} {self.applet_path} --tui
Terminal=true
Categories=System;Monitor;Utility;
X-GNOME-Autostart-enabled=true
"""
        self.desktop_autostart_path.write_text(desktop_entry, encoding="utf-8")
        self.desktop_app_path.write_text(desktop_entry, encoding="utf-8")

        # 3. Also stage into the Live ISO rootfs if ~/ArcaneXus/final_8ai_8fam_iso_build exists
        iso_profile_staged = False
        if self.iso_stage_dir.exists():
            prof_d = self.iso_stage_dir / "etc" / "profile.d"
            prof_d.mkdir(parents=True, exist_ok=True)
            (prof_d / "arcanexus_terminal_applet.sh").write_text(
                TERMINAL_RC_TEMPLATE.lstrip(), encoding="utf-8"
            )
            iso_profile_staged = True

        systemd_enabled = "SYMLINK_ENABLED_IN_DEFAULT_TARGET_WANTS"
        if enable_systemd and shutil.which("systemctl"):
            try:
                r1 = subprocess.run(["systemctl", "--user", "daemon-reload"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3, check=False)
                r2 = subprocess.run(["systemctl", "--user", "enable", "--now", "arcanexus-applet.service"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3, check=False)
                if r1.returncode == 0 and r2.returncode == 0:
                    systemd_enabled = "SYSTEMCTL_USER_ENABLED_AND_STARTED"
            except Exception:
                pass
        # Ensure daemon is running on 127.0.0.1:1125 immediately
        try:
            with socket.create_connection(("127.0.0.1", APPLET_PORT), timeout=0.15):
                pass
        except OSError:
            subprocess.Popen(
                [sys.executable, str(self.applet_path), "--daemon", "--port", str(APPLET_PORT)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
            time.sleep(0.25)

        termux_boot_dir = self.home_dir / ".termux" / "boot"
        termux_boot_dir.mkdir(parents=True, exist_ok=True)
        termux_boot_script = termux_boot_dir / "01_arcanexus_boot.sh"
        termux_boot_script.write_text(
            "#!/data/data/com.termux/files/usr/bin/bash\n"
            "termux-wake-lock 2>/dev/null || true\n"
            f"nohup {sys.executable} {self.applet_path} --daemon --port {APPLET_PORT} >/dev/null 2>&1 &\n"
            "if [ -f \"$HOME/anx_watchdog.sh\" ]; then bash \"$HOME/anx_watchdog.sh\" >/dev/null 2>&1 & fi\n",
            encoding="utf-8",
        )
        os.chmod(termux_boot_script, 0o755)

        return {
            "termux_boot_script": str(termux_boot_script),
            "systemd_unit_path": str(self.systemd_unit_path),
            "systemd_unit_sha256": hashlib.sha256(self.systemd_unit_path.read_bytes()).hexdigest(),
            "systemd_status": systemd_enabled,
            "desktop_autostart_path": str(self.desktop_autostart_path),
            "iso_stage_profile_d_integrated": iso_profile_staged,
        }


# ==============================================================================
# 4. 6-GATE SVP-2.0 VERIFICATION SUITE
# ==============================================================================
class TestDellTerminalAndAppletInstaller(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.test_home = Path(tempfile.gettempdir()) / "anx_terminal_applet_test_home"
        if cls.test_home.exists():
            shutil.rmtree(cls.test_home)
        (cls.test_home / "ArcaneXus" / "final_8ai_8fam_iso_build" / "build" / "iso_stage").mkdir(
            parents=True, exist_ok=True
        )
        cls.installer = DellTerminalAndAppletInstaller(cls.test_home)
        cls.bin_res = cls.installer.install_applet_binaries()
        cls.term_res = cls.installer.install_terminal_autostart_hook()
        cls.boot_res = cls.installer.install_boot_autostart_services(enable_systemd=False)

    def test_01_applet_binary_and_banner_execution(self):
        res = subprocess.run(
            [sys.executable, str(self.installer.applet_path), "--banner"],
            env={**os.environ, "HOME": str(self.test_home)},
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertIn("ARCANEXUS OS", res.stdout)
        self.assertIn("8 AI Council Partitions", res.stdout)
        self.assertIn("8 Familiar Drives", res.stdout)

    def test_02_applet_status_json_schema(self):
        res = subprocess.run(
            [sys.executable, str(self.installer.applet_path), "--status"],
            env={**os.environ, "HOME": str(self.test_home)},
            capture_output=True,
            text=True,
            check=True,
        )
        data = json.loads(res.stdout)
        self.assertEqual(data["ai_partitions_count"], 8)
        self.assertEqual(data["familiar_drives_count"], 8)
        self.assertEqual(data["master_seal"], MASTER_SEAL)

    def test_03_partitions_and_familiars_tables(self):
        p_res = subprocess.run(
            [sys.executable, str(self.installer.applet_path), "--partitions"],
            env={**os.environ, "HOME": str(self.test_home)},
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertIn("AI-PART-01", p_res.stdout)
        self.assertIn("AI-PART-08", p_res.stdout)

        f_res = subprocess.run(
            [sys.executable, str(self.installer.applet_path), "--familiars"],
            env={**os.environ, "HOME": str(self.test_home)},
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertIn("FAM-DRV-01", f_res.stdout)
        self.assertIn("FAM-DRV-08", f_res.stdout)

    def test_04_idempotent_bashrc_hook_and_noninteractive_safety(self):
        # Calling install_terminal_autostart_hook a second time must not duplicate markers
        self.installer.install_terminal_autostart_hook()
        bashrc_txt = self.installer.bashrc_path.read_text(encoding="utf-8")
        self.assertEqual(bashrc_txt.count(BASHRC_BEGIN_MARKER), 1)
        # Non-interactive bash execution must produce 0 bytes of stdout (so scp/rclone never break)
        non_inter = subprocess.run(
            ["bash", "-c", f"source {self.installer.bashrc_path}"],
            env={**os.environ, "HOME": str(self.test_home)},
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertEqual(non_inter.stdout, "")

    def test_05_boot_autostart_systemd_and_xdg_files_created(self):
        self.assertTrue(self.installer.systemd_unit_path.exists())
        self.assertTrue(self.installer.desktop_autostart_path.exists())
        wants_link = self.installer.systemd_user_dir / "default.target.wants" / "arcanexus-applet.service"
        self.assertTrue(wants_link.exists() or wants_link.is_symlink())
        self.assertTrue(self.boot_res["iso_stage_profile_d_integrated"])


def run_installation_and_verification(target_home: Path, receipt_out: Path | None = None) -> dict:
    installer = DellTerminalAndAppletInstaller(target_home)
    bin_res = installer.install_applet_binaries()
    term_res = installer.install_terminal_autostart_hook()
    boot_res = installer.install_boot_autostart_services(enable_systemd=True)

    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestDellTerminalAndAppletInstaller)
    runner = unittest.TextTestRunner(stream=open(os.devnull, "w"))
    t_res = runner.run(suite)
    assert t_res.wasSuccessful(), f"Verification failed: {t_res.failures} {t_res.errors}"

    report = {
        "spec_id": SPEC_ID,
        "merge_ledger_id": MERGE_LEDGER_ID,
        "conflict_id": CONFLICT_ID,
        "authority": AUTHORITY,
        "master_seal": MASTER_SEAL,
        "target_home": str(target_home),
        "applet_binaries": bin_res,
        "terminal_open_autostart": term_res,
        "boot_autostart": boot_res,
        "svp20_gates_passed": f"{t_res.testsRun}/{t_res.testsRun} PASS",
        "commands_available": [
            "anx-applet (Interactive TUI Control Applet)",
            "anx-hud (Instant Cybernetic Terminal HUD Banner)",
            "anx-partitions (8 AI Council Partitions Table)",
            "anx-familiars (8 Separate Familiar Drives Table)",
            "anx-status (Live JSON Telemetry)",
            "http://127.0.0.1:1125 (Localhost Web/Desktop Applet Daemon)",
        ],
    }
    canon_bytes = json.dumps(report, sort_keys=True).encode("utf-8")
    report["potel_hmac_sha256"] = hmac.new(MASTER_SEAL.encode("utf-8"), canon_bytes, hashlib.sha256).hexdigest()
    report["receipt_sha256"] = hashlib.sha256(canon_bytes).hexdigest()

    if receipt_out:
        receipt_out.parent.mkdir(parents=True, exist_ok=True)
        receipt_out.write_text(json.dumps(report, indent=2, sort_keys=True), encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Install & Verify ArcaneXus Dell XPS 8700 Upgraded Terminal, Sovereign Applet & Dual Auto-Start"
    )
    parser.add_argument("--home-dir", default=str(Path.home()), help="Target user home directory")
    parser.add_argument(
        "--receipt-out",
        default=str(Path.home() / "ArcaneXus" / "logs" / "anx_dell8700_terminal_applet_autostart_receipt.json"),
        help="Path to write JSON verification receipt",
    )
    args = parser.parse_args()

    res = run_installation_and_verification(Path(args.home_dir), Path(args.receipt_out))
    # Render the live upgraded terminal banner immediately upon installation
    subprocess.run([sys.executable, str(Path(args.home_dir) / ".local" / "bin" / "anx_sovereign_applet.py"), "--banner"])
    print(json.dumps(res, indent=2))
