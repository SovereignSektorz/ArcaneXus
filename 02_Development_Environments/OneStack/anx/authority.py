"""Ed25519-backed, transaction-bound 1121 ROOT authority evidence verifier.

The verifier fails closed unless a public key, separately pinned fingerprint,
and signed short-lived evidence envelope are provisioned by the authority owner.
"""
from __future__ import annotations
import base64
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from typing import Any

from .commit import AuthorityDecision, T6T7Committer

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_PUBLIC_KEY = ROOT / "00_Void" / "authority_root.pub.pem"
DEFAULT_TRUST = ROOT / "00_Void" / "authority_trust.json"
DEFAULT_EVIDENCE = ROOT / "00_Void" / "authority_evidence.json"
SCOPE = "arcanexus.t6.commit"
SCHEMA = "arcanexus.authority.evidence.v1"


class SignedAuthorityEvidenceVerifier:
    def __init__(self, *, public_key: Path = DEFAULT_PUBLIC_KEY,
                 trust_file: Path = DEFAULT_TRUST,
                 evidence_file: Path = DEFAULT_EVIDENCE,
                 openssl: str | None = None):
        self.public_key = Path(public_key)
        self.trust_file = Path(trust_file)
        self.evidence_file = Path(evidence_file)
        self.openssl = openssl or shutil.which("openssl")

    def __call__(self, intent: dict[str, Any], candidate: dict[str, Any]) -> AuthorityDecision:
        txid = T6T7Committer.transaction_id(candidate)
        try:
            if not self.openssl:
                raise ValueError("OpenSSL is unavailable")
            public_bytes = self.public_key.read_bytes()
            trust = json.loads(self.trust_file.read_text(encoding="utf-8"))
            envelope = json.loads(self.evidence_file.read_text(encoding="utf-8"))
            if trust.get("schema") != "arcanexus.authority.trust.v1":
                raise ValueError("authority trust schema is missing or invalid")
            fingerprint = hashlib.sha256(public_bytes).hexdigest()
            if trust.get("public_key_sha256") != fingerprint:
                raise ValueError("public-key fingerprint does not match pinned trust")
            payload = envelope.get("payload")
            if not isinstance(payload, dict):
                raise ValueError("signed evidence payload is missing")
            required = {
                "schema", "subject", "scope", "transaction_id", "issued_at",
                "expires_at", "grant_id", "nonce", "key_id",
            }
            if not required.issubset(payload):
                raise ValueError("signed evidence fields are incomplete")
            if payload["schema"] != SCHEMA:
                raise ValueError("unsupported authority evidence schema")
            if payload["subject"] != "1121 ROOT" or payload["scope"] != SCOPE:
                raise ValueError("authority subject or scope mismatch")
            if payload["transaction_id"] != txid:
                raise ValueError("authority evidence is not bound to this transaction")
            if payload["key_id"] != trust.get("key_id"):
                raise ValueError("authority key identifier mismatch")
            if not isinstance(payload["grant_id"], str) or not payload["grant_id"]:
                raise ValueError("grant identifier is missing")
            if not isinstance(payload["nonce"], str) or len(payload["nonce"]) < 16:
                raise ValueError("authority nonce is missing or too short")
            issued = datetime.fromisoformat(str(payload["issued_at"]).replace("Z", "+00:00"))
            expires = datetime.fromisoformat(str(payload["expires_at"]).replace("Z", "+00:00"))
            now = datetime.now(timezone.utc)
            if issued.tzinfo is None or expires.tzinfo is None:
                raise ValueError("authority timestamps must include a timezone")
            if issued > now or expires <= now or expires <= issued:
                raise ValueError("authority evidence is not currently valid")
            if (expires - issued).total_seconds() > 300:
                raise ValueError("authority evidence exceeds the 300-second JIT lease")
            canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
            signature = base64.b64decode(envelope.get("signature_b64", ""), validate=True)
            if len(signature) != 64:
                raise ValueError("Ed25519 signature length is invalid")
            with tempfile.TemporaryDirectory(prefix="anx-authority-") as td:
                payload_path = Path(td) / "payload.json"
                signature_path = Path(td) / "signature.bin"
                public_key_path = Path(td) / "authority.pub.pem"
                payload_path.write_bytes(canonical)
                signature_path.write_bytes(signature)
                public_key_path.write_bytes(public_bytes)
                result = subprocess.run(
                    [self.openssl, "pkeyutl", "-verify", "-pubin", "-inkey",
                     str(public_key_path), "-rawin", "-in", str(payload_path),
                     "-sigfile", str(signature_path)],
                    capture_output=True, text=True, timeout=5, check=False,
                )
            if result.returncode != 0:
                raise ValueError("Ed25519 signature verification failed")
            evidence_digest = hashlib.sha256(canonical + signature).hexdigest()
            return AuthorityDecision(True, "1121 ROOT", SCOPE, evidence_digest, txid)
        except Exception as exc:
            return AuthorityDecision(False, "", "", "", txid, str(exc))
