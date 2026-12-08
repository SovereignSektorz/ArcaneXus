#!/usr/bin/env python3
"""Strict MorningStar turn contract and read-only XCover tool boundary.

No model calls, shell execution, dynamic imports, or mutating tools are enabled.
This is the validator/dispatcher foundation, not a persistent operator loop.
"""
from __future__ import annotations
import json
import math
import socket
import sys
from pathlib import Path
from typing import Callable

ROOT = Path.home() / "ArcaneXus"
HALT_FILE = Path.home() / ".ax_halt"
TURN_KEYS = {"think", "tool", "args", "dry", "conf"}
MAX_THINK = 4000
SAFE = "safe"

from command_registry import runtime_tool_specs

TOOLS = runtime_tool_specs()


class TurnError(ValueError):
    pass


def _exact_int(value) -> bool:
    return type(value) is int


def parse_turn(raw: str) -> dict:
    try:
        obj = json.loads(raw)
    except Exception as exc:
        raise TurnError(f"invalid JSON: {exc}") from exc
    if type(obj) is not dict:
        raise TurnError("turn must be one JSON object")
    if set(obj) != TURN_KEYS:
        raise TurnError(f"turn keys must be exactly: {sorted(TURN_KEYS)}")
    if type(obj["think"]) is not str or len(obj["think"]) > MAX_THINK:
        raise TurnError("think must be a string no longer than 4000 characters")
    if type(obj["tool"]) is not str or obj["tool"] not in TOOLS:
        raise TurnError("tool is not in the explicit allowlist")
    if type(obj["args"]) is not dict:
        raise TurnError("args must be an object")
    if type(obj["dry"]) is not bool:
        raise TurnError("dry must be a boolean")
    if isinstance(obj["conf"], bool) or not isinstance(obj["conf"], (int, float)):
        raise TurnError("conf must be a number, not a boolean")
    if not math.isfinite(float(obj["conf"])) or not 0.0 <= float(obj["conf"]) <= 1.0:
        raise TurnError("conf must be between 0.0 and 1.0")
    spec = TOOLS[obj["tool"]]
    keys = set(obj["args"])
    if not spec["required"].issubset(keys):
        raise TurnError(f"missing args: {sorted(spec['required'] - keys)}")
    if not keys.issubset(spec["required"] | spec["optional"]):
        raise TurnError(f"unknown args: {sorted(keys - spec['required'] - spec['optional'])}")
    if obj["tool"] == "probe.loopback":
        port = obj["args"]["port"]
        if not _exact_int(port) or not 1 <= port <= 65535:
            raise TurnError("port must be an integer from 1 to 65535")
    return obj


def _probe(port: int) -> dict:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(0.5)
    try:
        result = sock.connect_ex(("127.0.0.1", port))
        return {"port": port, "reachable": result == 0, "scope": "loopback"}
    finally:
        sock.close()


def _svc_status() -> dict:
    return {"ports": [_probe(port) for port in (1121, 1125, 11434)],
            "execution": "DISABLED", "scope": "local-loopback"}


def _ledger_verify() -> dict:
    ledger_dir = str(ROOT / "06_Ledger")
    if ledger_dir not in sys.path:
        sys.path.insert(0, ledger_dir)
    import chain
    return chain.verify_chain(ROOT / "06_Ledger" / "events.jsonl")


HANDLERS: dict[str, Callable[[dict], dict]] = {
    "svc.status": lambda args: _svc_status(),
    "ledger.verify": lambda args: _ledger_verify(),
    "probe.loopback": lambda args: _probe(args["port"]),
}


def execute_validated(turn: dict, halt_file: Path = HALT_FILE,
                      event_sink: Callable[[str, dict], None] | None = None) -> dict:
    if halt_file.exists():
        return {"status": "HALTED", "executed": False}
    spec = TOOLS[turn["tool"]]
    if spec["class"] != SAFE:
        return {"status": "DENIED", "reason": "tool class is not enabled", "executed": False}
    if turn["dry"]:
        return {"status": "DRY_RUN_VALIDATED", "executed": False,
                "tool": turn["tool"], "conf": float(turn["conf"])}
    if event_sink:
        event_sink("TOOL_PROPOSED", {"tool": turn["tool"], "conf": float(turn["conf"])})
    result = HANDLERS[turn["tool"]](turn["args"])
    if event_sink:
        event_sink("TOOL_RESULT", {"tool": turn["tool"], "result": result})
    return {"status": "COMPLETED", "executed": True, "tool": turn["tool"], "result": result}


def run_turn(raw: str, halt_file: Path = HALT_FILE,
             event_sink: Callable[[str, dict], None] | None = None) -> dict:
    # Check the human kill switch before parsing or considering model output.
    if halt_file.exists():
        return {"status": "HALTED", "executed": False}
    return execute_validated(parse_turn(raw), halt_file=halt_file, event_sink=event_sink)
