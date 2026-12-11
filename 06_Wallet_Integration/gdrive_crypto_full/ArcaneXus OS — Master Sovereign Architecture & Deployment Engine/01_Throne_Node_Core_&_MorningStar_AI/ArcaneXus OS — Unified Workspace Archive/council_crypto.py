#!/usr/bin/env python3
"""
MorningStar AI Council - Cryptographic Envelope & RBAC Bitmask Engine
"""
import hmac
import hashlib
import json
import time
from typing import Dict, Any, Tuple

COUNCIL_CORES: Dict[str, Dict[str, Any]] = {
    "01_EXECUTIVE": {
        "symbol": "G_E",
        "cap_mask": 0x71451121,
        "sig_prefix": "da8fea453d86bc9e",
        "secret_key": b"SOV_SECRET_EXECUTIVE_1121_da8fea45",
    },
    "02_EXPLORER": {
        "symbol": "G_X",
        "cap_mask": 0x71451122,
        "sig_prefix": "08151416f0d92b3a",
        "secret_key": b"SOV_SECRET_EXPLORER_1121_08151416",
    },
    "03_VALIDATOR": {
        "symbol": "G_V",
        "cap_mask": 0x71451123,
        "sig_prefix": "d835fcbe7e4a11f2",
        "secret_key": b"SOV_SECRET_VALIDATOR_1121_d835fcbe",
    },
    "04_ECONOMIST": {
        "symbol": "G_M",
        "cap_mask": 0x71451124,
        "sig_prefix": "f713c0f819ec4401",
        "secret_key": b"SOV_SECRET_ECONOMIST_1121_f713c0f8",
    },
    "05_ORCHESTRATOR": {
        "symbol": "G_O",
        "cap_mask": 0x71451125,
        "sig_prefix": "7a36879fbf920c7e",
        "secret_key": b"SOV_SECRET_ORCHESTRATOR_1121_7a36879f",
    },
    "06_CHRONICLE": {
        "symbol": "G_C",
        "cap_mask": 0x71451126,
        "sig_prefix": "3389e9c836fa501d",
        "secret_key": b"SOV_SECRET_CHRONICLE_1121_3389e9c8",
    },
}

class CouncilCryptoEngine:
    @staticmethod
    def canonical_serialize(payload: Dict[str, Any]) -> bytes:
        return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")

    @classmethod
    def sign_payload(cls, core_id: str, payload: Dict[str, Any]) -> str:
        if core_id not in COUNCIL_CORES:
            raise ValueError(f"Unknown Council Core: {core_id}")
        core = COUNCIL_CORES[core_id]
        serialized = cls.canonical_serialize(payload)
        mac = hmac.new(core["secret_key"], serialized, hashlib.sha256).hexdigest()
        return f"{core['sig_prefix']}{mac}"

    @classmethod
    def verify_envelope(cls, envelope: Dict[str, Any]) -> Tuple[bool, str]:
        sender = envelope.get("sender")
        cap_mask_raw = envelope.get("cap_mask")
        signature = envelope.get("signature", "")
        payload = envelope.get("payload", {})

        if sender not in COUNCIL_CORES:
            return False, f"Unauthorized Core Sender: {sender}"

        core = COUNCIL_CORES[sender]
        cap_mask = int(cap_mask_raw, 16) if isinstance(cap_mask_raw, str) else int(cap_mask_raw)

        if cap_mask != core["cap_mask"]:
            return False, f"Capability Mask mismatch for {sender}"

        if not signature.startswith(core["sig_prefix"]):
            return False, f"Signature prefix invalid for {sender}"

        expected_mac = signature[len(core["sig_prefix"]):]
        serialized = cls.canonical_serialize(payload)
        computed_mac = hmac.new(core["secret_key"], serialized, hashlib.sha256).hexdigest()

        if not hmac.compare_digest(expected_mac, computed_mac):
            return False, "Cryptographic signature verification failed"

        return True, "Verification successful"
