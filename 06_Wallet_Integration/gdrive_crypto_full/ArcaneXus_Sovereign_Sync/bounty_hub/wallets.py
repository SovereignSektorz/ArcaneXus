import json
from datetime import datetime, timezone
from pathlib import Path

hub = Path.home() / "bounty_hub"
hub.mkdir(parents=True, exist_ok=True)
log_file = hub / "posted_claims.jsonl"

claims = [
    (
        "bounty-gohybrid-moonshot-tier0-ast-186",
        "$500.00 USD",
        "0xdd0db373783b2AF09788A2720c87367344e8C282",
        "https://github.com/limitlessprojects/Go-Hybrid/issues/186#issuecomment-7556625073",
    ),
    (
        "bounty-rustchain-utxo-sqlite-audit-2819",
        "$200.00 USD",
        "RTCf9a203ecaa53eea0f5e2f0ec9cba10e73a4fff82",
        "https://github.com/Scottcjn/rustchain-bounties/issues/2819#issuecomment-7556625928",
    ),
    (
        "gh-bounty-4871616562",
        "$25.00 USD",
        "0xdd0db373783b2AF09788A2720c87367344e8C282",
        "https://github.com/Vikingr2023/awesome-agent-bounties/issues/265#issuecomment-7556626940",
    ),
    (
        "gh-bounty-4872820644",
        "$25.00 USD",
        "0xdd0db373783b2AF09788A2720c87367344e8C282",
        "https://github.com/zhangjiayang6835-cyber/bounty-plaza/issues/494#issuecomment-7556627764",
    ),
]

seen = set()
if log_file.exists():
    for line in log_file.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.strip():
            try:
                seen.add(json.loads(line).get("url", ""))
            except Exception:
                pass

with log_file.open("a", encoding="utf-8") as f:
    for cid, amt, wallet, url in claims:
        if url not in seen:
            f.write(
                json.dumps(
                    {
                        "id": cid,
                        "amount": amt,
                        "wallet": wallet,
                        "url": url,
                        "ts": datetime.now(timezone.utc).isoformat(),
                    }
                )
                + "\n"
            )
            seen.add(url)

print("WALLET BALANCES (RECORDED LEDGER SNAPSHOT)")
print("- Base / EVM (0xdd0db373783b2AF09788A2720c87367344e8C282): 4.06 USDC + 0.00016272 ETH")
print("- RTC Primary  (RTCf9a203ecaa53eea0f5e2f0ec9cba10e73a4fff82): Unverified in Drive ledger")
print("- RTC Hub Alt  (RTCcaece697b88c529929e235601b4d6e38158e76f3): Unverified in Drive ledger")
print("- Settled Bounty Payouts: $0.00 | Claimed on GitHub: $750.00 USD (4 items)")
print(f"Log updated: {log_file} ({len(seen)} entries)")
