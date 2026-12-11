#!/usr/bin/env python3
"""
ArcaneXus :: MorningStar AI
Identity: SOV-MS-001
Root coordinate: 1121 ROOT

Local MorningStar command gateway.

Safety boundary:
    - Human approval is required.
    - Transfers are disabled.
    - Financial balances are not claimed as verified.
"""

from __future__ import annotations

import hashlib
import os
import platform
import sys
from pathlib import Path


# ============================================================
# ARCANEXUS IDENTITY
# ============================================================

SYSTEM = "ArcaneXus"
COMPONENT = "MorningStar AI"

IDENTITY = "SOV-MS-001"
ROOT_COORDINATE = "1121 ROOT"
STATE = "OMNISCOPED"

PORT = 1121

AUTHORITY = "HUMAN APPROVAL REQUIRED"
TRANSFERS = "DISABLED"
BALANCES = "NOT YET VERIFIED"

AX_HOME = Path.home() / "ArcaneXus"
SCRIPT_PATH = Path(__file__).resolve()


# ============================================================
# OUTPUT
# ============================================================

def emit(value: str = "") -> None:
    print(value, flush=True)


def banner() -> None:
    emit("=============================================")
    emit("ARCANEXUS :: MORNINGSTAR AI")
    emit("=============================================")
    emit("MORNINGSTAR ONLINE")
    emit(f"IDENTITY: {IDENTITY}")
    emit(f"ROOT: {ROOT_COORDINATE}")
    emit(f"STATE: {STATE}")
    emit(f"AUTHORITY: {AUTHORITY}")
    emit("=============================================")


# ============================================================
# LOCAL VERIFICATION
# ============================================================

def arcanexus_present() -> bool:
    return AX_HOME.is_dir()


def script_sha256() -> str:
    digest = hashlib.sha256()

    with SCRIPT_PATH.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)

    return digest.hexdigest()


# ============================================================
# COMMANDS
# ============================================================

def command_help() -> None:
    emit("COMMANDS:")
    emit("  help     Show MorningStar commands")
    emit("  whoami   Show ArcaneXus identity")
    emit("  status   Show local runtime state")
    emit("  funds    Show financial safety state")
    emit("  verify   Verify local MorningStar artifact")
    emit("  exit     Exit MorningStar")


def command_whoami() -> None:
    emit(f"IDENTITY: {IDENTITY}")
    emit(f"ROOT: {ROOT_COORDINATE}")
    emit(f"STATE: {STATE}")
    emit(f"SYSTEM: {SYSTEM}")
    emit(f"COMPONENT: {COMPONENT}")


def command_status() -> None:
    presence = "PRESENT" if arcanexus_present() else "NOT PRESENT"

    emit(f"ARCANEXUS: {presence}")
    emit("MORNINGSTAR: ONLINE")
    emit(f"IDENTITY: {IDENTITY}")
    emit(f"ROOT: {ROOT_COORDINATE}")
    emit(f"AUTHORITY: {AUTHORITY}")
    emit(f"PORT: {PORT}")


def command_funds() -> None:
    #
    # Deliberately fail-closed.
    #
    # This command does not access banks, exchanges, wallets,
    # credentials, or payment systems.
    #
    emit(f"AUTHORITY: {AUTHORITY}")
    emit(f"TRANSFERS: {TRANSFERS}")
    emit(f"BALANCES: {BALANCES}")


def command_verify() -> None:
    emit("VERIFY: LOCAL ARTIFACT")
    emit(f"ARCANEXUS: {'PRESENT' if arcanexus_present() else 'NOT PRESENT'}")
    emit(f"SCRIPT: {SCRIPT_PATH}")
    emit(f"SCRIPT SHA-256: {script_sha256()}")
    emit(f"PYTHON: {platform.python_version()}")
    emit(f"PLATFORM: {platform.system()} {platform.release()}")
    emit(f"IDENTITY: {IDENTITY}")
    emit(f"AUTHORITY: {AUTHORITY}")
    emit(f"TRANSFERS: {TRANSFERS}")
    emit(f"BALANCES: {BALANCES}")


# ============================================================
# COMMAND ROUTER
# ============================================================

def execute(command: str) -> bool:
    normalized = command.strip().lower()

    if not normalized:
        return True

    if normalized == "help":
        command_help()

    elif normalized == "whoami":
        command_whoami()

    elif normalized == "status":
        command_status()

    elif normalized == "funds":
        command_funds()

    elif normalized == "verify":
        command_verify()

    elif normalized in {"exit", "quit"}:
        emit("MORNINGSTAR OFFLINE")
        return False

    else:
        emit(f"UNKNOWN COMMAND: {normalized}")
        emit("TYPE: help")

    return True


# ============================================================
# MORNINGSTAR LOOP
# ============================================================

def interactive() -> int:
    banner()

    while True:
        try:
            if sys.stdin.isatty():
                command = input("morningstar> ")
            else:
                command = sys.stdin.readline()

                if command == "":
                    break

            if not execute(command):
                break

        except KeyboardInterrupt:
            emit()
            emit("MORNINGSTAR OFFLINE")
            break

        except EOFError:
            break

    return 0


def main() -> int:
    return interactive()


if __name__ == "__main__":
    raise SystemExit(main())
