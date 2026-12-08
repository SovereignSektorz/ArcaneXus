#!/usr/bin/env python3
import json, os, socket, time, urllib.error, urllib.parse, urllib.request
from decimal import Decimal

RUST_IP = "50.28.86.131"
RUST_WALLETS = [
    "RTCcaece697b88c529929e235601b4d6e38158e76f3",
    "RTCf9a203ecaa53eea0f5e2f0ec9cba10e73a4fff82",
]
EVM_WALLETS = [
    "0x173E4467356c13682fDeb1f512A0d3cD5BFFBA11",
    "0xdd0db373783b2AF09788A2720c87367344e8C282",
    "0x150818606b7cfef3d6acc408009e9878ff34db61",
]
ERC20_TOKENS = {
    "Ethereum": {
        "USDC": ("0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48", 6),
        "USDT": ("0xdAC17F958D2ee523a2206206994597C13D831ec7", 6),
        "DAI":  ("0x6B175474E89094C44Da98b954EedeAC495271d0F", 18),
        "WETH": ("0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2", 18),
    },
    "Base": {
        "USDC": ("0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913", 6),
        "USDbC":("0xd9aAEc86B65D86f6A7B5B1b0c42FFA531710b6CA", 6),
        "WETH": ("0x4200000000000000000000000000000000000006", 18),
    },
    "Polygon": {
        "USDC":  ("0x3c499c542cEF5E3811e1192ce70d8cC03d5c3359", 6),
        "USDC.e":("0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174", 6),
        "USDT":  ("0xc2132D05D31c914a87C6611C10748AE0CD326b21", 6),
        "WPOL":  ("0x0d500B1d8E8eF31E21C99d1Db9A6444d3ADf1270", 18),
    },
}
CHAIN_CONFIG = {
    "Ethereum": (1,   ["https://ethereum-rpc.publicnode.com", "https://cloudflare-eth.com", "https://1rpc.io/eth"], "ETH", "https://eth.blockscout.com"),
    "Base":     (8453,["https://base-rpc.publicnode.com", "https://mainnet.base.org", "https://1rpc.io/base"], "ETH", "https://base.blockscout.com"),
    "Polygon":  (137, ["https://polygon.drpc.org", "https://polygon.llamarpc.com", "https://1rpc.io/matic"], "POL", "https://polygon.blockscout.com"),
}
CHUNK_SIZE = 45
SCAN_CHUNKS = 4

HEADERS = {
    "Content-Type": "application/json",
    "Accept": "application/json, text/plain, */*",
    "User-Agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/126.0.0.0 Mobile Safari/537.36",
}
TOPIC0 = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"


def get_json(url, extra=None, timeout=12):
    h = dict(HEADERS)
    if extra: h.update(extra)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout) as r:
            return r.status, json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        return e.code, None
    except Exception as exc:
        return None, str(exc)


def rpc(urls, method, params, timeout=10):
    body = json.dumps({"jsonrpc": "2.0", "method": method, "params": params, "id": 1}).encode()
    errs = []
    for u in urls:
        try:
            with urllib.request.urlopen(urllib.request.Request(u, data=body, headers=HEADERS, method="POST"), timeout=timeout) as r:
                d = json.loads(r.read().decode("utf-8", "replace"))
            if "result" in d: return d["result"], u
            errs.append(f"{u}: {d.get('error')}")
        except Exception as exc:
            errs.append(f"{u}: {exc}")
        time.sleep(0.15)
    raise RuntimeError(" | ".join(errs))


def pad(addr):
    return "0x" + addr.lower().removeprefix("0x").rjust(64, "0")


def unpad(topic):
    if not topic or len(topic) < 42:
        return topic
    return "0x" + topic[-40:].lower()


def probe_rustchain():
    print("========== RUSTCHAIN PROBE ==========")
    try:
        with socket.create_connection((RUST_IP, 443), timeout=8) as s:
            s.settimeout(8)
            s.sendall(f"GET /wallet/balance?miner_id={RUST_WALLETS[0]} HTTP/1.1\r\nHost: rustchain.org\r\nConnection: close\r\n\r\n".encode())
            out = b""
            while True:
                c = s.recv(4096)
                if not c: break
                out += c
        print("TCP :443 first line ->", out.decode("utf-8", "replace").splitlines()[0] if out else "empty")
    except Exception as exc:
        print("TCP :443 err ->", exc)
    for wid in RUST_WALLETS:
        for path in [f"/wallet/balance?miner_id={wid}", f"/wallet/history?miner_id={wid}&limit=25"]:
            try:
                with urllib.request.urlopen(urllib.request.Request(f"http://{RUST_IP}{path}", headers={"Host": "rustchain.org", "User-Agent": HEADERS["User-Agent"]}), timeout=10) as r:
                    print(f"  {wid[:12]} {path} -> HTTP {r.status}: {r.read().decode('utf-8','replace')[:180]}")
            except urllib.error.HTTPError as e:
                loc = e.headers.get("Location", "") if e.headers else ""
                print(f"  {wid[:12]} {path} -> HTTP {e.code}{f' ({loc[:80]})' if loc else ''}")
            except Exception as exc:
                print(f"  {wid[:12]} {path} -> ERR: {exc}")


