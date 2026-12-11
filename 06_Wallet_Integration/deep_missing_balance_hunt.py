#!/usr/bin/env python3
import json
import os
import re
import subprocess
from pathlib import Path

HOME = Path.home()

# Expand scan to Downloads, shell histories, hidden dotfiles, and Kali proot home
SCAN_ROOTS = [
    HOME,
    Path("/storage/emulated/0/Download"),
    Path("/storage/6E2C-45C2"),
    Path("/data/data/com.termux/files/usr/var/lib/proot-distro/installed-roots/kali/home"),
]

SKIP_DIRS = {
    "node_modules", ".git", "__pycache__", ".gradle", "build", "dist",
    "tmp", "cache", ".cache", "Android", "DCIM", "Music", "Movies",
    "Pictures", ".npm", ".cargo", ".rustup", ".local",
}

IGNORE_EVM = {
    "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48",
    "0xdac17f958d2ee523a2206206994597c13d831ec7",
    "0x6b175474e89094c44da98b954eedeac495271d0f",
    "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2",
    "0x3c499c542cef5e3811e1192ce70d8cc03d5c3359",
    "0x2791bca1f2de4661ed88a30c99a7a9449aa84174",
    "0xc2132d05d31c914a87c6611c10748aeb04b58e8f",
    "0x0d500b1d8e8ef31e21c99d1db9a6444d3adf1270",
    "0x833589fcd6edb6e08f4c7c32d4f71b54bda02913",
    "0xd9aaec86b65d86f6a7b5b1b0c42ffa531710b6ca",
    "0x4200000000000000000000000000000000000006",
    "0xaf88d065e77c8cc2239327c5edb3a432268e5831",
    "0xfd086bc7cd5c481dcc9c85ebe478a1c0b69fcbb9",
    "0x0b2c639c533813f4aa9d7837caf62653d097ff85",
    "0x8ac76a51cc950d9822d68b83fe1ad97b32cd580d",
    "0xb97ef9ef8734c71904d8002f8b6bc66dd9c48a6e",
    "0x1234567890123456789012345678901234567890",
}

def curl_json(url, payload=None):
    cmd = ["curl", "-sS", "-k", "-L", "--max-time", "12"]
    if payload is not None:
        cmd += ["-X", "POST", "-H", "Content-Type: application/json", "-d", json.dumps(payload)]
    cmd.append(url)
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0 or not r.stdout.strip():
        return None
    try:
        return json.loads(r.stdout)
    except Exception:
        return None

evm_all = {}
sol_candidates = {}
trx_candidates = {}
xrp_candidates = {}
payout_notes = []

for root in SCAN_ROOTS:
    if not root.exists():
        continue
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            p = Path(dirpath) / fn
            if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".mp4", ".mp3", ".apk", ".iso", ".gguf", ".so", ".pyc", ".zip", ".tar", ".gz"):
                continue
            try:
                if p.stat().st_size > 10_000_000:
                    continue
                txt = p.read_text(errors="ignore")
            except Exception:
                continue

            # 1. All EVM 0x40 addresses anywhere on device
            for m in re.findall(r"\b0x[a-fA-F0-9]{40}\b", txt):
                low = m.lower()
                if low not in IGNORE_EVM and not low.startswith("0x0000000"):
                    evm_all.setdefault(low, {"addr": m, "files": set()})["files"].add(str(p))

            # 2. Any Solana address near crypto/wallet/sol/phantom/metamask keywords
            for line in txt.splitlines():
                low_l = line.lower()
                if any(k in low_l for k in ("sol", "solana", "phantom", "metamask", "wallet", "payout", "bounty", "address", "pubkey")):
                    for m in re.findall(r"\b[1-9A-HJ-NP-Za-km-z]{32,44}\b", line):
                        if not m.startswith("0x") and not m.startswith("RTC") and len(m) >= 43:
                            sol_candidates.setdefault(m, set()).add(str(p))
                    for m in re.findall(r"\bT[1-9A-HJ-NP-Za-km-z]{33}\b", line):
                        trx_candidates.setdefault(m, set()).add(str(p))
                    for m in re.findall(r"\br[1-9A-HJ-NP-Za-km-z]{24,34}\b", line):
                        xrp_candidates.setdefault(m, set()).add(str(p))

                # 3. Capture payout / claim / reward lines with dollar or token amounts
                if re.search(r"\b(payout|claimed|reward|bounty|usdc|usdt|eth|sol|rtc)\b", low_l) and re.search(r"\d+(\.\d+)?", low_l):
                    if any(w in low_l for w in ("pending", "unclaimed", "approved", "merged", "paid", "sent", "balance", "total")):
                        clean = line.strip()[:160]
                        if clean and len(payout_notes) < 40:
                            payout_notes.append(f"[{p.name}] {clean}")

print(f"=== 1. EXPANDED DEVICE HARVEST ===")
print(f"Total unique EVM addresses found : {len(evm_all)}")
print(f"Solana candidate addresses       : {len(sol_candidates)}")
print(f"TRON (TRX) candidate addresses   : {len(trx_candidates)}")
print(f"Ripple (XRP) candidate addresses : {len(xrp_candidates)}")

