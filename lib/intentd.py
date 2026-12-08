#!/data/data/com.termux/files/usr/bin/python
import datetime
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import uuid

ROOT = pathlib.Path.home() / "ArcaneXus"
LEDGER = ROOT / "ledger"
DOCTRINE = ROOT / "INTENT.md"

TRANSITIONS = {
    "PROPOSED": {"ARMED", "ABORTED"},
    "ARMED": {"RUNNING", "ABORTED"},
    "RUNNING": {"VERIFIED", "ABORTED"},
    "VERIFIED": {"SEALED"},
    "SEALED": set(),
    "ABORTED": set(),
}

def journal(iid, event, payload=""):
    subprocess.run(
        [str(ROOT / "lib/journal.sh"), iid, event, payload],
        check=True,
        stdout=subprocess.DEVNULL,
    )

def load(iid):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", iid):
        raise SystemExit("Invalid intent ID")
    path = LEDGER / f"{iid}.json"
    if not path.is_file():
        raise SystemExit("Unknown intent")
    return json.loads(path.read_text())

def save(rec):
    path = LEDGER / f"{rec['id']}.json"
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(rec, indent=2) + "\n")
    os.replace(tmp, path)

def move(rec, state):
    if state not in TRANSITIONS[rec["state"]]:
        raise SystemExit(f"Illegal transition {rec['state']} -> {state}")
    rec["state"] = state
    rec["history"].append({
        "state": state,
        "at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    })
    save(rec)
    journal(rec["id"], "state:" + state)

def intend(description, ceiling="confirm"):
    if ceiling not in ("observe", "confirm", "autonomous"):
        raise SystemExit("Invalid autonomy ceiling")
    iid = datetime.datetime.now().strftime("%Y%m%dT%H%M%S") + "-" + uuid.uuid4().hex[:6]
    rec = {
        "id": iid,
        "intent": description,
        "state": "PROPOSED",
        "ceiling": ceiling,
        "created": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "history": [{"state": "PROPOSED"}],
        "steps_verified": 0,
        "evidence": [],
    }
    save(rec)
    journal(iid, "created", description)
    print(iid)

def plan(iid):
    load(iid)
    path = LEDGER / f"{iid}.plan.jsonl"
    if path.exists():
        raise SystemExit("Plan already exists; refusing overwrite")
    template = {
        "cmd": "printf 'replace this with a reviewed command'",
        "expect": "contains:replace this",
        "timeout": 30,
        "rollback": None,
        "egress": False,
    }
    path.write_text(json.dumps(template) + "\n")
    print(path)

def arm(iid):
    rec = load(iid)
    path = LEDGER / f"{iid}.plan.jsonl"
    if not path.is_file():
        raise SystemExit("No plan")
    steps = [json.loads(x) for x in path.read_text().splitlines() if x.strip()]
    if not steps or len(steps) > 40:
        raise SystemExit("Plan must contain 1–40 steps")
    for step in steps:
        if not all(k in step for k in ("cmd", "expect", "timeout", "rollback", "egress")):
            raise SystemExit("Incomplete plan step")
        if not isinstance(step["timeout"], int) or not 1 <= step["timeout"] <= 120:
            raise SystemExit("Invalid timeout")
        if not isinstance(step["cmd"], str) or not step["cmd"].strip():
            raise SystemExit("Empty command")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    rec["plan_sha256"] = digest
    rec["step_count"] = len(steps)
    save(rec)
    journal(iid, "plan-armed", digest)
    move(rec, "ARMED")

def check(expect, rc, output):
    kind, sep, arg = expect.partition(":")
    if not sep:
        return False
    if kind == "exit":
        return rc == int(arg)
    if kind == "contains":
        return arg in output
    if kind == "regex":
        return re.search(arg, output) is not None
    return False

def run(iid):
    rec = load(iid)
    if rec["state"] != "ARMED":
        raise SystemExit("Intent is not ARMED")
    planfile = LEDGER / f"{iid}.plan.jsonl"
    if hashlib.sha256(planfile.read_bytes()).hexdigest() != rec["plan_sha256"]:
        raise SystemExit("Plan changed after arming")
    steps = [json.loads(x) for x in planfile.read_text().splitlines() if x.strip()]
    move(rec, "RUNNING")
    for n, step in enumerate(steps, 1):
        journal(iid, f"step:{n}:begin", step["cmd"])
        env = os.environ.copy()
        env["AX_INTENT"] = iid
        if step["egress"]:
            if rec["ceiling"] != "autonomous":
                journal(iid, f"step:{n}:blocked", "egress ceiling")
                move(rec, "ABORTED")
                raise SystemExit("Egress exceeds autonomy ceiling")
            env["AX_ALLOW_EGRESS"] = "1"
        try:
            result = subprocess.run(
                step["cmd"],
                shell=True,
                executable="/data/data/com.termux/files/usr/bin/bash",
                capture_output=True,
                text=True,
                timeout=step["timeout"],
                env=env,
            )
        except subprocess.TimeoutExpired:
            journal(iid, f"step:{n}:timeout")
            move(rec, "ABORTED")
            raise SystemExit("Step timed out")
        output = (result.stdout + result.stderr)[-4000:]
        if not check(step["expect"], result.returncode, output):
            journal(iid, f"step:{n}:failed", output)
            move(rec, "ABORTED")
            raise SystemExit(f"Step {n} failed expectation")
        evidence = {
            "step": n,
            "exit": result.returncode,
            "output_sha256": hashlib.sha256(output.encode()).hexdigest(),
            "expect": step["expect"],
        }
        rec = load(iid)
        rec["evidence"].append(evidence)
        rec["steps_verified"] += 1
        save(rec)
        journal(iid, f"step:{n}:verified", json.dumps(evidence))
    rec = load(iid)
    move(rec, "VERIFIED")

def seal(iid):
    rec = load(iid)
    if rec["state"] != "VERIFIED":
        raise SystemExit("Cannot seal unverified intent")
    if rec["steps_verified"] != rec["step_count"]:
        raise SystemExit("Missing step evidence")
    subprocess.run([str(ROOT / "runtime/verify-journal.sh")], check=True)
    rec["sealed_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    move(rec, "SEALED")
    print("SEALED", iid)

def abort(iid):
    rec = load(iid)
    move(rec, "ABORTED")

def show(iid):
    print(json.dumps(load(iid), indent=2))

def ls(state=None):
    for path in sorted(LEDGER.glob("*.json")):
        rec = json.loads(path.read_text())
        if state is None or rec["state"] == state:
            print(rec["id"], rec["state"], rec["intent"])

def main():
    if len(sys.argv) < 2:
        raise SystemExit("intentd.py intend|plan|arm|run|seal|abort|show|ls ...")
    cmd, *args = sys.argv[1:]
    actions = {
        "intend": intend,
        "plan": plan,
        "arm": arm,
        "run": run,
        "seal": seal,
        "abort": abort,
        "show": show,
        "ls": ls,
    }
    if cmd not in actions:
        raise SystemExit("Unknown command")
    actions[cmd](*args)

if __name__ == "__main__":
    main()
