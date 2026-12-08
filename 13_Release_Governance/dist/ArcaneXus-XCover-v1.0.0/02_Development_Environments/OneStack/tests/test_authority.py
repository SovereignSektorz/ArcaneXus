import base64
import hashlib
import json
import shutil
import subprocess
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from anx.authority import SignedAuthorityEvidenceVerifier
from anx.commit import T6T7Committer


class SignedAuthorityEvidenceTests(unittest.TestCase):
    def setUp(self):
        if not shutil.which("openssl"):
            self.skipTest("OpenSSL unavailable")
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.private = self.root / "private.pem"
        self.public = self.root / "public.pem"
        subprocess.run(["openssl", "genpkey", "-algorithm", "ED25519", "-out", str(self.private)],
                       check=True, capture_output=True)
        subprocess.run(["openssl", "pkey", "-in", str(self.private), "-pubout", "-out", str(self.public)],
                       check=True, capture_output=True)
        self.trust = self.root / "trust.json"
        self.evidence = self.root / "evidence.json"
        pub = self.public.read_bytes()
        self.trust.write_text(json.dumps({
            "schema": "arcanexus.authority.trust.v1",
            "key_id": "test-root-key",
            "public_key_sha256": hashlib.sha256(pub).hexdigest(),
        }))
        self.candidate = {
            "actor": "1121 ROOT",
            "source_hash": "source-hash",
            "program_digest": "program-digest",
            "scratch_digest": "scratch-digest",
            "committed": ["derived"],
        }

    def tearDown(self):
        self.temp.cleanup()

    def write_evidence(self, *, transaction_id=None, expired=False, tamper=False):
        now = datetime.now(timezone.utc)
        issued = now - timedelta(seconds=2)
        expires = now - timedelta(seconds=1) if expired else now + timedelta(seconds=120)
        payload = {
            "schema": "arcanexus.authority.evidence.v1",
            "subject": "1121 ROOT",
            "scope": "arcanexus.t6.commit",
            "transaction_id": transaction_id or T6T7Committer.transaction_id(self.candidate),
            "issued_at": issued.isoformat(),
            "expires_at": expires.isoformat(),
            "grant_id": "grant-test-001",
            "nonce": "0123456789abcdef0123456789abcdef",
            "key_id": "test-root-key",
        }
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()
        payload_file = self.root / "payload.json"
        signature_file = self.root / "signature.bin"
        payload_file.write_bytes(canonical)
        subprocess.run(["openssl", "pkeyutl", "-sign", "-inkey", str(self.private),
                        "-rawin", "-in", str(payload_file), "-out", str(signature_file)],
                       check=True, capture_output=True)
        signature = signature_file.read_bytes()
        if tamper:
            signature = bytes([signature[0] ^ 1]) + signature[1:]
        self.evidence.write_text(json.dumps({
            "payload": payload,
            "signature_b64": base64.b64encode(signature).decode("ascii"),
        }))

    def verifier(self):
        return SignedAuthorityEvidenceVerifier(
            public_key=self.public, trust_file=self.trust, evidence_file=self.evidence
        )

    def test_valid_signed_evidence_is_accepted_and_transaction_bound(self):
        txid = T6T7Committer.transaction_id(self.candidate)
        self.write_evidence()
        decision = self.verifier()({}, self.candidate)
        self.assertTrue(decision.verified, decision.reason)
        self.assertEqual(decision.subject, "1121 ROOT")
        self.assertEqual(decision.scope, "arcanexus.t6.commit")
        self.assertEqual(decision.transaction_id, txid)
        self.assertTrue(decision.evidence_digest)

    def test_missing_evidence_fails_closed(self):
        decision = self.verifier()({}, self.candidate)
        self.assertFalse(decision.verified)

    def test_bad_signature_fails_closed(self):
        self.write_evidence(tamper=True)
        self.assertFalse(self.verifier()({}, self.candidate).verified)

    def test_expired_evidence_fails_closed(self):
        self.write_evidence(expired=True)
        self.assertFalse(self.verifier()({}, self.candidate).verified)

    def test_wrong_transaction_fails_closed(self):
        self.write_evidence(transaction_id="different-transaction")
        self.assertFalse(self.verifier()({}, self.candidate).verified)

    def test_unpinned_public_key_fails_closed(self):
        self.write_evidence()
        self.trust.write_text(json.dumps({
            "schema": "arcanexus.authority.trust.v1",
            "key_id": "test-root-key",
            "public_key_sha256": "0" * 64,
        }))
        self.assertFalse(self.verifier()({}, self.candidate).verified)


if __name__ == "__main__":
    unittest.main(verbosity=2)
