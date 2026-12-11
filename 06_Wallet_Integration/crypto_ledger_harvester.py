#!/usr/bin/env python3
import json
import os
import re
import subprocess
import time
from pathlib import Path

HOME = Path.home()
REPORT_JSON = HOME / "ArcaneXus/06_Wallet_Integration/crypto_ledger_audit_state.json"
REPORT_LOG = HOME / "ArcaneXus/99_Reports/CRYPTO_LEDGER_AUDIT_LATEST.log"

SCAN_ROOTS = [
    HOME / ".arcanexus",
    HOME / "ArcaneXus",
    HOME / "arcanexus_ops",
    Path("/storage/6E2C-45C2"),
]

TARGET_EXTS = {".json", ".jsonl", ".log", ".txt", ".md", ".csv"}
SKIP_DIRS = {
    "node_modules", ".git", "__pycache__", ".gradle", "build",
    "dist", "tmp", "cache", ".cache", "Android", "DCIM", "Music", "Movies",
}

# Require crypto-specific signals to pass the filter
CRYPTO_INCLUDE_RE = re.compile(
    r"\b("
    r"wallet|keystore|mnemonic|seed|metamask|eth|ethereum|usdc|usdt|dai|weth|"
    r"polygon|matic|pol|arbitrum|optimism|bsc|bnb|avax|avalanche|solana|spl|"
    r"btc|bitcoin|ltc|doge|bch|zec|xmr|sui|ton|xrp|xlm|ada|dot|trx|kas|"
    r"rustchain|rtc|miner_id|amount_rtc|payout|bounty|erc20|tx_hash|txid|wei|lamports"
    r")\b",
    re.IGNORECASE,
)

# Exclude pure non-crypto system/OS/hardware receipts unless crypto balances/addresses are present
NON_CRYPTO_EXCLUDE_RE = re.compile(
    r"\b("
    r"hp-hvnr|vortex_harvester|archimedes|flygt|systemd|journalctl|initramfs|"
    r"squashfs|grub2|plymouth|sddm|qemu|kvm|vcpu|ept|vmcs|kernel_panic|"
    r"unv-103|gcu-auto|apa_docx|spotify|youtube_music"
    r")\b",
    re.IGNORECASE,
)

