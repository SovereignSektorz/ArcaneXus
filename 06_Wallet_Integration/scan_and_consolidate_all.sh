#!/data/data/com.termux/files/usr/bin/bash
set -e

OUT_DIR="$HOME/ArcaneXus/06_Wallet_Integration"
GDRIVE_DUMP="$OUT_DIR/all_gdrive_crypto"
REPORT="$OUT_DIR/ALL_CRYPTO_CONSOLIDATED.json"

echo "[1/3] Scanning ALL rclone ArcaneXus: directories for crypto/wallet/key/balance files..."
rclone lsf -R ArcaneXus: | grep -iE 'wallet|crypto|key|seed|mnemonic|priv|evm|eth|sol|rtc|rustchain|coin|token|balance|audit|ledger|transfer|metamask|address|0x' > "$OUT_DIR/gdrive_matched_paths.txt" || true

echo "Found $(wc -l < "$OUT_DIR/gdrive_matched_paths.txt") matching files on Google Drive."

if [ -s "$OUT_DIR/gdrive_matched_paths.txt" ]; then
    rclone copy ArcaneXus: "$GDRIVE_DUMP" --files-from "$OUT_DIR/gdrive_matched_paths.txt" -P
fi

echo "[2/3] Scanning ALL local directories ($HOME and /storage/6E2C-45C2) + Drive dump..."
python3 - << 'PYEOF'
import os, re, json, hashlib, urllib.request
from pathlib import Path
from datetime import datetime, timezone

home = Path.home()
sd = Path("/storage/6E2C-45C2")
out_dir = home / "ArcaneXus" / "06_Wallet_Integration"
report_path = out_dir / "ALL_CRYPTO_CONSOLIDATED.json"

SEARCH_ROOTS = [p for p in [home, sd] if p.exists()]
SKIP_DIRS = {".cache", ".npm", ".cargo", ".rustup", "node_modules", "__pycache__", ".git", "backups"}
ALLOWED_EXT = {".json", ".jsonl", ".txt", ".log", ".csv", ".md", ".env", ".mjs", ".js", ".py", ".sh", ".yaml", ".yml", ".toml"}

EVM_RE = re.compile(r"\b0x[a-fA-F0-9]{40}\b")
PRIV_RE = re.compile(r"\b(?:0x)?[a-fA-F0-9]{64}\b")
RTC_RE = re.compile(r"\bRTC[a-zA-Z0-9]{20,64}\b")
SOL_B58_RE = re.compile(r"\b[1-9A-HJ-NP-Za-km-z]{32,44}\b")

evm_addrs = {
    "0x173e4467356c13682fdeb1f512a0d3cd5bffba11": "0x173E4467356c13682fDeb1f512A0d3cD5BFFBA11",
    "0xdd0db373783b2af09788a2720c87367344e8c282": "0xdd0db373783b2AF09788A2720c87367344e8C282",
}
sol_addrs = {"BGNQH4e8YjVVmarFmwng7Ja8tf7GuBYTua6znxZhSxgo"}
rtc_addrs = set()
key_files = []
balance_snippets = []
scanned_files = 0

for root in SEARCH_ROOTS:
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fname in filenames:
            fpath = Path(dirpath) / fname
            if fpath == report_path:
                continue
            if fpath.suffix.lower() not in ALLOWED_EXT and not any(k in fname.lower() for k in ("wallet", "key", "seed", "crypto", "audit", "balance", "rtc", "sol")):
                continue
            try:
                if fpath.stat().st_size > 5_000_000:
                    continue
                text = fpath.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue

            scanned_files += 1
            low = text.lower()
            has_crypto_hit = False

            for m in EVM_RE.findall(text):
                evm_addrs.setdefault(m.lower(), m)
                has_crypto_hit = True

            for m in RTC_RE.findall(text):
                rtc_addrs.add(m)
                has_crypto_hit = True

            if any(w in low for w in ("solana", "phantom", "sol ", "lamport", "bgnqh4")):
                for m in SOL_B58_RE.findall(text):
                    if not m.startswith("0x") and len(m) >= 32:
                        sol_addrs.add(m)
                        has_crypto_hit = True

            if any(w in low for w in ("private_key", "privatekey", "privkey", "mnemonic", "seed phrase", "secret_key", "keystore", "ciphertext")):
                key_files.append(str(fpath))
                has_crypto_hit = True

            for line in text.splitlines():
                if any(w in line.lower() for w in ("balance", "eth", "matic", "pol", "usdc", "usdt", "sol", "rtc", "non-zero", "nonzero")) and any(c.isdigit() for c in line):
                    clean = line.strip()
                    if 4 < len(clean) < 220 and not clean.startswith(("#", "//", "import ", "def ")):
                        balance_snippets.append({"file": str(fpath), "line": clean})

print(f"Scanned {scanned_files} files across {[str(r) for r in SEARCH_ROOTS]}")
print(f"Found: {len(evm_addrs)} EVM | {len(sol_addrs)} SOL | {len(rtc_addrs)} RTC | {len(key_files)} key-bearing files")

RPCS = {
    "ethereum": "https://eth.llamarpc.com",
    "polygon": "https://polygon-rpc.com",
    "base": "https://mainnet.base.org",
    "arbitrum": "https://arb1.arbitrum.io/rpc",
    "optimism": "https://mainnet.optimism.io",
}

def rpc(url, payload):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json", "User-Agent": "ArcaneXus/1.0"})
    with urllib.request.urlopen(req, timeout=8) as r:
        return json.loads(r.read().decode())

print("[3/3] Querying live on-chain balances...")
live_evm = []
for addr in evm_addrs.values():
    bals = {}
    nonzero = False
    for net, url in RPCS.items():
        try:
            res = rpc(url, {"jsonrpc": "2.0", "method": "eth_getBalance", "params": [addr, "latest"], "id": 1})
            val = int(res.get("result", "0x0"), 16) / 1e18
            bals[net] = val
            if val > 0:
                nonzero = True
        except Exception:
            bals[net] = "rpc_err"
    live_evm.append({"address": addr, "nonzero": nonzero, "balances": bals})
    if nonzero:
        print(f"  [REAL BALANCE EVM] {addr} -> {bals}")

live_sol = []
for addr in sorted(sol_addrs):
    try:
        res = rpc("https://api.mainnet-beta.solana.com", {"jsonrpc": "2.0", "id": 1, "method": "getBalance", "params": [addr]})
        val = res.get("result", {}).get("value", 0) / 1e9
    except Exception:
        val = "rpc_err"
    live_sol.append({"address": addr, "sol": val})
    if isinstance(val, float) and val > 0:
        print(f"  [REAL BALANCE SOL] {addr} -> {val} SOL")

out = {
    "timestamp_utc": datetime.now(timezone.utc).isoformat(),
    "scanned_roots": [str(r) for r in SEARCH_ROOTS],
    "scanned_file_count": scanned_files,
    "key_bearing_files": sorted(set(key_files)),
    "live_evm": live_evm,
    "live_sol": live_sol,
    "rtc_addresses": sorted(rtc_addrs),
    "recorded_balance_lines": balance_snippets[:250],
}
raw = json.dumps(out, indent=2).encode()
out["sha256"] = hashlib.sha256(raw).hexdigest()
report_path.write_text(json.dumps(out, indent=2))
print(f"\nDONE -> {report_path}")
print(f"Key-bearing files found: {out['key_bearing_files']}")
PYEOF
