#!/usr/bin/env python3
"""Sign transaction-bound authority evidence. Run on device only.
Usage: sign_authority.py <transaction_id>"""
import base64, json, secrets, subprocess, sys, tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
txid = sys.argv[1]
now = datetime.now(timezone.utc)
payload = {"schema": "arcanexus.authority.evidence.v1", "subject": "1121 ROOT",
 "scope": "arcanexus.t6.commit", "transaction_id": txid,
 "issued_at": now.isoformat().replace("+00:00", "Z"),
 "expires_at": (now + timedelta(seconds=300)).isoformat().replace("+00:00", "Z"),
 "grant_id": "grant-" + secrets.token_hex(8), "nonce": secrets.token_hex(16),
 "key_id": "authority-root-1"}
canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()
with tempfile.TemporaryDirectory() as td:
    p, s = Path(td)/"payload.json", Path(td)/"sig.bin"
    p.write_bytes(canonical)
    subprocess.run(["openssl","pkeyutl","-sign","-inkey",str(ROOT/"00_Void/authority_root.pem"),
                    "-rawin","-in",str(p),"-out",str(s)], check=True)
    sig = s.read_bytes()
env = {"payload": payload, "signature_b64": base64.b64encode(sig).decode()}
(ROOT/"00_Void/authority_evidence.json").write_text(json.dumps(env, indent=2))
print("evidence signed for", txid, "valid 300s")