IGNORE_CONTRACTS = {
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

def is_crypto_relevant(path_str, text):
    has_crypto = bool(CRYPTO_INCLUDE_RE.search(path_str) or CRYPTO_INCLUDE_RE.search(text))
    if not has_crypto:
        return False
    has_addr = bool(
        re.search(r"\b0x[a-fA-F0-9]{40}\b", text)
        or re.search(r"\bRTC[a-fA-F0-9]{40}\b", text)
        or re.search(r"\bbc1[qpzry9x8gf2tvdw0s3jn54khce6mua7l]{25,65}\b", text)
    )
    if NON_CRYPTO_EXCLUDE_RE.search(path_str) and not has_addr:
        return False
    return True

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
    matched_files = []
    skipped_non_crypto = 0
    evm_sources = {}
    rtc_sources = {}
    btc_sources = {}
    sol_sources = {}

    for root in SCAN_ROOTS:
        if not root.exists():
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
            for fn in filenames:
                p = Path(dirpath) / fn
                if p.suffix.lower() not in TARGET_EXTS:
                    continue
                try:
                    if p.stat().st_size > 2_000_000:
                        continue
                    txt = p.read_text(errors="ignore")
                except Exception:
                    continue

                if not is_crypto_relevant(str(p), txt):
                    skipped_non_crypto += 1
                    continue

                matched_files.append(str(p))

                for m in re.findall(r"\b0x[a-fA-F0-9]{40}\b", txt):
                    low = m.lower()
                    if low in IGNORE_CONTRACTS or low.startswith("0x0000000"):
                        continue
                    evm_sources.setdefault(low, {"display": m, "files": set()})["files"].add(str(p))

                for m in re.findall(r"\bRTC[a-fA-F0-9]{40}\b", txt):
                    if m.startswith("RTC0000000") or m in (
                        "RTC0123456789abcdef0123456789abcdef01234567",
                        "RTC1234567890123456789012345678901234567890",
                        "RTC2234567890123456789012345678901234567890",
                        "RTCaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
                        "RTCbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
                        "RTCabcdef1234567890abcdef1234567890abcdef12",
                    ):
                        continue
                    rtc_sources.setdefault(m, set()).add(str(p))

                for m in re.findall(r"\bbc1[qpzry9x8gf2tvdw0s3jn54khce6mua7l]{25,65}\b", txt):
                    btc_sources.setdefault(m, set()).add(str(p))

                for m in re.findall(r"\b[1-9A-HJ-NP-Za-km-z]{43,44}\b", txt):
                    if m in (
                        "BGNQH4e8YjVVmarFmwng7Ja8tf7GuBYTua6znxZhSxgo",
                        "EcCmW6ES1wHsrC2rNq2UMnFNKtrEi2qmCXiNZc3L2kzg",
                    ):
                        sol_sources.setdefault(m, set()).add(str(p))

    lines = []
    def log(msg=""):
        print(msg)
        lines.append(msg)

    log("=== 1. CRYPTO LEDGER & RECEIPT FILTER SUMMARY ===")
    log(f"Crypto-relevant files matched : {len(matched_files)}")
    log(f"Non-crypto files filtered out : {skipped_non_crypto}")
    log(f"Unique EVM addresses          : {len(evm_sources)}")
    log(f"Unique RustChain RTC IDs      : {len(rtc_sources)}")
    log(f"Unique Bitcoin addresses      : {len(btc_sources)}")
    log(f"Unique Solana addresses       : {len(sol_sources)}")

    EVM_CHAINS = [
        ("Ethereum", "ETH", "https://ethereum-rpc.publicnode.com", [
            ("USDC", "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48", 6),
            ("USDT", "0xdAC17F958D2ee523a2206206994597C13D831ec7", 6),
        ]),
        ("Base", "ETH", "https://base-rpc.publicnode.com", [
            ("USDC", "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913", 6),
        ]),
        ("Polygon", "POL", "https://polygon-bor-rpc.publicnode.com", [
            ("USDC", "0x3c499c542cEF5E3811e1192ce70d8cC03d5c3359", 6),
            ("USDC.e", "0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174", 6),
        ]),
        ("Arbitrum", "ETH", "https://arbitrum-one-rpc.publicnode.com", [
            ("USDC", "0xaf88d065e77c8cC2239327C5EDb3A432268e5831", 6),
        ]),
        ("Optimism", "ETH", "https://optimism-rpc.publicnode.com", [
            ("USDC", "0x0b2C639c533813f4Aa9D7837CAf62653d097Ff85", 6),
        ]),
        ("BSC", "BNB", "https://bsc-rpc.publicnode.com", [
            ("USDC", "0x8AC76a51cc950d9822D68b83fE1Ad97B32Cd580d", 18),
        ]),
        ("Avalanche", "AVAX", "https://avalanche-c-chain-rpc.publicnode.com", [
            ("USDC", "0xB97EF9Ef8734C71904D8002F8b6Bc66Dd9c48a6E", 6),
        ]),
    ]

    non_zero_hits = []

    log("\n=== 2. LIVE EVM BALANCES + ORIGINATING RECEIPT/LEDGER FILES ===")
    for low, info in sorted(evm_sources.items()):
        addr = info["display"]
        src_list = sorted(info["files"])
        hits = []
        for cname, sym, rpc, toks in EVM_CHAINS:
            r1 = curl_json(rpc, {
                "jsonrpc": "2.0", "id": 1, "method": "eth_getBalance", "params": [addr, "latest"]
            })
            wei = int(r1["result"], 16) if r1 and r1.get("result") not in (None, "0x") else 0
            if wei > 0:
                hits.append(f"{cname}: {wei/1e18:.6f} {sym}")
            for tsym, taddr, dec in toks:
                data = "0x70a08231" + low[2:].rjust(64, "0")
                r2 = curl_json(rpc, {
                    "jsonrpc": "2.0", "id": 1, "method": "eth_call",
                    "params": [{"to": taddr, "data": data}, "latest"],
                })
                raw = int(r2["result"], 16) if r2 and r2.get("result") not in (None, "0x") else 0
                if raw > 0:
                    hits.append(f"{cname}: {raw/(10**dec):.6f} {tsym}")
        if hits:
            entry = f"EVM {addr} -> {', '.join(hits)} | SRC: {src_list[0]}"
            non_zero_hits.append(entry)
            log(f"  [FUNDED] {entry}")
        else:
            log(f"  [ZERO]   {addr} (in {len(src_list)} file(s), e.g. {Path(src_list[0]).name})")

    log("\n=== 3. LIVE NON-ZERO RUSTCHAIN RTC BALANCES + ORIGINATING FILES ===")
    for raddr, srcs in sorted(rtc_sources.items()):
        data = curl_json(
            f"https://50.28.86.131/wallet/balance?miner_id={raddr}",
            extra_headers={"Host": "rustchain.org"},
        )
        bal = float(data.get("amount_rtc", 0) or 0) if isinstance(data, dict) else 0
        if bal > 0:
            src_list = sorted(srcs)
            entry = f"RTC {raddr} -> {bal} RTC | SRC: {src_list[0]}"
            non_zero_hits.append(entry)
            log(f"  [FUNDED] {entry}")

    log("\n=== 4. LIVE BITCOIN & SOLANA BALANCES + ORIGINATING FILES ===")
    for baddr, srcs in sorted(btc_sources.items()):
        btc = curl_json(f"https://blockstream.info/api/address/{baddr}")
        sats = 0
        if isinstance(btc, dict) and "chain_stats" in btc:
            sats = btc["chain_stats"]["funded_txo_sum"] - btc["chain_stats"]["spent_txo_sum"]
        log(f"  BTC {baddr} -> {sats/1e8:.8f} BTC | SRC: {sorted(srcs)[0]}")
        if sats > 0:
            non_zero_hits.append(f"BTC {baddr} -> {sats/1e8:.8f} BTC")

    for saddr, srcs in sorted(sol_sources.items()):
        sres = curl_json("https://api.mainnet-beta.solana.com", {
            "jsonrpc": "2.0", "id": 1, "method": "getBalance", "params": [saddr]
        })
        sol = ((sres or {}).get("result") or {}).get("value", 0) / 1e9
        log(f"  SOL {saddr} -> {sol:.6f} SOL | SRC: {sorted(srcs)[0]}")
        if sol > 0:
            non_zero_hits.append(f"SOL {saddr} -> {sol:.6f} SOL")

    log("\n=== 5. CONSOLIDATED FUNDED ACCOUNTS (CRYPTO-ONLY) ===")
    log("\n".join(non_zero_hits) if non_zero_hits else "NONE")

    REPORT_LOG.write_text("\n".join(lines) + "\n")
    REPORT_JSON.write_text(json.dumps({
        "node": "1121 ROOT",
        "identity": "SOV-MS-001",
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "matched_crypto_files": matched_files,
        "skipped_non_crypto_files": skipped_non_crypto,
        "funded_accounts": non_zero_hits,
    }, indent=2))
    log(f"\nSaved full audit report to: {REPORT_LOG}")

if __name__ == "__main__":
    main()