# Check ALL newly discovered EVM addresses across 9 chains + WETH/DAI/USDC/USDT
EXTRA_CHAINS = [
    ("Ethereum", "ETH", "https://ethereum-rpc.publicnode.com", [
        ("USDC", "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48", 6),
        ("USDT", "0xdAC17F958D2ee523a2206206994597C13D831ec7", 6),
        ("WETH", "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2", 18),
        ("DAI",  "0x6B175474E89094C44Da98b954EedeAC495271d0F", 18),
    ]),
    ("Base", "ETH", "https://base-rpc.publicnode.com", [
        ("USDC", "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913", 6),
        ("WETH", "0x4200000000000000000000000000000000000006", 18),
    ]),
    ("Polygon", "POL", "https://polygon-bor-rpc.publicnode.com", [
        ("USDC",   "0x3c499c542cEF5E3811e1192ce70d8cC03d5c3359", 6),
        ("USDC.e", "0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174", 6),
        ("USDT",   "0xc2132D05D31c914a87C6611C10748AE0CD326b21", 6),
    ]),
    ("Arbitrum", "ETH", "https://arbitrum-one-rpc.publicnode.com", [
        ("USDC", "0xaf88d065e77c8cC2239327C5EDb3A432268e5831", 6),
        ("USDT", "0xFd086bC7CD5C481DCC9C85ebE478A1C0b69FCbb9", 6),
    ]),
    ("Optimism", "ETH", "https://optimism-rpc.publicnode.com", [
        ("USDC", "0x0b2C639c533813f4Aa9D7837CAf62653d097Ff85", 6),
    ]),
    ("BSC", "BNB", "https://bsc-rpc.publicnode.com", [
        ("USDC", "0x8AC76a51cc950d9822D68b83fE1Ad97B32Cd580d", 18),
        ("USDT", "0x55d398326f99059fF775485246999027B3197955", 18),
    ]),
    ("Avalanche", "AVAX", "https://avalanche-c-chain-rpc.publicnode.com", [
        ("USDC", "0xB97EF9Ef8734C71904D8002F8b6Bc66Dd9c48a6E", 6),
    ]),
    ("Linea", "ETH", "https://linea-rpc.publicnode.com", []),
    ("Gnosis", "xDAI", "https://gnosis-rpc.publicnode.com", []),
]

print("\n=== 2. ALL NON-ZERO EVM BALANCES (9 CHAINS + WETH/DAI/USDC/USDT) ===")
for low, info in sorted(evm_all.items()):
    addr = info["addr"]
    hits = []
    for cname, sym, rpc, toks in EXTRA_CHAINS:
        r1 = curl_json(rpc, {"jsonrpc": "2.0", "id": 1, "method": "eth_getBalance", "params": [addr, "latest"]})
        wei = int(r1["result"], 16) if r1 and r1.get("result") not in (None, "0x") else 0
        if wei > 0:
            hits.append(f"{cname}: {wei/1e18:.6f} {sym}")
        for tsym, taddr, dec in toks:
            data = "0x70a08231" + low[2:].rjust(64, "0")
            r2 = curl_json(rpc, {"jsonrpc": "2.0", "id": 1, "method": "eth_call", "params": [{"to": taddr, "data": data}, "latest"]})
            raw = int(r2["result"], 16) if r2 and r2.get("result") not in (None, "0x") else 0
            if raw > 0:
                hits.append(f"{cname}: {raw/(10**dec):.6f} {tsym}")
    if hits:
        print(f"  [FUNDED] {addr} -> {', '.join(hits)} | SRC: {sorted(info['files'])[0]}")

print("\n=== 3. ALL SOLANA CANDIDATES + SPL TOKENS ===")
for saddr, srcs in sorted(sol_candidates.items()):
    sres = curl_json("https://api.mainnet-beta.solana.com", {"jsonrpc": "2.0", "id": 1, "method": "getBalance", "params": [saddr]})
    if not sres or "result" not in sres:
        continue
    sol = (sres["result"].get("value", 0)) / 1e9
    toks = curl_json("https://api.mainnet-beta.solana.com", {
        "jsonrpc": "2.0", "id": 1, "method": "getTokenAccountsByOwner",
        "params": [saddr, {"programId": "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"}, {"encoding": "jsonParsed"}],
    })
    spl = []
    for item in ((toks or {}).get("result") or {}).get("value", []):
        inf = item["account"]["data"]["parsed"]["info"]
        amt = inf["tokenAmount"]["uiAmountString"]
        if float(amt or 0) > 0:
            spl.append(f"{amt} ({inf['mint'][:8]}...)")
    if sol > 0 or spl:
        print(f"  [FUNDED] SOL {saddr} -> {sol:.6f} SOL" + (f" | SPL: {', '.join(spl)}" if spl else "") + f" | SRC: {sorted(srcs)[0]}")
    else:
        print(f"  [ZERO]   SOL {saddr} (in {Path(sorted(srcs)[0]).name})")

print("\n=== 4. PENDING / CLAIMED PAYOUT MENTIONS IN LOGS ===")
for note in payout_notes[:25]:
    print(" ", note)
