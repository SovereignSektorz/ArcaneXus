#!/usr/bin/env python3
import json
import subprocess
import time
from pathlib import Path

STATE_PATH = Path.home() / "ArcaneXus/06_Wallet_Integration/wallet_state.json"

MY_EVM_WALLETS = {
    "0x173E4467356c13682fDeb1f512A0d3cD5BFFBA11": "MetaMask Prime (1121 ROOT)",
    "0xC345C07229307d4f1c7935aD2cAe48e390215808": "Audit Wallet 6 (Funded ETH/Base)",
    "0xAbc2C3DAfFa4c1963299DA225c25f2aa7d4ddf62": "Audit Wallet 5 (Funded Base USDC)",
    "0xdd0db373783b2AF09788A2720c87367344e8C282": "Spendable Bounty EVM (Go-Hybrid)",
    "0x150818606b7cfef3d6acc408009e9878ff34db61": "Audit Wallet 3",
    "0x55082a8499f65336222668167c5045561591ed9b": "Check Wallet 4",
    "0x53Db454a5eac9e42618d4405C92F463A8A562776": "Check Wallet 7",
    "0xF56366Ed5731A5d424e686eb594FC8982BcEbbe1": "Transfer Payout Wallet 8",
    "0x85A19c533C87CcbF9459b609C05c733BF189890e": "Base USDC Fallback Wallet 9",
    "0x4E248Ba82B6f8A6D6a3EFfF48dFE402a8e6d01e3": "Recovered Transfer Wallet",
}

MY_RTC_WALLETS = [
    "RTCcaece697b88c529929e235601b4d6e38158e76f3",
    "RTCf9a203ecaa53eea0f5e2f0ec9cba10e73a4fff82",
    "RTCfb884c0b05d258020dcd2331e2fc9b78b0030e69",
]

MY_SOL_WALLETS = [
    "BGNQH4e8YjVVmarFmwng7Ja8tf7GuBYTua6znxZhSxgo",
]

CHAINS = {
    "0x1": {
        "name": "Ethereum",
        "sym": "ETH",
        "rpc": "https://ethereum-rpc.publicnode.com",
        "tokens": [
            ("USDC", "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48", 6),
            ("USDT", "0xdAC17F958D2ee523a2206206994597C13D831ec7", 6),
            ("DAI",  "0x6B175474E89094C44Da98b954EedeAC495271d0F", 18),
        ],
    },
    "0x89": {
        "name": "Polygon",
        "sym": "POL",
        "rpc": "https://polygon-bor-rpc.publicnode.com",
        "tokens": [
            ("USDC",   "0x3c499c542cEF5E3811e1192ce70d8cC03d5c3359", 6),
            ("USDC.e", "0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174", 6),
        ],
    },
    "0x2105": {
        "name": "Base",
        "sym": "ETH",
        "rpc": "https://base-rpc.publicnode.com",
        "tokens": [
            ("USDC",  "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913", 6),
            ("USDbC", "0xd9aAEc86B65D86f6A7B5B1b0c42FFA531710b6CA", 6),
        ],
    },
    "0xa4b1": {
        "name": "Arbitrum",
        "sym": "ETH",
        "rpc": "https://arbitrum-one-rpc.publicnode.com",
        "tokens": [
            ("USDC", "0xaf88d065e77c8cC2239327C5EDb3A432268e5831", 6),
        ],
    },
    "0xa": {
        "name": "Optimism",
        "sym": "ETH",
        "rpc": "https://optimism-rpc.publicnode.com",
        "tokens": [
            ("USDC", "0x0b2C639c533813f4Aa9D7837CAf62653d097Ff85", 6),
        ],
    },
}

