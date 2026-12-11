#!/usr/bin/env python3
"""
==============================================================================
ArcaneXus MorningStar AiOsHeLL - TriKoinz (TKZ-MS-001) JSON-RPC Test Client
==============================================================================
"""

import sys
import json
import urllib.request

def call_rpc(method, params=None, port=8545):
    url = f"http://127.0.0.1:{port}"
    payload = {
        "jsonrpc": "2.0",
        "method": method,
        "params": params or {},
        "id": 1
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        return {"error": str(e)}

if __name__ == "__main__":
    print("[*] Querying local TriKoinz JSON-RPC endpoint...")
    res = call_rpc("tkz_getTelemetry")
    print(json.dumps(res, indent=2))
