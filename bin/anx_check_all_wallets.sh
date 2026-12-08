#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail

python3 - << 'PYEOF'
import json
import subprocess

BASE_RPCS = [
    "https://mainnet.base.org",
    "https://base.llamarpc.com",
    "https://1rpc.io/base",
]
POLYGON_RPCS = [
    "https://polygon-rpc.com",
    "https://1rpc.io/matic",
    "https://polygon.drpc.org",
]
RTC_ENDPOINTS = [
    "https://rustchain.org/wallet/balance?miner_id={addr}",
]

BASE_USDC = "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913"
POLYGON_USDC = "0x3c499c542cEF5E3811e1192ce70d8cC03d5c3359"

EVM_ADDRS = [
    "0x55082a8499f65336222668167c5045561591ed9b",
    "0xAbc2C3DAfFa4c1963299DA225c25f2aa7d4ddf62",
    "0xC345C07229307d4f1c7935aD2cAe48e390215808",
    "0x53Db454a5eac9e42618d4405C92F463A8A562776",
    "0xdd0db373783b2AF09788A2720c87367344e8C282",
]

RTC_ADDRS = [
    "RTCcaece697b88c529929e235601b4d6e38158e76f3",
    "RTCf9a203ecaa53eea0f5e2f0ec9cba10e73a4fff82",
]

def curl_post_json(url, payload_obj):
    cmd = [
        "curl", "-sS", "-L", "--fail", "--tlsv1.2", "--max-time", "15",
        "-X", "POST", url,
        "-H", "Content-Type: application/json",
        "-H", "User-Agent: ArcaneXus/1.0",
        "-d", json.dumps(payload_obj),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"curl rc={res.returncode}: {res.stderr.strip()}")
    data = json.loads(res.stdout)
    if "error" in data:
        raise RuntimeError(f"rpc error: {data['error']}")
    return data.get("result")

def rpc_with_fallback(urls, method, params):
    last_err = None
    for u in urls:
        try:
            return u, curl_post_json(u, {"jsonrpc": "2.0", "method": method, "params": params, "id": 1})
        except Exception as e:
            last_err = f"{u} -> {e}"
    raise RuntimeError(last_err or "all RPC endpoints failed")

def hex_to_dec(hex_str, decimals):
    if not hex_str or hex_str == "0x":
        return 0.0
    return int(hex_str, 16) / (10 ** decimals)

def erc20_balance(urls, contract, owner, decimals):
    padded = owner.lower().replace("0x", "").rjust(64, "0")
    call_data = "0x70a08231" + padded
    _, res = rpc_with_fallback(urls, "eth_call", [{"to": contract, "data": call_data}, "latest"])
    return hex_to_dec(res, decimals)

for addr in EVM_ADDRS:
    print(f"=== EVM: {addr} ===")
    try:
        _, b_eth_hex = rpc_with_fallback(BASE_RPCS, "eth_getBalance", [addr, "latest"])
        b_eth = hex_to_dec(b_eth_hex, 18)
        b_usdc = erc20_balance(BASE_RPCS, BASE_USDC, addr, 6)
        print(f"  Base Mainnet : {b_eth:.8f} ETH | {b_usdc:.6f} USDC")
    except Exception as e:
        print(f"  Base Mainnet : ERR ({e})")

    try:
        _, p_gas_hex = rpc_with_fallback(POLYGON_RPCS, "eth_getBalance", [addr, "latest"])
        p_gas = hex_to_dec(p_gas_hex, 18)
        p_usdc = erc20_balance(POLYGON_RPCS, POLYGON_USDC, addr, 6)
        print(f"  Polygon PoS  : {p_gas:.8f} POL/MATIC | {p_usdc:.6f} USDC")
    except Exception as e:
        print(f"  Polygon PoS  : ERR ({e})")

for rtc in RTC_ADDRS:
    print(f"=== RustChain: {rtc} ===")
    ok = False
    for tmpl in RTC_ENDPOINTS:
        url = tmpl.format(addr=rtc)
        cmd = ["curl", "-sS", "-L", "--fail", "--tlsv1.2", "--max-time", "15", "-H", "Accept: application/json", "-H", "User-Agent: ArcaneXus/1.0", url]
        res = subprocess.run(cmd, capture_output=True, text=True)
        raw = res.stdout.strip()
        if res.returncode == 0 and raw:
            try:
                parsed = json.loads(raw)
                print(f"  RTC Balance  : {json.dumps(parsed)}")
                ok = True
                break
            except json.JSONDecodeError:
                print(f"  RTC Endpoint : ERR (non-JSON / ISP intercept at {url}: {raw[:120]!r})")
        else:
            print(f"  RTC Endpoint : ERR ({url} -> rc={res.returncode} {res.stderr.strip()})")
    if not ok:
        print("  RTC Balance  : UNAVAILABLE")
PYEOF
