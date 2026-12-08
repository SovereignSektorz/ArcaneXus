"""Canonical, non-executing ArcaneXus XCover command registry."""
from dataclasses import asdict, dataclass
from typing import Any

@dataclass(frozen=True)
class Argument:
    name: str
    kind: str
    required: bool
    minimum: int | None = None
    maximum: int | None = None

@dataclass(frozen=True)
class Command:
    command_id: str
    description: str
    classification: str
    implementation: str
    arguments: tuple[Argument, ...] = ()
    enabled: bool = True

COMMANDS = (
    Command("svc.status", "Read local loopback service reachability and execution gate.", "READ_ONLY", "05_Runtime/operator_runtime.py::_svc_status"),
    Command("ledger.verify", "Verify the existing SHA-256 chain-v2 ledger without appending.", "READ_ONLY", "06_Ledger/chain.py::verify_chain"),
    Command("probe.loopback", "Probe one explicitly supplied TCP port on 127.0.0.1.", "READ_ONLY", "05_Runtime/operator_runtime.py::_probe", (Argument("port", "integer", True, 1, 65535),)),
)
_BY_ID = {item.command_id: item for item in COMMANDS}

def get(command_id: str) -> Command | None:
    return _BY_ID.get(command_id)

def validate(command_id: str, args: dict[str, Any]) -> tuple[bool, str]:
    if not isinstance(args, dict):
        return False, "arguments must be an object"
    spec = get(command_id)
    if spec is None or not spec.enabled:
        return False, "command is not registered or enabled"
    declared = {arg.name: arg for arg in spec.arguments}
    unknown = set(args) - set(declared)
    if unknown:
        return False, "unknown arguments: " + ", ".join(sorted(unknown))
    for arg in spec.arguments:
        if arg.required and arg.name not in args:
            return False, "missing argument: " + arg.name
        if arg.name not in args:
            continue
        value = args[arg.name]
        if arg.kind == "integer":
            if type(value) is not int:
                return False, arg.name + " must be an integer"
            if arg.minimum is not None and value < arg.minimum:
                return False, arg.name + " is below minimum"
            if arg.maximum is not None and value > arg.maximum:
                return False, arg.name + " is above maximum"
    return True, "valid"

def describe() -> list[dict[str, Any]]:
    return [{**asdict(command), "arguments": [asdict(a) for a in command.arguments]} for command in COMMANDS]

def runtime_tool_specs() -> dict[str, dict[str, Any]]:
    """Project registry metadata into the existing validator contract."""
    return {
        command.command_id: {
            "class": "safe" if command.classification == "READ_ONLY" else "review",
            "required": {arg.name for arg in command.arguments if arg.required},
            "optional": {arg.name for arg in command.arguments if not arg.required},
        }
        for command in COMMANDS if command.enabled
    }

def status() -> dict[str, Any]:
    return {"registry": "CANONICAL_EDGE_V1", "authority_granted": False, "mutations_enabled": False, "commands": len(COMMANDS), "entries": describe()}