def curl_json(url, payload=None, extra_headers=None):
    cmd = ["curl", "-sS", "-k", "-L", "--max-time", "12"]
    if extra_headers:
        for k, v in extra_headers.items():
            cmd += ["-H", f"{k}: {v}"]
    if payload is not None:
        cmd += ["-X", "POST", "-H", "Content-Type: application/json"]
        cmd += ["-d", json.dumps(payload)]
    cmd.append(url)
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0 or not r.stdout.strip():
        return None
    try:
        return json.loads(r.stdout)
    except Exception:
        return None

def main():
    non_zero = []
    evm_results = {}

    print("=== PERSONAL EVM WALLETS ===")
    for addr, label in MY_EVM_WALLETS.items():
        evm_results[addr] = {"label": label, "chains": {}}
        hits = []
        for cid, cfg in CHAINS.items():
            cname = cfg["name"]
            sym = cfg["sym"]
            rpc = cfg["rpc"]
            res = curl_json(rpc, {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "eth_getBalance",
                "params": [addr, "latest"],
            })
            raw_wei = res.get("result") if res else None
            wei = int(raw_wei, 16) if raw_wei not in (None, "0x") else 0
            if wei > 0:
                val = wei / 1e18
                hits.append(f"{cname}: {val:.6f} {sym}")
                non_zero.append(f"{label} ({addr}) | {cname}: {val:.6f} {sym}")
            evm_results[addr]["chains"][cid] = {"native": wei / 1e18, "tokens": {}}
            for tsym, taddr, dec in cfg["tokens"]:
                data = "0x70a08231" + addr[2:].lower().rjust(64, "0")
                tres = curl_json(rpc, {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "eth_call",
                    "params": [{"to": taddr, "data": data}, "latest"],
                })
                raw_tok = tres.get("result") if tres else None
                raw = int(raw_tok, 16) if raw_tok not in (None, "0x") else 0
                if raw > 0:
                    tval = raw / (10 ** dec)
                    hits.append(f"{cname}: {tval:.6f} {tsym}")
                    non_zero.append(f"{label} ({addr}) | {cname}: {tval:.6f} {tsym}")
                evm_results[addr]["chains"][cid]["tokens"][tsym] = raw / (10 ** dec)
        print(f"  [{label}] {addr} -> {', '.join(hits) if hits else '0.00'}")

    print("\n=== PERSONAL RUSTCHAIN RTC WALLETS ===")
    rtc_results = {}
    for raddr in MY_RTC_WALLETS:
        url = f"https://50.28.86.131/wallet/balance?miner_id={raddr}"
        data = curl_json(url, extra_headers={"Host": "rustchain.org"})
        rtc_results[raddr] = data
        bal = float(data.get("amount_rtc", 0) or 0) if isinstance(data, dict) else 0
        print(f"  {raddr} -> {bal} RTC")
        if bal > 0:
            non_zero.append(f"RTC {raddr} | RustChain: {bal} RTC")

    print("\n=== PERSONAL SOLANA WALLETS ===")
    sol_results = {}
    for saddr in MY_SOL_WALLETS:
        sres = curl_json("https://api.mainnet-beta.solana.com", {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "getBalance",
            "params": [saddr],
        })
        lamports = (sres or {}).get("result", {}).get("value", 0)
        sol = lamports / 1e9
        sol_results[saddr] = sol
        print(f"  {saddr} -> {sol:.6f} SOL")
        if lamports > 0:
            non_zero.append(f"SOL {saddr} | Solana: {sol:.6f} SOL")

    print("\n=== VERIFIED LIVE BALANCES SUMMARY ===")
    print("\n".join(non_zero) if non_zero else "NONE")

    STATE_PATH.write_text(json.dumps({
        "node": "1121 ROOT",
        "identity": "SOV-MS-001",
        "primaryMetaMask": "0x173E4467356c13682fDeb1f512A0d3cD5BFFBA11",
        "lastScan": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "nonZero": non_zero,
        "evm": evm_results,
        "rustchain": rtc_results,
        "solana": sol_results,
    }, indent=2))

if __name__ == "__main__":
    main()