def scan_chunked_transfers(rpcs, contracts, paddr, latest_block, chunks):
    found = []
    for idx in range(chunks):
        end_b = latest_block - (idx * CHUNK_SIZE)
        if end_b < 0:
            break
        start_b = max(0, end_b - (CHUNK_SIZE - 1))
        fb, tb = hex(start_b), hex(end_b)
        for lbl, top in [("IN ", [TOPIC0, None, paddr]), ("OUT", [TOPIC0, paddr, None])]:
            logs, src = rpc(rpcs, "eth_getLogs", [{"address": contracts, "fromBlock": fb, "toBlock": tb, "topics": top}])
            for lg in logs:
                found.append((lbl, src, lg))
    return found


def check_es_v2(chain_id, addr, key):
    for act, lbl in [("txlist", "Normal"), ("txlistinternal", "Internal"), ("tokentx", "ERC-20")]:
        qs = urllib.parse.urlencode({"chainid": chain_id, "module": "account", "action": act, "address": addr, "page": 1, "offset": 10, "sort": "desc", "apikey": key})
        code, data = get_json(f"https://api.etherscan.io/v2/api?{qs}", timeout=12)
        if code == 200 and isinstance(data, dict) and data.get("status") == "1":
            txs = data.get("result", [])
            print(f"    [{lbl} Etherscan V2] {len(txs)} tx(s)")
            for t in txs[:5]:
                d = "IN " if (t.get("to") or "").lower() == addr.lower() else "OUT"
                dec = int(t.get("tokenDecimal") or 18)
                val = Decimal(str(t.get("value") or "0")) / (Decimal(10) ** dec)
                print(f"      {d} {val} {t.get('tokenSymbol','')} from={t.get('from')} to={t.get('to')} hash={t.get('hash')}")


def audit_evm():
    es_key = os.environ.get("ETHERSCAN_API_KEY", "").strip()
    bs_key = os.environ.get("BLOCKSCOUT_API_KEY", "").strip()
    chunks = max(1, int(os.environ.get("SCAN_CHUNKS", str(SCAN_CHUNKS))))

    for chain, (cid, rpcs, sym, bs_base) in CHAIN_CONFIG.items():
        tokens = ERC20_TOKENS.get(chain, {})
        contracts = [c for c, _ in tokens.values()]
        print(f"\n========== {chain.upper()} (chainId={cid}) ==========")
        try:
            blk_hex, head_src = rpc(rpcs, "eth_blockNumber", [])
            blk = int(blk_hex, 16)
            print(f"Latest block: {blk} ({head_src})")
        except Exception as exc:
            print(f"Block ERR: {exc}")
            blk = None

        for addr in EVM_WALLETS:
            print(f"\nWallet: {addr}")
            try:
                nb_hex, nb_src = rpc(rpcs, "eth_getBalance", [addr, "latest"])
                nb = Decimal(int(nb_hex, 16)) / Decimal(10**18)
                nonce_hex, _ = rpc(rpcs, "eth_getTransactionCount", [addr, "latest"])
                nonce = int(nonce_hex, 16)
                print(f"  Native: {nb} {sym} | Tx Nonce: {nonce} ({nb_src})")
            except Exception as exc:
                print(f"  Native/Nonce: ERR ({exc})")

            cd = "0x70a08231" + pad(addr)[2:]
            for tsym, (con, dec) in tokens.items():
                try:
                    rh, _ = rpc(rpcs, "eth_call", [{"to": con, "data": cd}, "latest"])
                    if rh and rh != "0x":
                        amt = Decimal(int(rh, 16)) / (Decimal(10) ** dec)
                        if amt > 0:
                            print(f"  Token {tsym}: {amt}")
                except Exception as exc:
                    print(f"  Token {tsym}: ERR ({exc})")

            if blk is not None and contracts:
                paddr = pad(addr)
                try:
                    hits = scan_chunked_transfers(rpcs, contracts, paddr, blk, chunks)
                    span = min(blk + 1, chunks * CHUNK_SIZE)
                    print(f"  Chunked ERC-20 scan ({chunks}x{CHUNK_SIZE} = {span} blks): {len(hits)} transfer(s)")
                    for lbl, src, lg in hits[:10]:
                        bnum = int(lg.get("blockNumber", "0x0"), 16)
                        topics = lg.get("topics") or []
                        frm = unpad(topics[1]) if len(topics) > 1 else "?"
                        to = unpad(topics[2]) if len(topics) > 2 else "?"
                        raw_v = int(lg.get("data", "0x0"), 16) if lg.get("data") not in (None, "", "0x") else 0
                        print(f"    {lbl} blk={bnum} from={frm} to={to} raw={raw_v} tx={lg.get('transactionHash')} [{src}]")
                except Exception as exc:
                    print(f"  Chunked scan: ERR ({exc})")

            if es_key:
                check_es_v2(cid, addr, es_key)
            code, bsd = get_json(
                f"{bs_base}/api/v2/addresses/{urllib.parse.quote(addr)}",
                {"Authorization": f"Bearer {bs_key}"} if bs_key else None,
                timeout=10,
            )
            print(f"  Blockscout v2: tx_count={bsd.get('transactions_count')}" if code == 200 and isinstance(bsd, dict) else f"  Blockscout v2: HTTP {code}")


if __name__ == "__main__":
    probe_rustchain()
    audit_evm()
