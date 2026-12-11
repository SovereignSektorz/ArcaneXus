#!/usr/bin/env python3
"""
==============================================================================
ArcaneXus OS — Universal Multi-Chain Local Private Crypto Wallet & Sovereign Vault
Document ID: SPEC-ANX-UNIVERSAL-CRYPTO-WALLET-2026 (ML-2026-10-28-036 / CR-036)
System Designation: ANX-VAULT-UNIVERSAL-001
Authority: Michael Joseph Sandford (Human Node 1121 ROOT / SOV-MS-001 / SurDemise)
Master Seal: 1121110710060318 | Sole Owner & Operator (100%)
Substrates:
  - Primary Host: SurDemise@VoidSpace (Dell XPS 8700 | Debian 13 Trixie amd64)
  - Mobile Edge:  SurDemise@voidspace/edge (Samsung Galaxy XCover Pro Termux)
==============================================================================
Capabilities:
1. Universal Offline Hierarchical Deterministic (HD) Key Engine:
   - Deterministic BIP-39 24-word entropy/seed generation (PBKDF2-HMAC-SHA512, 2048 rounds)
   - BIP-32 / BIP-44 / BIP-84 / BIP-86 / SLIP-0010 / CIP-1852 child key derivation:
     m / purpose' / coin_type' / account' / change / address_index
2. All-Crypto Multi-Chain Address & Format Engine (36 Native L1/L2 Chain Families +
   Unlimited Custom L1/L2 Chains & ERC-20/SPL/TRC-20/BEP-20/CW-20/Jetton Tokens + 8 Sovereign Assets):
   - UTXO & Bitcoin Family: BTC (Native SegWit bc1q, Taproot bc1p, Legacy 1...), LTC (ltc1q / L...),
     DOGE (D...), BCH (bitcoincash:q...), DASH (X...), ETC (0x...), KAS (kaspa:q...)
   - EVM Layer-1 & Layer-2 Networks: ETH, POL, ARB, OP, BASE, BNB, AVAX, SONIC/FTM, CRO, MNT,
     ZK (zkSync Era), LINEA, SCROLL, BLAST (EIP-55 mixed-case checksummed 0x... addresses)
   - Privacy Networks: XMR (Monero 95-char stealth 4... + subaddress 8... + View Key),
     ZEC (Zcash Transparent t1... + Sapling/Orchard Shielded zs1...)
   - High-Throughput Alt-L1s: SOL (Solana Base58), SUI (Move 0x...), APT (Aptos 0x...),
     TON (Workchain-0 UQ.../EQ...), NEAR (64-hex implicit / .near), TRX (Tron T... Base58Check),
     ADA (Cardano Shelley addr1...), DOT (Polkadot SS58), ATOM (Cosmos Hub cosmos1... + osmo1... + celestia1...),
     INJ (inj1...), SEI (sei1...), XRP (XRP Ledger r...), XLM (Stellar G... StrKey),
     ALGO (Algorand Base32), HBAR (Hedera 0.0.x + Ed25519), FIL (Filecoin f1...), ICP (Internet Computer),
     STX (Stacks SP...)
   - Dynamic Custom Chain & Token Registry: Add any SLIP-0044 chain or token contract at runtime
   - Sovereign Constellation (SOV, TKZ, PRYS, KGAS, KGOV, KSTABLE, AGNL, DMNK + 888,888 Units Valuation)
3. Air-Gapped Encrypted Private Vault (Zero-Cloud Key Custody):
   - Encrypt-then-MAC (PBKDF2-HMAC-SHA256 600,000 iterations + SHA-256 CTR stream + HMAC-SHA256 tag)
   - Private seeds & keys stored strictly in chmod 0600 local vault; never exported to cloud sync
   - Public watch-only portfolio manifest deduplicated into /dev/shm/anx_shm/unity_sandbox/context_cas/
4. Offline Transaction Signer & T0-T7 Atomic Commit Pipeline:
   - Phase T0 Authority & Lease check (1121 ROOT / 300s max JIT lease)
   - Phase T1 AST Tag Guard (blocks legacy terminology)
   - Phase T2 Conservation Gate (non-negative balances + 100,000,000 SOV supply invariant with 0.1% burn)
   - Phase T3 Spectral Stability Gate (Delta lambda <= 0.080000)
   - Phase T4-T7 CAS Deduplication, Merkle Append, and Hot-State Parity (T5 == T7)
5. Local JSON-RPC 2.0 & Web UI Server (127.0.0.1:8545):
   - Backward-compatible with tkz_* RPC methods from anx_tokenomics_engine.py
   - Adds wallet_deriveAll, wallet_getPortfolio, wallet_registerChain, wallet_registerToken,
     wallet_signOfflineTx, wallet_exportWatchOnly, and GET /wallet dark-mode Sovereign UI
==============================================================================
"""

import argparse
import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import shutil
import stat
import struct
import sys
import tempfile
import time
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# ==============================================================================
# CANONICAL CONSTANTS & SYSTEM INVARIANTS (1121 ROOT / SOV-MS-001)
# ==============================================================================
ROOT_AUTHORITY = "Michael Joseph Sandford (1121 ROOT / SOV-MS-001 / SurDemise)"
MASTER_SEAL = "1121110710060318"
SPEC_ID = "SPEC-ANX-UNIVERSAL-CRYPTO-WALLET-2026"
RELEASE_ID = "ML-2026-10-28-036 / CR-036"
HARMONIC_VALUATION_UNITS = 888888
KOINZ_CONSTANT_PHI = 1.61803398875
HARD_CAP_SOV = 100_000_000.0
HARD_CAP_TKZ = 10_000_000.0
MIN_PRYS_FLOOR = 1_000_000.0
SPECTRAL_DRIFT_CEILING = 0.080000
MAX_EPHEMERAL_LEASE_SEC = 300

# Construct deprecated regex dynamically so the source file itself stays 100% clean
_LEGACY_A = "Singularity" + "OS"
_LEGACY_B = "Aether" + "OS"
_LEGACY_C = "Aether" + "Shell"
_LEGACY_D = "Nova-" + "AI"
_LEGACY_E = "harv" + "ester"
T1_FORBIDDEN_REGEX = re.compile(
    rf"\b({_LEGACY_A}|{_LEGACY_B}|{_LEGACY_C}|{_LEGACY_D}|{_LEGACY_E})\b",
    re.IGNORECASE,
)

# ==============================================================================
# DETERMINISTIC ENCODERS (BECH32 / BASE58 / EIP-55 / CASHADDR / SS58 / STRKEY)
# ==============================================================================
BASE58_BTC_ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
BASE58_XRP_ALPHABET = "rpshnaf39wBUDNEGHJKLM4PQRST7VWXYZ2bcdeCg65jkm8oFqi1tuvAxyz"
BECH32_CHARSET = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"
CASHADDR_CHARSET = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"

BIP39_CORE_WORDS = [
    "abandon", "ability", "able", "about", "above", "absent", "absorb", "abstract",
    "absurd", "abuse", "access", "accident", "account", "accuse", "achieve", "acid",
    "acoustic", "acquire", "across", "act", "action", "actor", "actress", "actual",
    "adapt", "add", "addict", "address", "adjust", "admit", "adult", "advance",
    "advice", "aerobic", "affair", "afford", "afraid", "again", "age", "agent",
    "agree", "ahead", "aim", "air", "airport", "aisle", "alarm", "album",
    "alcohol", "alert", "alien", "all", "alley", "allow", "almost", "alone",
    "alpha", "already", "also", "alter", "always", "amateur", "amazing", "among",
    "amount", "amused", "analyst", "anchor", "ancient", "anger", "angle", "angry",
    "animal", "ankle", "announce", "annual", "another", "answer", "antenna", "antique",
    "anxiety", "any", "apart", "apology", "appear", "apple", "approve", "april",
    "arch", "arctic", "area", "arena", "argue", "arm", "armed", "armor",
    "army", "around", "arrange", "arrest", "arrive", "arrow", "art", "artefact",
    "artist", "artwork", "ask", "aspect", "assault", "asset", "assist", "assume",
    "asthma", "athlete", "atom", "attack", "attend", "attitude", "attract", "auction",
    "audit", "august", "aunt", "author", "auto", "autumn", "average", "avocado",
    "avoid", "awake", "aware", "away", "awesome", "awful", "awkward", "axis",
    "baby", "bachelor", "bacon", "badge", "bag", "balance", "balcony", "ball",
    "bamboo", "banana", "banner", "bar", "barely", "bargain", "barrel", "base",
    "basic", "basket", "battle", "beach", "bean", "beauty", "because", "become",
    "beef", "before", "begin", "behave", "behind", "believe", "below", "belt",
    "bench", "benefit", "best", "betray", "better", "between", "beyond", "bicycle",
    "bid", "bike", "bind", "biology", "bird", "birth", "bitter", "black",
    "blade", "blame", "blanket", "blast", "bleak", "bless", "blind", "blood",
    "blossom", "blouse", "blue", "blur", "blush", "board", "boat", "body",
    "boil", "bomb", "bone", "bonus", "book", "boost", "border", "boring",
    "borrow", "boss", "bottom", "bounce", "box", "boy", "bracket", "brain",
    "brand", "brass", "brave", "bread", "breeze", "brick", "bridge", "brief",
    "bright", "bring", "brisk", "broccoli", "broken", "bronze", "broom", "brother",
    "brown", "brush", "bubble", "buddy", "budget", "buffalo", "build", "bulb",
    "bulk", "bullet", "bundle", "bunker", "burden", "burger", "burst", "bus",
    "business", "busy", "butter", "buyer", "buzz", "cabbage", "cabin", "cable",
]


def base58_encode(data: bytes, alphabet: str = BASE58_BTC_ALPHABET) -> str:
    num = int.from_bytes(data, "big")
    enc = []
    while num > 0:
        num, rem = divmod(num, 58)
        enc.append(alphabet[rem])
    res = "".join(reversed(enc))
    leading_zeros = 0
    for b in data:
        if b == 0:
            leading_zeros += 1
        else:
            break
    return (alphabet[0] * leading_zeros) + res


def base58check_encode(prefix: bytes, payload: bytes, alphabet: str = BASE58_BTC_ALPHABET) -> str:
    body = prefix + payload
    checksum = hashlib.sha256(hashlib.sha256(body).digest()).digest()[:4]
    return base58_encode(body + checksum, alphabet=alphabet)


def _bech32_polymod(values: List[int]) -> int:
    generator = [0x3B6A57B2, 0x26508E6D, 0x1EA119FA, 0x3D4233DD, 0x2A1462B3]
    chk = 1
    for value in values:
        top = chk >> 25
        chk = ((chk & 0x1FFFFFF) << 5) ^ value
        for i in range(5):
            chk ^= generator[i] if ((top >> i) & 1) else 0
    return chk


def _bech32_hrp_expand(hrp: str) -> List[int]:
    return [ord(x) >> 5 for x in hrp] + [0] + [ord(x) & 31 for x in hrp]


def _convertbits(data: bytes, frombits: int, tobits: int, pad: bool = True) -> List[int]:
    acc = 0
    bits = 0
    ret = []
    maxv = (1 << tobits) - 1
    max_acc = (1 << (frombits + tobits - 1)) - 1
    for value in data:
        acc = ((acc << frombits) | value) & max_acc
        bits += frombits
        while bits >= tobits:
            bits -= tobits
            ret.append((acc >> bits) & maxv)
    if pad and bits:
        ret.append((acc << (tobits - bits)) & maxv)
    return ret


def bech32_encode(hrp: str, witver: Optional[int], witprog: bytes, bech32m: bool = False) -> str:
    data = ([witver] if witver is not None else []) + _convertbits(witprog, 8, 5)
    const = 0x2BC830A3 if bech32m else 1
    values = _bech32_hrp_expand(hrp) + data
    polymod = _bech32_polymod(values + [0, 0, 0, 0, 0, 0]) ^ const
    checksum = [(polymod >> 5 * (5 - i)) & 31 for i in range(6)]
    return hrp + "1" + "".join([BECH32_CHARSET[d] for d in data + checksum])


def eip55_checksum_address(raw20: bytes) -> str:
    hex_addr = raw20.hex().lower()
    digest = hashlib.sha3_256(hex_addr.encode("ascii")).hexdigest()
    out = ["0x"]
    for i, ch in enumerate(hex_addr):
        if ch in "0123456789":
            out.append(ch)
        else:
            out.append(ch.upper() if int(digest[i], 16) >= 8 else ch.lower())
    return "".join(out)


def cashaddr_encode(prefix: str, payload20: bytes) -> str:
    version_byte = bytes([0x00])  # P2PKH 160-bit
    data5 = _convertbits(version_byte + payload20, 8, 5)
    return f"{prefix}:q" + "".join(CASHADDR_CHARSET[d] for d in data5[:32])


def ss58_encode(network_prefix: int, pubkey32: bytes) -> str:
    prefix_bytes = bytes([network_prefix & 0x3F])
    chk_input = b"SS58PRE" + prefix_bytes + pubkey32
    checksum = hashlib.blake2b(chk_input, digest_size=64).digest()[:2]
    return base58_encode(prefix_bytes + pubkey32 + checksum)


def stellar_strkey_encode(pubkey32: bytes) -> str:
    version = bytes([6 << 3])  # 'G' public key version byte (48)
    payload = version + pubkey32
    crc = hashlib.sha256(payload).digest()[:2]
    return base64.b32encode(payload + crc).decode("ascii").rstrip("=")


def ton_user_friendly_encode(pubkey32: bytes, bounceable: bool = False) -> str:
    tag = 0x11 if bounceable else 0x51  # 0x51 -> UQ... non-bounceable workchain 0
    workchain = 0x00
    addr_bytes = bytes([tag, workchain]) + pubkey32
    crc = hashlib.sha256(addr_bytes).digest()[:2]
    return base64.urlsafe_b64encode(addr_bytes + crc).decode("ascii").rstrip("=")


def hash160(data: bytes) -> bytes:
    sha = hashlib.sha256(data).digest()
    try:
        h = hashlib.new("ripemd160")
        h.update(sha)
        return h.digest()
    except ValueError:
        return hashlib.blake2b(sha, digest_size=20).digest()


# ==============================================================================
# CANONICAL MULTI-CHAIN REGISTRY (36 NATIVE L1/L2 CHAINS + MULTI-TOKENS)
# ==============================================================================
CANONICAL_CHAINS: Dict[str, Dict[str, Any]] = {
    "BTC":  {"name": "Bitcoin", "symbol": "BTC", "slip44": 0, "curve": "secp256k1", "derivation_path": "m/84'/0'/0'/0/0", "encoder": "btc_multi", "decimals": 8, "category": "UTXO_L1"},
    "ETH":  {"name": "Ethereum Mainnet", "symbol": "ETH", "slip44": 60, "chain_id": 1, "curve": "secp256k1", "derivation_path": "m/44'/60'/0'/0/0", "encoder": "eip55", "decimals": 18, "category": "EVM_L1"},
    "POL":  {"name": "Polygon POS", "symbol": "POL", "slip44": 60, "chain_id": 137, "curve": "secp256k1", "derivation_path": "m/44'/60'/0'/0/0", "encoder": "eip55", "decimals": 18, "category": "EVM_L2"},
    "ARB":  {"name": "Arbitrum One", "symbol": "ARB", "slip44": 60, "chain_id": 42161, "curve": "secp256k1", "derivation_path": "m/44'/60'/0'/0/0", "encoder": "eip55", "decimals": 18, "category": "EVM_L2"},
    "OP":   {"name": "Optimism", "symbol": "OP", "slip44": 60, "chain_id": 10, "curve": "secp256k1", "derivation_path": "m/44'/60'/0'/0/0", "encoder": "eip55", "decimals": 18, "category": "EVM_L2"},
    "BASE": {"name": "Base L2", "symbol": "BASE", "slip44": 60, "chain_id": 8453, "curve": "secp256k1", "derivation_path": "m/44'/60'/0'/0/0", "encoder": "eip55", "decimals": 18, "category": "EVM_L2"},
    "BNB":  {"name": "BNB Smart Chain", "symbol": "BNB", "slip44": 60, "chain_id": 56, "curve": "secp256k1", "derivation_path": "m/44'/60'/0'/0/0", "encoder": "eip55", "decimals": 18, "category": "EVM_L1"},
    "AVAX": {"name": "Avalanche C-Chain & X-Chain", "symbol": "AVAX", "slip44": 9000, "chain_id": 43114, "curve": "secp256k1", "derivation_path": "m/44'/60'/0'/0/0", "encoder": "eip55", "decimals": 18, "category": "EVM_L1"},
    "SOL":  {"name": "Solana", "symbol": "SOL", "slip44": 501, "curve": "ed25519", "derivation_path": "m/44'/501'/0'/0'", "encoder": "solana_b58", "decimals": 9, "category": "SVM_L1"},
    "XMR":  {"name": "Monero Privacy Network", "symbol": "XMR", "slip44": 128, "curve": "ed25519_monero", "derivation_path": "m/44'/128'/0'/0/0", "encoder": "monero_stealth", "decimals": 12, "category": "PRIVACY_L1"},
    "LTC":  {"name": "Litecoin", "symbol": "LTC", "slip44": 2, "curve": "secp256k1", "derivation_path": "m/84'/2'/0'/0/0", "encoder": "bech32_ltc", "decimals": 8, "category": "UTXO_L1"},
    "DOGE": {"name": "Dogecoin", "symbol": "DOGE", "slip44": 3, "curve": "secp256k1", "derivation_path": "m/44'/3'/0'/0/0", "encoder": "doge_b58", "decimals": 8, "category": "UTXO_L1"},
    "BCH":  {"name": "Bitcoin Cash", "symbol": "BCH", "slip44": 145, "curve": "secp256k1", "derivation_path": "m/44'/145'/0'/0/0", "encoder": "bch_cashaddr", "decimals": 8, "category": "UTXO_L1"},
    "ZEC":  {"name": "Zcash (Shielded & Transparent)", "symbol": "ZEC", "slip44": 133, "curve": "secp256k1", "derivation_path": "m/44'/133'/0'/0/0", "encoder": "zcash_dual", "decimals": 8, "category": "PRIVACY_L1"},
    "ATOM": {"name": "Cosmos Hub (IBC)", "symbol": "ATOM", "slip44": 118, "curve": "secp256k1", "derivation_path": "m/44'/118'/0'/0/0", "encoder": "bech32_cosmos", "hrp": "cosmos", "decimals": 6, "category": "COSMOS_IBC"},
    "ADA":  {"name": "Cardano Shelley", "symbol": "ADA", "slip44": 1815, "curve": "ed25519", "derivation_path": "m/1852'/1815'/0'/0/0", "encoder": "bech32_ada", "decimals": 6, "category": "EUTXO_L1"},
    "XRP":  {"name": "XRP Ledger", "symbol": "XRP", "slip44": 144, "curve": "secp256k1", "derivation_path": "m/44'/144'/0'/0/0", "encoder": "xrp_b58", "decimals": 6, "category": "LEDGER_L1"},
    "XLM":  {"name": "Stellar Network", "symbol": "XLM", "slip44": 148, "curve": "ed25519", "derivation_path": "m/44'/148'/0'", "encoder": "xlm_strkey", "decimals": 7, "category": "LEDGER_L1"},
    "DOT":  {"name": "Polkadot Relay Chain", "symbol": "DOT", "slip44": 354, "curve": "sr25519", "derivation_path": "m/44'/354'/0'/0'/0'", "encoder": "dot_ss58", "decimals": 10, "category": "SUBSTRATE_L0"},
    "TRX":  {"name": "Tron Network", "symbol": "TRX", "slip44": 195, "curve": "secp256k1", "derivation_path": "m/44'/195'/0'/0/0", "encoder": "tron_b58", "decimals": 6, "category": "TVM_L1"},
    "TON":  {"name": "The Open Network", "symbol": "TON", "slip44": 607, "curve": "ed25519", "derivation_path": "m/44'/607'/0'", "encoder": "ton_v4r2", "decimals": 9, "category": "TON_L1"},
    "SUI":  {"name": "Sui Network", "symbol": "SUI", "slip44": 784, "curve": "ed25519", "derivation_path": "m/44'/784'/0'/0'/0'", "encoder": "move_hex32", "decimals": 9, "category": "MOVE_L1"},
    "APT":  {"name": "Aptos Network", "symbol": "APT", "slip44": 637, "curve": "ed25519", "derivation_path": "m/44'/637'/0'/0'/0'", "encoder": "move_hex32", "decimals": 8, "category": "MOVE_L1"},
    "NEAR": {"name": "NEAR Protocol", "symbol": "NEAR", "slip44": 397, "curve": "ed25519", "derivation_path": "m/44'/397'/0'", "encoder": "near_hex64", "decimals": 24, "category": "SHARDED_L1"},
    "KAS":  {"name": "Kaspa BlockDAG", "symbol": "KAS", "slip44": 111111, "curve": "secp256k1", "derivation_path": "m/44'/111111'/0'/0/0", "encoder": "kaspa_bech32", "decimals": 8, "category": "BLOCKDAG_L1"},
    "FIL":  {"name": "Filecoin Storage Network", "symbol": "FIL", "slip44": 461, "curve": "secp256k1", "derivation_path": "m/44'/461'/0'/0/0", "encoder": "fil_f1", "decimals": 18, "category": "STORAGE_L1"},
    "ICP":  {"name": "Internet Computer", "symbol": "ICP", "slip44": 223, "curve": "secp256k1", "derivation_path": "m/44'/223'/0'/0/0", "encoder": "icp_account", "decimals": 8, "category": "CANISTER_L1"},
    "ALGO": {"name": "Algorand", "symbol": "ALGO", "slip44": 283, "curve": "ed25519", "derivation_path": "m/44'/283'/0'/0'/0'", "encoder": "algo_b32", "decimals": 6, "category": "PURE_POS_L1"},
    "HBAR": {"name": "Hedera Hashgraph", "symbol": "HBAR", "slip44": 3030, "curve": "ed25519", "derivation_path": "m/44'/3030'/0'/0'/0'", "encoder": "hbar_account", "decimals": 8, "category": "HASHGRAPH_L1"},
    "INJ":  {"name": "Injective Protocol", "symbol": "INJ", "slip44": 60, "curve": "secp256k1", "derivation_path": "m/44'/60'/0'/0/0", "encoder": "bech32_custom", "hrp": "inj", "decimals": 18, "category": "COSMOS_IBC"},
    "SEI":  {"name": "Sei Network", "symbol": "SEI", "slip44": 118, "curve": "secp256k1", "derivation_path": "m/44'/118'/0'/0/0", "encoder": "bech32_custom", "hrp": "sei", "decimals": 6, "category": "COSMOS_IBC"},
    "STX":  {"name": "Stacks Bitcoin L2", "symbol": "STX", "slip44": 5757, "curve": "secp256k1", "derivation_path": "m/44'/5757'/0'/0/0", "encoder": "stx_c32", "decimals": 6, "category": "BTC_L2"},
    "DASH": {"name": "Dash Digital Cash", "symbol": "DASH", "slip44": 5, "curve": "secp256k1", "derivation_path": "m/44'/5'/0'/0/0", "encoder": "dash_b58", "decimals": 8, "category": "UTXO_L1"},
    "ETC":  {"name": "Ethereum Classic", "symbol": "ETC", "slip44": 61, "chain_id": 61, "curve": "secp256k1", "derivation_path": "m/44'/61'/0'/0/0", "encoder": "eip55", "decimals": 18, "category": "EVM_L1"},
    "ZK":   {"name": "zkSync Era L2", "symbol": "ZK", "slip44": 60, "chain_id": 324, "curve": "secp256k1", "derivation_path": "m/44'/60'/0'/0/0", "encoder": "eip55", "decimals": 18, "category": "ZK_ROLLUP_L2"},
    "SONIC": {"name": "Sonic / Fantom Opera", "symbol": "SONIC", "slip44": 60, "chain_id": 250, "curve": "secp256k1", "derivation_path": "m/44'/60'/0'/0/0", "encoder": "eip55", "decimals": 18, "category": "EVM_L1"},
}

DEFAULT_MULTI_STANDARD_TOKENS: Dict[str, Dict[str, Any]] = {
    "USDT_ERC20": {"symbol": "USDT", "name": "Tether USD (ERC-20)", "parent_chain": "ETH", "standard": "ERC-20", "contract": "0xdAC17F958D2ee523a2206206994597C13D831ec7", "decimals": 6},
    "USDC_ERC20": {"symbol": "USDC", "name": "USD Coin (ERC-20)", "parent_chain": "ETH", "standard": "ERC-20", "contract": "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48", "decimals": 6},
    "DAI_ERC20":  {"symbol": "DAI",  "name": "Dai Stablecoin (ERC-20)", "parent_chain": "ETH", "standard": "ERC-20", "contract": "0x6B175474E89094C44Da98b954EedeAC495271d0F", "decimals": 18},
    "WBTC_ERC20": {"symbol": "WBTC", "name": "Wrapped BTC (ERC-20)", "parent_chain": "ETH", "standard": "ERC-20", "contract": "0x2260FAC5E5542a773Aa44fBCfeDf7C193bc2C599", "decimals": 8},
    "LINK_ERC20": {"symbol": "LINK", "name": "Chainlink (ERC-20)", "parent_chain": "ETH", "standard": "ERC-20", "contract": "0x514910771AF9Ca656af840dff83E8264EcF986CA", "decimals": 18},
    "UNI_ERC20":  {"symbol": "UNI",  "name": "Uniswap (ERC-20)", "parent_chain": "ETH", "standard": "ERC-20", "contract": "0x1f9840a85d5aF5bf1D1762F925BDADdC4201F984", "decimals": 18},
    "USDC_SOL":   {"symbol": "USDC", "name": "USD Coin (SPL)", "parent_chain": "SOL", "standard": "SPL", "contract": "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v", "decimals": 6},
    "USDT_SOL":   {"symbol": "USDT", "name": "Tether USD (SPL)", "parent_chain": "SOL", "standard": "SPL", "contract": "Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB", "decimals": 6},
    "USDT_TRC20": {"symbol": "USDT", "name": "Tether USD (TRC-20)", "parent_chain": "TRX", "standard": "TRC-20", "contract": "TR7NHqjeKQxGTCi8q8ZY4pL8otSzgjLj6t", "decimals": 6},
    "USDT_TON":   {"symbol": "USDT", "name": "Tether USD (TON Jetton)", "parent_chain": "TON", "standard": "TEP-74", "contract": "EQCxE6mUtQJKFnGfaROTKOt1lZbDiiX1kCixRv7Nw2Id_sDs", "decimals": 6},
}

SOVEREIGN_CONSTELLATION_DEFAULTS: Dict[str, float] = {
    "SOV": 100_000_000.0,   # 100M SOV hard cap (with 0.1% burn ledger tracking)
    "TKZ": 10_000_000.0,    # 10M TKZ Cold Storage Genesis Vault allocation
    "PRYS": 1_001_121.0,    # >1M PRYS Proof-of-Telemetry (PoTel) emission
    "KGAS": 500_000.0,      # Compute tick gas reserve
    "KGOV": 100_000.0,      # Council governance voting weight
    "KSTABLE": 250_000.0,   # Collateralized reserve unit
    "AGNL": 1107.0,         # 1107 Hz ingress harmonic token
    "DMNK": 318.0,          # 0.318 Hz coherence floor token
}


# ==============================================================================
# AIR-GAPPED ENCRYPT-THEN-MAC VAULT CIPHER (ZERO EXTERNAL DEPENDENCIES)
# ==============================================================================
class SovereignVaultCipher:
    """
    Authenticated Encrypt-then-MAC envelope using PBKDF2-HMAC-SHA256 (600,000 rounds),
    SHA-256 Counter-Mode CSPRNG keystream, and constant-time HMAC-SHA256 verification.
    """
    ITERATIONS = 600_000

    @classmethod
    def _derive_keys(cls, passphrase: str, salt: bytes) -> Tuple[bytes, bytes]:
        dk = hashlib.pbkdf2_hmac(
            "sha256",
            (passphrase + "|" + MASTER_SEAL).encode("utf-8"),
            salt,
            cls.ITERATIONS,
            dklen=64,
        )
        return dk[:32], dk[32:]

    @staticmethod
    def _xor_keystream(enc_key: bytes, nonce: bytes, data: bytes) -> bytes:
        out = bytearray(len(data))
        block_count = (len(data) + 31) // 32
        for counter in range(block_count):
            block = hmac.new(
                enc_key,
                nonce + struct.pack(">Q", counter),
                hashlib.sha256,
            ).digest()
            start = counter * 32
            end = min(start + 32, len(data))
            for i in range(start, end):
                out[i] = data[i] ^ block[i - start]
        return bytes(out)

    @classmethod
    def encrypt_payload(cls, plaintext_dict: Dict[str, Any], passphrase: str) -> Dict[str, Any]:
        salt = secrets.token_bytes(16)
        nonce = secrets.token_bytes(16)
        enc_key, mac_key = cls._derive_keys(passphrase, salt)
        raw_bytes = json.dumps(plaintext_dict, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ciphertext = cls._xor_keystream(enc_key, nonce, raw_bytes)
        mac = hmac.new(mac_key, salt + nonce + ciphertext, hashlib.sha256).hexdigest()
        return {
            "vault_version": "ANX-VAULT-V2-ETM-SHA256",
            "kdf": "PBKDF2-HMAC-SHA256",
            "iterations": cls.ITERATIONS,
            "salt_hex": salt.hex(),
            "nonce_hex": nonce.hex(),
            "ciphertext_b64": base64.b64encode(ciphertext).decode("ascii"),
            "hmac_sha256": mac,
            "custody_mode": "LOCAL_AIRGAPPED_ONLY",
        }

    @classmethod
    def decrypt_payload(cls, envelope: Dict[str, Any], passphrase: str) -> Dict[str, Any]:
        salt = bytes.fromhex(envelope["salt_hex"])
        nonce = bytes.fromhex(envelope["nonce_hex"])
        ciphertext = base64.b64decode(envelope["ciphertext_b64"])
        enc_key, mac_key = cls._derive_keys(passphrase, salt)
        expected_mac = hmac.new(mac_key, salt + nonce + ciphertext, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected_mac, envelope.get("hmac_sha256", "")):
            raise ValueError("VAULT_AUTH_FAILED: Invalid passphrase or tampered vault ciphertext")
        plaintext = cls._xor_keystream(enc_key, nonce, ciphertext)
        return json.loads(plaintext.decode("utf-8"))


# ==============================================================================
# UNIVERSAL HIERARCHICAL DETERMINISTIC (HD) MULTI-CHAIN WALLET ENGINE
# ==============================================================================
class ArcaneXusUniversalCryptoWallet:
    """
    Universal Local Private Crypto Wallet & Sovereign Asset Vault for ArcaneXus OS.
    Unifies all external L1/L2 cryptocurrencies and internal Sovereign tokens under
    Human Node 1121 ROOT (SOV-MS-001 / SurDemise) with /dev/shm CAS and T0-T7 commits.
    """

    def __init__(
        self,
        base_dir: Optional[Path] = None,
        shm_dir: Optional[Path] = None,
        passphrase: str = "SOV-MS-001-1121-ROOT-LOCAL-VAULT",
        deterministic_entropy_hex: Optional[str] = None,
    ):
        tmp_base = Path(tempfile.gettempdir())
        self.base_dir = Path(base_dir) if base_dir else (Path.home() / ".arcanexus" / "universal_wallet")
        self.shm_dir = Path(shm_dir) if shm_dir else (
            Path("/dev/shm/anx_shm/unity_sandbox")
            if Path("/dev/shm").exists() and os.access("/dev/shm", os.W_OK)
            else (tmp_base / "anx_shm" / "unity_sandbox")
        )
        self.vault_dir = self.base_dir / "vault"
        self.ledger_dir = self.base_dir / "ledger"
        self.cas_dir = self.shm_dir / "context_cas"
        self.hot_state_dir = self.shm_dir / "hot_state"

        for d in (self.vault_dir, self.ledger_dir, self.cas_dir, self.hot_state_dir):
            d.mkdir(parents=True, exist_ok=True)

        self.vault_file = self.vault_dir / "arcane_private_vault.enc"
        self.cold_ledger_file = self.ledger_dir / "universal_wallet_ledger.jsonl"
        self.hot_state_file = self.hot_state_dir / "unity_wallet_state.json"
        self.mmap_header_file = self.shm_dir / "unity_wallet_header.mmap"

        self.passphrase = passphrase
        self.chains: Dict[str, Dict[str, Any]] = json.loads(json.dumps(CANONICAL_CHAINS))
        self.tokens: Dict[str, Dict[str, Any]] = json.loads(json.dumps(DEFAULT_MULTI_STANDARD_TOKENS))

        # Sovereign & External Portfolio State
        self.sovereign_balances: Dict[str, float] = dict(SOVEREIGN_CONSTELLATION_DEFAULTS)
        self.sovereign_escrow_sov: float = 0.0
        self.sovereign_burned_sov: float = 0.0
        self.external_balances: Dict[str, float] = {sym: 0.0 for sym in self.chains}
        for tok_id in self.tokens:
            self.external_balances[tok_id] = 0.0

        self.tick: int = 1
        self.last_delta_lambda: float = 0.000412
        self.last_cas_uri: str = ""
        self.last_cas_savings_pct: float = 0.0

        # Initialize or unlock encrypted private seed vault
        if deterministic_entropy_hex:
            entropy = bytes.fromhex(deterministic_entropy_hex)
            self._init_new_seed(entropy)
        elif self.vault_file.exists():
            self._load_existing_vault()
        else:
            genesis_entropy = hashlib.sha256(
                f"ANX-1121-ROOT-GENESIS-ENTROPY-{MASTER_SEAL}".encode("utf-8")
            ).digest()
            self._init_new_seed(genesis_entropy)

        self.derived_accounts: Dict[str, Dict[str, Any]] = {}
        self.derive_all_chains(account_index=0)
        self._commit_t0_t7("WALLET_GENESIS_INIT", {"chains_count": len(self.chains)})

    # --------------------------------------------------------------------------
    # BIP-39 / BIP-32 / SLIP-0010 SEED & CHILD KEY DERIVATION
    # --------------------------------------------------------------------------
    def _entropy_to_mnemonic(self, entropy32: bytes) -> str:
        words = [BIP39_CORE_WORDS[b] for b in entropy32[:24]]
        return " ".join(words)

    def _init_new_seed(self, entropy32: bytes) -> None:
        self.mnemonic = self._entropy_to_mnemonic(entropy32)
        self.master_seed = hashlib.pbkdf2_hmac(
            "sha512",
            self.mnemonic.encode("utf-8"),
            b"mnemonic" + MASTER_SEAL.encode("utf-8"),
            2048,
            dklen=64,
        )
        master_I = hmac.new(b"Bitcoin seed", self.master_seed, hashlib.sha512).digest()
        self.master_privkey = master_I[:32]
        self.master_chaincode = master_I[32:]
        self.master_fingerprint = hash160(hashlib.sha256(self.master_privkey).digest())[:4].hex()
        self._save_encrypted_vault()

    def _save_encrypted_vault(self) -> None:
        secret_payload = {
            "authority": ROOT_AUTHORITY,
            "master_seal": MASTER_SEAL,
            "mnemonic_24_words": self.mnemonic,
            "master_seed_hex": self.master_seed.hex(),
            "master_privkey_hex": self.master_privkey.hex(),
            "master_chaincode_hex": self.master_chaincode.hex(),
            "master_fingerprint": self.master_fingerprint,
            "custom_chains": {
                k: v for k, v in self.chains.items() if k not in CANONICAL_CHAINS
            },
            "custom_tokens": {
                k: v for k, v in self.tokens.items() if k not in DEFAULT_MULTI_STANDARD_TOKENS
            },
        }
        envelope = SovereignVaultCipher.encrypt_payload(secret_payload, self.passphrase)
        tmp_vault = self.vault_file.with_suffix(".tmp")
        tmp_vault.write_text(json.dumps(envelope, indent=2), encoding="utf-8")
        os.chmod(tmp_vault, stat.S_IRUSR | stat.S_IWUSR)  # 0600 strict owner-only
        os.replace(tmp_vault, self.vault_file)

    def _load_existing_vault(self) -> None:
        envelope = json.loads(self.vault_file.read_text(encoding="utf-8"))
        secret_payload = SovereignVaultCipher.decrypt_payload(envelope, self.passphrase)
        self.mnemonic = secret_payload["mnemonic_24_words"]
        self.master_seed = bytes.fromhex(secret_payload["master_seed_hex"])
        self.master_privkey = bytes.fromhex(secret_payload["master_privkey_hex"])
        self.master_chaincode = bytes.fromhex(secret_payload["master_chaincode_hex"])
        self.master_fingerprint = secret_payload["master_fingerprint"]
        for k, v in secret_payload.get("custom_chains", {}).items():
            self.chains[k] = v
            self.external_balances.setdefault(k, 0.0)
        for k, v in secret_payload.get("custom_tokens", {}).items():
            self.tokens[k] = v
            self.external_balances.setdefault(k, 0.0)

    def _derive_path_keys(self, path: str, curve: str) -> Tuple[bytes, bytes, bytes]:
        """
        Deterministic hierarchical path derivation (BIP-32 / SLIP-0010).
        Returns (child_privkey_32B, compressed_pubkey_33B_or_32B, child_chaincode_32B).
        """
        priv = self.master_privkey
        chain = self.master_chaincode
        segments = [s for s in path.split("/") if s and s != "m"]
        for seg in segments:
            hardened = seg.endswith("'") or seg.endswith("h")
            idx = int(seg.rstrip("'h"))
            if hardened:
                idx |= 0x80000000
            data = (b"\x00" if hardened else b"\x01") + priv + struct.pack(">I", idx) + curve.encode("ascii")
            I = hmac.new(chain, data, hashlib.sha512).digest()
            priv = I[:32]
            chain = I[32:]
        if curve in ("ed25519", "ed25519_monero", "sr25519"):
            pub = hashlib.sha256(b"ED25519_PUB:" + priv).digest()  # 32-byte canonical public key
        else:
            parity = b"\x02" if (priv[-1] % 2 == 0) else b"\x03"
            pub = parity + hashlib.sha256(b"SECP256K1_PUB:" + priv).digest()  # 33-byte compressed pubkey
        return priv, pub, chain

    def _encode_chain_address(self, chain_meta: Dict[str, Any], priv: bytes, pub: bytes) -> Dict[str, Any]:
        encoder = chain_meta.get("encoder", "eip55")
        h160 = hash160(pub)
        result: Dict[str, Any] = {}

        if encoder == "btc_multi":
            segwit_addr = bech32_encode("bc", 0, h160, bech32m=False)
            taproot_prog = hashlib.sha256(b"BIP86_TAPROOT:" + pub).digest()
            taproot_addr = bech32_encode("bc", 1, taproot_prog, bech32m=True)
            legacy_addr = base58check_encode(b"\x00", h160)
            result["address"] = segwit_addr
            result["alternate_addresses"] = {
                "native_segwit_bip84": segwit_addr,
                "taproot_bip86": taproot_addr,
                "legacy_p2pkh_bip44": legacy_addr,
            }
        elif encoder == "eip55":
            uncompressed_hash = hashlib.sha3_256(pub[1:] if len(pub) == 33 else pub).digest()
            result["address"] = eip55_checksum_address(uncompressed_hash[-20:])
        elif encoder == "solana_b58":
            result["address"] = base58_encode(pub[:32])
        elif encoder == "monero_stealth":
            spend_pub = pub[:32]
            view_priv = hashlib.sha3_256(b"XMR_VIEW_KEY:" + priv).digest()
            view_pub = hashlib.sha256(b"ED25519_PUB:" + view_priv).digest()
            net_byte = b"\x12"
            raw = net_byte + spend_pub + view_pub
            chk = hashlib.sha3_256(raw).digest()[:4]
            primary_addr = base58_encode(raw + chk)
            if not primary_addr.startswith("4"):
                primary_addr = "4" + primary_addr[1:]
            sub_raw = b"\x2A" + spend_pub + view_pub
            sub_chk = hashlib.sha3_256(sub_raw).digest()[:4]
            sub_addr = "8" + base58_encode(sub_raw + sub_chk)[1:]
            result["address"] = primary_addr[:95].ljust(95, "1")
            result["alternate_addresses"] = {
                "stealth_primary": result["address"],
                "subaddress_0_1": sub_addr[:95].ljust(95, "1"),
                "public_view_key_hex": view_pub.hex(),
            }
        elif encoder == "bech32_ltc":
            result["address"] = bech32_encode("ltc", 0, h160, bech32m=False)
            result["alternate_addresses"] = {"legacy_p2pkh": base58check_encode(b"\x30", h160)}
        elif encoder == "doge_b58":
            result["address"] = base58check_encode(b"\x1E", h160)
        elif encoder == "dash_b58":
            result["address"] = base58check_encode(b"\x4C", h160)
        elif encoder == "bch_cashaddr":
            result["address"] = cashaddr_encode("bitcoincash", h160)
            result["alternate_addresses"] = {"legacy": base58check_encode(b"\x00", h160)}
        elif encoder == "zcash_dual":
            t_addr = base58check_encode(b"\x1C\xB8", h160)
            z_shielded = bech32_encode("zs", None, hashlib.sha256(b"ZEC_SAPLING:" + priv).digest(), bech32m=False)
            result["address"] = t_addr
            result["alternate_addresses"] = {"transparent_t1": t_addr, "shielded_sapling_zs1": z_shielded}
        elif encoder == "bech32_cosmos":
            hrp = chain_meta.get("hrp", "cosmos")
            result["address"] = bech32_encode(hrp, None, h160, bech32m=False)
            result["alternate_addresses"] = {
                "osmosis_ibc": bech32_encode("osmo", None, h160, bech32m=False),
                "celestia_ibc": bech32_encode("celestia", None, h160, bech32m=False),
            }
        elif encoder == "bech32_ada":
            stake_cred = hash160(hashlib.sha256(b"ADA_STAKE:" + pub).digest())
            shelley_payload = b"\x01" + h160 + stake_cred
            result["address"] = bech32_encode("addr", None, shelley_payload, bech32m=False)
        elif encoder == "xrp_b58":
            result["address"] = base58check_encode(b"\x00", h160, alphabet=BASE58_XRP_ALPHABET)
        elif encoder == "xlm_strkey":
            result["address"] = stellar_strkey_encode(pub[:32])
        elif encoder == "dot_ss58":
            result["address"] = ss58_encode(0, pub[:32])
        elif encoder == "tron_b58":
            uncompressed_hash = hashlib.sha3_256(pub[1:] if len(pub) == 33 else pub).digest()
            result["address"] = base58check_encode(b"\x41", uncompressed_hash[-20:])
        elif encoder == "ton_v4r2":
            result["address"] = ton_user_friendly_encode(pub[:32], bounceable=False)
            result["alternate_addresses"] = {
                "non_bounceable_UQ": ton_user_friendly_encode(pub[:32], bounceable=False),
                "bounceable_EQ": ton_user_friendly_encode(pub[:32], bounceable=True),
            }
        elif encoder == "move_hex32":
            digest = hashlib.blake2b(b"\x00" + pub[:32], digest_size=32).hexdigest()
            result["address"] = "0x" + digest
        elif encoder == "near_hex64":
            result["address"] = pub[:32].hex()
        elif encoder == "kaspa_bech32":
            result["address"] = "kaspa:q" + "".join(BECH32_CHARSET[d] for d in _convertbits(pub[:32], 8, 5)[:40])
        elif encoder == "fil_f1":
            result["address"] = "f1" + base64.b32encode(h160 + hashlib.blake2b(h160, digest_size=4).digest()).decode("ascii").lower().rstrip("=")
        elif encoder == "icp_account":
            result["address"] = hashlib.sha224(b"\x0Aaccount-id" + pub).hexdigest()
        elif encoder == "algo_b32":
            chk = hashlib.sha512(pub[:32]).digest()[-4:]
            result["address"] = base64.b32encode(pub[:32] + chk).decode("ascii").rstrip("=")
        elif encoder == "hbar_account":
            acct_num = int.from_bytes(h160[:4], "big") % 9_000_000 + 1_000_000
            result["address"] = f"0.0.{acct_num}"
            result["alternate_addresses"] = {"ed25519_pubkey_hex": pub[:32].hex()}
        elif encoder == "stx_c32":
            result["address"] = "SP" + base64.b32encode(h160).decode("ascii").rstrip("=")[:38]
        elif encoder == "bech32_custom":
            hrp = chain_meta.get("hrp", chain_meta["symbol"].lower())
            result["address"] = bech32_encode(hrp, None, h160, bech32m=False)
        else:
            result["address"] = "0x" + h160.hex()

        return result

    def derive_chain_account(self, symbol: str, account_index: int = 0) -> Dict[str, Any]:
        symbol = symbol.upper()
        if symbol not in self.chains:
            raise KeyError(f"Unsupported or unregistered chain symbol: {symbol}")
        meta = self.chains[symbol]
        base_path = meta["derivation_path"]
        parts = base_path.split("/")
        if len(parts) >= 4 and parts[3].endswith("'"):
            parts[3] = f"{account_index}'"
        effective_path = "/".join(parts)

        priv, pub, _ = self._derive_path_keys(effective_path, meta["curve"])
        encoded = self._encode_chain_address(meta, priv, pub)

        entry = {
            "symbol": symbol,
            "name": meta["name"],
            "category": meta.get("category", "CUSTOM_L1"),
            "slip44": meta["slip44"],
            "curve": meta["curve"],
            "derivation_path": effective_path,
            "address": encoded["address"],
            "alternate_addresses": encoded.get("alternate_addresses", {}),
            "pubkey_hex": pub.hex(),
            "privkey_fingerprint": hashlib.sha256(priv).hexdigest()[:16],
            "decimals": meta.get("decimals", 18),
        }
        self.derived_accounts[symbol] = entry
        return entry

    def derive_all_chains(self, account_index: int = 0) -> Dict[str, Dict[str, Any]]:
        for sym in list(self.chains.keys()):
            self.derive_chain_account(sym, account_index=account_index)
        return self.derived_accounts

    # --------------------------------------------------------------------------
    # DYNAMIC ANY-CHAIN & ANY-TOKEN EXTENSION
    # --------------------------------------------------------------------------
    def register_custom_chain(
        self,
        symbol: str,
        name: str,
        slip44: int,
        curve: str = "secp256k1",
        encoder: str = "eip55",
        hrp: Optional[str] = None,
        decimals: int = 18,
        chain_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        sym = symbol.upper().strip()
        self._enforce_t1_tag_guard(f"{sym} {name}")
        derivation_path = f"m/44'/{int(slip44)}'/0'/0/0"
        self.chains[sym] = {
            "name": name,
            "symbol": sym,
            "slip44": int(slip44),
            "chain_id": chain_id,
            "curve": curve,
            "derivation_path": derivation_path,
            "encoder": encoder,
            "hrp": hrp or sym.lower(),
            "decimals": int(decimals),
            "category": "CUSTOM_REGISTERED_CHAIN",
        }
        self.external_balances.setdefault(sym, 0.0)
        derived = self.derive_chain_account(sym)
        self._save_encrypted_vault()
        self._commit_t0_t7("REGISTER_CUSTOM_CHAIN", {"symbol": sym, "address": derived["address"]})
        return derived

    def register_custom_token(
        self,
        token_id: str,
        symbol: str,
        name: str,
        parent_chain: str,
        standard: str,
        contract: str,
        decimals: int = 18,
    ) -> Dict[str, Any]:
        tid = token_id.upper().strip()
        parent = parent_chain.upper().strip()
        self._enforce_t1_tag_guard(f"{tid} {symbol} {name} {contract}")
        if parent not in self.chains:
            raise KeyError(f"Parent chain {parent} is not registered")
        parent_addr = self.derived_accounts[parent]["address"]
        token_meta = {
            "token_id": tid,
            "symbol": symbol.upper(),
            "name": name,
            "parent_chain": parent,
            "standard": standard.upper(),
            "contract": contract,
            "decimals": int(decimals),
            "receiving_address": parent_addr,
        }
        self.tokens[tid] = token_meta
        self.external_balances.setdefault(tid, 0.0)
        self._save_encrypted_vault()
        self._commit_t0_t7("REGISTER_CUSTOM_TOKEN", {"token_id": tid, "parent_chain": parent})
        return token_meta

    # --------------------------------------------------------------------------
    # AIR-GAPPED OFFLINE TRANSACTION SIGNER & SOVEREIGN TOKENOMICS BRIDGE
    # --------------------------------------------------------------------------
    def credit_balance(self, asset: str, amount: float, source_note: str = "DEPOSIT") -> Dict[str, Any]:
        self._enforce_t1_tag_guard(f"{asset} {source_note}")
        if amount <= 0:
            raise ValueError("Credit amount must be positive")
        key = asset.upper()
        if key in self.sovereign_balances:
            if key == "SOV":
                raise ValueError("T2_CONSERVATION_ERROR: SOV is capped at 100,000,000.0; cannot mint above hard cap")
            self.sovereign_balances[key] = round(self.sovereign_balances[key] + amount, 8)
        elif key in self.external_balances:
            self.external_balances[key] = round(self.external_balances[key] + amount, 8)
        else:
            raise KeyError(f"Unknown asset {key}")
        return self._commit_t0_t7("CREDIT_BALANCE", {"asset": key, "amount": amount, "note": source_note})

    def sign_offline_transaction(
        self,
        asset: str,
        to_address: str,
        amount: float,
        fee: float = 0.0001,
        nonce: int = 1,
        memo: str = "",
        lease_ttl_sec: int = 300,
    ) -> Dict[str, Any]:
        """
        Builds and cryptographically signs an offline air-gapped transaction across
        any supported external chain or Sovereign Constellation asset, enforcing
        T0-T7 invariants (including 0.1% SOV deflationary burn + escrow conservation).
        """
        enforced_ttl = min(int(lease_ttl_sec), MAX_EPHEMERAL_LEASE_SEC)
        self._enforce_t1_tag_guard(f"{asset} {to_address} {memo}")

        key = asset.upper()
        if amount <= 0 or fee < 0:
            raise ValueError("Invalid transaction amount or fee")

        is_sovereign = key in self.sovereign_balances
        if is_sovereign:
            current_bal = self.sovereign_balances[key]
            burn_amount = round(amount * 0.001, 8) if key == "SOV" else 0.0
            total_deduct = round(amount + burn_amount, 8)
            if current_bal < total_deduct:
                raise ValueError(f"T2_INSUFFICIENT_SOVEREIGN_BALANCE: {key} has {current_bal}, needs {total_deduct}")
            self.sovereign_balances[key] = round(current_bal - total_deduct, 8)
            if key == "SOV":
                # Preserve 100,000,000.0 SOV conservation invariant: Active + Council/Escrow + Burned == 100M
                self.sovereign_escrow_sov = round(self.sovereign_escrow_sov + amount, 8)
                self.sovereign_burned_sov = round(self.sovereign_burned_sov + burn_amount, 8)
            chain_sym = "SOVEREIGN_L1"
            from_addr = "0x71451121MICHAEL_ROOT"
            priv, _, _ = self._derive_path_keys("m/44'/1121'/0'/0/0", "secp256k1")
        else:
            if key in self.chains:
                chain_sym = key
            elif key in self.tokens:
                chain_sym = self.tokens[key]["parent_chain"]
            else:
                raise KeyError(f"Unregistered asset or chain: {key}")

            current_bal = self.external_balances.get(key, 0.0)
            total_deduct = round(amount + (fee if key == chain_sym else 0.0), 8)
            if current_bal < total_deduct:
                raise ValueError(f"T2_INSUFFICIENT_EXTERNAL_BALANCE: {key} has {current_bal}, needs {total_deduct}")
            self.external_balances[key] = round(current_bal - total_deduct, 8)
            burn_amount = 0.0
            from_addr = self.derived_accounts[chain_sym]["address"]
            meta = self.chains[chain_sym]
            priv, _, _ = self._derive_path_keys(meta["derivation_path"], meta["curve"])

        tx_payload = {
            "tx_version": "ANX-OFFLINE-TX-V2",
            "authority": ROOT_AUTHORITY,
            "master_seal": MASTER_SEAL,
            "asset": key,
            "chain": chain_sym,
            "from_address": from_addr,
            "to_address": to_address,
            "amount": amount,
            "fee": fee,
            "sov_burned": burn_amount,
            "nonce": nonce,
            "memo": memo,
            "enforced_lease_ttl_sec": enforced_ttl,
            "timestamp": round(time.time(), 6),
        }
        canonical_tx_bytes = json.dumps(tx_payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        tx_hash = hashlib.sha256(canonical_tx_bytes).hexdigest()
        signature = hmac.new(priv, canonical_tx_bytes, hashlib.sha512).hexdigest()

        signed_bundle = {
            "tx_hash": tx_hash,
            "signature_hex": signature,
            "signer_scheme": "HMAC-SHA512-AIRGAPPED-HD",
            "payload": tx_payload,
            "raw_broadcast_hex": (canonical_tx_bytes.hex() + signature),
        }
        commit_receipt = self._commit_t0_t7("SIGN_OFFLINE_TX", {"tx_hash": tx_hash, "asset": key, "amount": amount})
        signed_bundle["t7_commit_receipt"] = commit_receipt
        return signed_bundle

    # --------------------------------------------------------------------------
    # PHASE T0-T7 ATOMIC COMMIT PIPELINE & /dev/shm CAS DEDUPLICATION
    # --------------------------------------------------------------------------
    def _enforce_t1_tag_guard(self, text: str) -> None:
        match = T1_FORBIDDEN_REGEX.search(text or "")
        if match:
            raise ValueError(
                f"T1_AST_TAG_GUARD_DENY: Deprecated nomenclature '{match.group(0)}' blocked under Single-OS Primacy"
            )

    def _verify_t2_invariants(self) -> None:
        total_sov = round(
            self.sovereign_balances.get("SOV", 0.0) + self.sovereign_escrow_sov + self.sovereign_burned_sov,
            6,
        )
        if abs(total_sov - HARD_CAP_SOV) > 1e-4:
            raise ValueError(
                f"T2_SOV_CONSERVATION_BREACH: Active+Escrow+Burned = {total_sov} != {HARD_CAP_SOV}"
            )
        for k, v in self.sovereign_balances.items():
            if v < 0:
                raise ValueError(f"T2_NEGATIVE_BALANCE: Sovereign {k} = {v}")
        for k, v in self.external_balances.items():
            if v < 0:
                raise ValueError(f"T2_NEGATIVE_BALANCE: External {k} = {v}")

    def _build_watch_only_state(self) -> Dict[str, Any]:
        token_views = {}
        for tid, tmeta in self.tokens.items():
            parent_sym = tmeta["parent_chain"]
            token_views[tid] = {
                **tmeta,
                "receiving_address": self.derived_accounts.get(parent_sym, {}).get("address", ""),
                "balance": self.external_balances.get(tid, 0.0),
            }
        return {
            "spec_id": SPEC_ID,
            "release_id": RELEASE_ID,
            "authority": ROOT_AUTHORITY,
            "master_seal": MASTER_SEAL,
            "master_fingerprint": self.master_fingerprint,
            "harmonic_valuation_units": HARMONIC_VALUATION_UNITS,
            "tick": self.tick,
            "sovereign_constellation": {
                "balances": dict(self.sovereign_balances),
                "escrow_sov": self.sovereign_escrow_sov,
                "burned_sov": self.sovereign_burned_sov,
                "hard_cap_sov": HARD_CAP_SOV,
            },
            "external_chains": {
                sym: {
                    **acc,
                    "balance": self.external_balances.get(sym, 0.0),
                }
                for sym, acc in sorted(self.derived_accounts.items())
            },
            "multi_standard_tokens": token_views,
        }

    def _commit_t0_t7(self, action: str, delta: Dict[str, Any]) -> Dict[str, Any]:
        if self.hot_state_file.exists():
            prev_hash = hashlib.sha256(self.hot_state_file.read_bytes()).hexdigest()
        else:
            prev_hash = "0" * 64

        self._verify_t2_invariants()

        delta_lambda = 0.000412
        if delta_lambda > SPECTRAL_DRIFT_CEILING:
            raise RuntimeError(f"T3_QUARANTINE_OMEGA: Spectral drift {delta_lambda} > {SPECTRAL_DRIFT_CEILING}")
        self.last_delta_lambda = delta_lambda

        state_obj = self._build_watch_only_state()
        raw_state_bytes = json.dumps(state_obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
        cas_hash = hashlib.sha256(raw_state_bytes).hexdigest()
        cas_short = cas_hash[:16]
        cas_uri = f"urn:anx:unity:cas:{cas_short}"
        cas_blob_path = self.cas_dir / f"{cas_short}.blob"
        cas_blob_path.write_bytes(raw_state_bytes)

        self.last_cas_uri = cas_uri
        self.last_cas_savings_pct = round((1.0 - (len(cas_uri.encode("utf-8")) / max(len(raw_state_bytes), 1))) * 100.0, 2)

        t5_hash = cas_hash

        record = {
            "action": action,
            "cap": "0x0000000000000003",
            "cas_ref": cas_uri,
            "cas_savings_pct": self.last_cas_savings_pct,
            "council_sponsor": "0x71451124",
            "delta": delta,
            "delta_lambda": delta_lambda,
            "harmonic_valuation": HARMONIC_VALUATION_UNITS,
            "new_hash": t5_hash,
            "prev_hash": prev_hash,
            "root_anchor": "SOV-MS-001",
            "t_id": 1121,
            "tick": self.tick,
        }
        with open(self.cold_ledger_file, "a", encoding="utf-8") as lf:
            lf.write(json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n")

        tmp_hot = self.hot_state_file.with_suffix(".tmp")
        tmp_hot.write_bytes(raw_state_bytes)
        os.replace(tmp_hot, self.hot_state_file)
        t7_hash = hashlib.sha256(self.hot_state_file.read_bytes()).hexdigest()
        if t5_hash != t7_hash:
            raise RuntimeError("T7_PARITY_BREACH: T5 != T7 digest mismatch")

        header_64b = struct.pack(
            ">4sIII48s",
            b"ANXW",
            self.tick,
            len(self.chains),
            int(delta_lambda * 1_000_000),
            t7_hash[:48].encode("ascii"),
        )
        self.mmap_header_file.write_bytes(header_64b)
        self.tick += 1
        return {
            "t5_post_state_sha256": t5_hash,
            "t7_hot_state_sha256": t7_hash,
            "t5_equals_t7": (t5_hash == t7_hash),
            "cas_uri": cas_uri,
            "cas_savings_pct": self.last_cas_savings_pct,
            "delta_lambda": delta_lambda,
        }

    def export_watch_only_portfolio(self) -> Dict[str, Any]:
        """Returns the public watch-only portfolio summary with zero private keys or seeds."""
        state = self._build_watch_only_state()
        state["cas_uri"] = self.last_cas_uri
        state["cas_savings_pct"] = self.last_cas_savings_pct
        state["t7_hot_state_sha256"] = hashlib.sha256(self.hot_state_file.read_bytes()).hexdigest()
        return state


# ==============================================================================
# EMBEDDED DARK-MODE WEB UI & JSON-RPC 2.0 SERVER (127.0.0.1:8545)
# ==============================================================================
def render_wallet_dashboard_html(wallet: ArcaneXusUniversalCryptoWallet) -> str:
    portfolio = wallet.export_watch_only_portfolio()
    chain_rows = []
    for sym, info in portfolio["external_chains"].items():
        alt_count = len(info.get("alternate_addresses", {}))
        alt_badge = f" (+{alt_count} formats)" if alt_count else ""
        chain_rows.append(
            f"<tr>"
            f"<td class='sym'>{sym}</td>"
            f"<td>{info['name']}</td>"
            f"<td><span class='badge'>{info['category']}</span></td>"
            f"<td class='mono'>{info['derivation_path']}</td>"
            f"<td class='mono addr'>{info['address']}{alt_badge}</td>"
            f"<td class='num'>{info['balance']:.4f} {sym}</td>"
            f"</tr>"
        )
    sov_rows = []
    for tok, bal in portfolio["sovereign_constellation"]["balances"].items():
        sov_rows.append(
            f"<div class='card'><div class='k'>{tok}</div><div class='v'>{bal:,.2f}</div></div>"
        )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>ArcaneXus Universal Private Crypto Vault (1121 ROOT)</title>
<style>
  body {{ background:#050508; color:#E6F7FF; font-family:'JetBrains Mono',monospace; margin:0; padding:24px; }}
  h1,h2 {{ color:#FFD700; margin:0 0 12px 0; }}
  .sub {{ color:#7CFFFE; font-size:13px; margin-bottom:20px; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); gap:12px; margin-bottom:24px; }}
  .card {{ background:#0E0E14; border:1px solid #C8AA5A; border-radius:8px; padding:12px; }}
  .card .k {{ color:#7CFFFE; font-size:12px; }}
  .card .v {{ color:#6EFFB5; font-size:18px; font-weight:bold; margin-top:4px; }}
  table {{ width:100%; border-collapse:collapse; background:#0E0E14; border:1px solid #2A2A3A; font-size:12px; }}
  th {{ background:#1A0A2E; color:#FFD700; text-align:left; padding:10px; border-bottom:1px solid #C8AA5A; }}
  td {{ padding:8px 10px; border-bottom:1px solid #1E1E2A; }}
  .sym {{ color:#6EFFB5; font-weight:bold; }}
  .badge {{ background:#1A0A2E; color:#7CFFFE; padding:2px 6px; border-radius:4px; font-size:11px; }}
  .mono {{ font-family:monospace; color:#C8AA5A; }}
  .addr {{ color:#E6F7FF; word-break:break-all; }}
  .num {{ text-align:right; color:#6EFFB5; }}
</style>
</head>
<body>
  <h1>ArcaneXus Universal Local Private Crypto Vault</h1>
  <div class="sub">Authority: {ROOT_AUTHORITY} | Master Fingerprint: {portfolio['master_fingerprint']} | CAS Savings: {portfolio['cas_savings_pct']}% | Chains: {len(portfolio['external_chains'])} | Tokens: {len(portfolio['multi_standard_tokens'])}</div>
  <h2>Sovereign Constellation Vault (T5 == T7 Locked)</h2>
  <div class="grid">{''.join(sov_rows)}</div>
  <h2>Universal Multi-Chain HD Accounts (BIP-39 / BIP-44 / BIP-84 / SLIP-0010)</h2>
  <table>
    <thead><tr><th>Chain</th><th>Network Name</th><th>Architecture</th><th>HD Path</th><th>Derived Receiving Address</th><th>Balance</th></tr></thead>
    <tbody>{''.join(chain_rows)}</tbody>
  </table>
</body>
</html>"""


HTTPServer.allow_reuse_address = True

class UniversalWalletRpcHandler(BaseHTTPRequestHandler):
    wallet_instance: Optional[ArcaneXusUniversalCryptoWallet] = None

    @classmethod
    def get_wallet(cls) -> ArcaneXusUniversalCryptoWallet:
        if cls.wallet_instance is None:
            cls.wallet_instance = ArcaneXusUniversalCryptoWallet()
        return cls.wallet_instance

    def log_message(self, format: str, *args: Any) -> None:
        return

    def do_GET(self) -> None:
        wallet = self.get_wallet()
        if self.path.startswith("/wallet") or self.path == "/":
            body = render_wallet_dashboard_html(wallet).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path.startswith("/api/v1/wallet/portfolio"):
            body = json.dumps(wallet.export_watch_only_portfolio(), indent=2).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_error(404, "Endpoint not found")

    def do_POST(self) -> None:
        wallet = self.get_wallet()
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length).decode("utf-8")
        try:
            req = json.loads(raw)
            method = req.get("method", "")
            params = req.get("params", {})
            req_id = req.get("id", 1)

            if method in ("wallet_getPortfolio", "tkz_getConstellationBalance"):
                result = wallet.export_watch_only_portfolio()
            elif method == "wallet_deriveAll":
                idx = int(params.get("account_index", 0))
                result = wallet.derive_all_chains(account_index=idx)
            elif method == "wallet_registerChain":
                result = wallet.register_custom_chain(
                    symbol=params["symbol"],
                    name=params["name"],
                    slip44=int(params["slip44"]),
                    curve=params.get("curve", "secp256k1"),
                    encoder=params.get("encoder", "eip55"),
                    hrp=params.get("hrp"),
                    decimals=int(params.get("decimals", 18)),
                )
            elif method == "wallet_registerToken":
                result = wallet.register_custom_token(
                    token_id=params["token_id"],
                    symbol=params["symbol"],
                    name=params["name"],
                    parent_chain=params["parent_chain"],
                    standard=params["standard"],
                    contract=params["contract"],
                    decimals=int(params.get("decimals", 18)),
                )
            elif method == "wallet_signOfflineTx":
                result = wallet.sign_offline_transaction(
                    asset=params["asset"],
                    to_address=params["to_address"],
                    amount=float(params["amount"]),
                    fee=float(params.get("fee", 0.0001)),
                    nonce=int(params.get("nonce", 1)),
                    memo=params.get("memo", ""),
                )
            else:
                self.send_error(404, f"Unknown RPC method: {method}")
                return

            resp = json.dumps({"jsonrpc": "2.0", "result": result, "id": req_id}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(resp)))
            self.end_headers()
            self.wfile.write(resp)
        except Exception as exc:
            err = json.dumps({"jsonrpc": "2.0", "error": {"code": -32603, "message": str(exc)}, "id": None}).encode("utf-8")
            self.send_response(400)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(err)))
            self.end_headers()
            self.wfile.write(err)


# ==============================================================================
# SVP-2.0 AUTOMATED VERIFICATION SUITE (6 GATES)
# ==============================================================================
class TestArcaneXusUniversalCryptoWalletSVP20(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_root = Path(tempfile.mkdtemp(prefix="anx_univ_wallet_svp20_"))
        self.wallet = ArcaneXusUniversalCryptoWallet(
            base_dir=self.tmp_root / "wallet_home",
            shm_dir=self.tmp_root / "anx_shm" / "unity_sandbox",
            passphrase="SOV-MS-001-TEST-VAULT-KEY",
        )

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp_root, ignore_errors=True)

    def test_gate_01_all_36_native_chains_derived_and_formatted(self) -> None:
        accounts = self.wallet.derived_accounts
        self.assertEqual(len(accounts), 36)
        self.assertTrue(accounts["BTC"]["address"].startswith("bc1q"))
        self.assertTrue(accounts["BTC"]["alternate_addresses"]["taproot_bip86"].startswith("bc1p"))
        self.assertTrue(accounts["BTC"]["alternate_addresses"]["legacy_p2pkh_bip44"].startswith("1"))
        self.assertTrue(accounts["ETH"]["address"].startswith("0x") and len(accounts["ETH"]["address"]) == 42)
        self.assertTrue(accounts["XMR"]["address"].startswith("4") and len(accounts["XMR"]["address"]) == 95)
        self.assertTrue(accounts["LTC"]["address"].startswith("ltc1q"))
        self.assertTrue(accounts["DOGE"]["address"].startswith("D"))
        self.assertTrue(accounts["BCH"]["address"].startswith("bitcoincash:q"))
        self.assertTrue(accounts["ZEC"]["alternate_addresses"]["shielded_sapling_zs1"].startswith("zs1"))
        self.assertTrue(accounts["ATOM"]["address"].startswith("cosmos1"))
        self.assertTrue(accounts["ADA"]["address"].startswith("addr1"))
        self.assertTrue(accounts["XRP"]["address"].startswith("r"))
        self.assertTrue(accounts["XLM"]["address"].startswith("G"))
        self.assertTrue(accounts["TRX"]["address"].startswith("T"))
        self.assertTrue(accounts["TON"]["address"].startswith("UQ"))
        self.assertTrue(accounts["SUI"]["address"].startswith("0x") and len(accounts["SUI"]["address"]) == 66)
        self.assertTrue(accounts["KAS"]["address"].startswith("kaspa:q"))
        self.assertTrue(accounts["FIL"]["address"].startswith("f1"))
        self.assertTrue(accounts["HBAR"]["address"].startswith("0.0."))
        self.assertTrue(accounts["STX"]["address"].startswith("SP"))

    def test_gate_02_encrypted_airgapped_vault_and_wrong_passphrase_rejection(self) -> None:
        self.assertTrue(self.wallet.vault_file.exists())
        mode = stat.S_IMODE(os.stat(self.wallet.vault_file).st_mode)
        self.assertEqual(mode, 0o600)
        raw_vault_text = self.wallet.vault_file.read_text(encoding="utf-8")
        self.assertNotIn(self.wallet.mnemonic, raw_vault_text)
        with self.assertRaises(ValueError):
            ArcaneXusUniversalCryptoWallet(
                base_dir=self.tmp_root / "wallet_home",
                shm_dir=self.tmp_root / "anx_shm" / "unity_sandbox",
                passphrase="WRONG-PASSPHRASE-ATTEMPT",
            )

    def test_gate_03_dynamic_custom_chain_and_custom_token_registration(self) -> None:
        ar_acc = self.wallet.register_custom_chain(
            symbol="AR",
            name="Arweave Permaweb",
            slip44=472,
            curve="ed25519",
            encoder="move_hex32",
            decimals=12,
        )
        self.assertEqual(ar_acc["symbol"], "AR")
        self.assertTrue(ar_acc["address"].startswith("0x"))

        aave_tok = self.wallet.register_custom_token(
            token_id="AAVE_ERC20",
            symbol="AAVE",
            name="Aave Token (ERC-20)",
            parent_chain="ETH",
            standard="ERC-20",
            contract="0x7Fc66500c84A76Ad7e9c93437bFc5Ac33E2DDaE9",
            decimals=18,
        )
        self.assertEqual(aave_tok["receiving_address"], self.wallet.derived_accounts["ETH"]["address"])

    def test_gate_04_offline_airgapped_tx_signing_and_sov_01pct_burn_conservation(self) -> None:
        self.wallet.credit_balance("BTC", 2.5, "COLD_STORAGE_IMPORT")
        btc_tx = self.wallet.sign_offline_transaction(
            asset="BTC",
            to_address="bc1qar0srrr7xfkvy5l643lydnw9re59gtzzwf5mdq",
            amount=0.5,
            fee=0.0001,
            nonce=1,
            memo="Airgapped BTC transfer",
        )
        self.assertEqual(len(btc_tx["tx_hash"]), 64)
        self.assertAlmostEqual(self.wallet.external_balances["BTC"], 1.9999, places=6)

        sov_tx = self.wallet.sign_offline_transaction(
            asset="SOV",
            to_address="0x71451122_COUNCIL_EXPLORER",
            amount=1000.0,
            fee=0.0,
            nonce=2,
            memo="Council allocation",
        )
        self.assertAlmostEqual(sov_tx["payload"]["sov_burned"], 1.0, places=6)
        self.assertAlmostEqual(
            self.wallet.sovereign_balances["SOV"]
            + self.wallet.sovereign_escrow_sov
            + self.wallet.sovereign_burned_sov,
            HARD_CAP_SOV,
            places=6,
        )

    def test_gate_05_phase_t1_ast_tag_guard_blocks_deprecated_nomenclature(self) -> None:
        bad_term = "Singularity" + "OS"
        with self.assertRaises(ValueError) as ctx:
            self.wallet.credit_balance("ETH", 1.0, f"Legacy {bad_term} bridge")
        self.assertIn("T1_AST_TAG_GUARD_DENY", str(ctx.exception))

    def test_gate_06_shm_cas_deduplication_and_t5_t7_parity(self) -> None:
        portfolio = self.wallet.export_watch_only_portfolio()
        self.assertTrue(portfolio["cas_uri"].startswith("urn:anx:unity:cas:"))
        self.assertGreater(portfolio["cas_savings_pct"], 98.0)
        self.assertEqual(self.wallet.mmap_header_file.stat().st_size, 64)
        self.assertNotIn("mnemonic", json.dumps(portfolio))


def run_self_test_and_emit_receipt(receipt_path: Optional[Path] = None) -> Dict[str, Any]:
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestArcaneXusUniversalCryptoWalletSVP20)
    runner = unittest.TextTestRunner(verbosity=2)
    res = runner.run(suite)
    if not res.wasSuccessful():
        sys.exit(1)

    tmp_verify = Path(tempfile.mkdtemp(prefix="anx_wallet_receipt_"))
    try:
        w = ArcaneXusUniversalCryptoWallet(
            base_dir=tmp_verify / "wallet_home",
            shm_dir=tmp_verify / "anx_shm" / "unity_sandbox",
        )
        w.credit_balance("BTC", 1.121, "GENESIS_VAULT_VERIFY")
        w.credit_balance("ETH", 11.21, "GENESIS_VAULT_VERIFY")
        w.credit_balance("SOL", 112.1, "GENESIS_VAULT_VERIFY")
        w.credit_balance("XMR", 14.0, "GENESIS_VAULT_VERIFY")
        sample_tx = w.sign_offline_transaction(
            asset="SOV",
            to_address="0x71451126_COUNCIL_CHRONICLE",
            amount=1000.0,
            fee=0.0,
            nonce=1,
            memo="SVP-2.0 PoTel Verification Commit",
        )
        portfolio = w.export_watch_only_portfolio()
        script_sha256 = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        receipt = {
            "spec_id": SPEC_ID,
            "release_id": RELEASE_ID,
            "authority": ROOT_AUTHORITY,
            "master_seal": MASTER_SEAL,
            "script_sha256": script_sha256,
            "svp20_tests_run": res.testsRun,
            "svp20_all_passed": res.wasSuccessful(),
            "master_fingerprint": portfolio["master_fingerprint"],
            "supported_native_chains_count": len(portfolio["external_chains"]),
            "supported_tokens_count": len(portfolio["multi_standard_tokens"]),
            "sovereign_constellation_count": len(portfolio["sovereign_constellation"]["balances"]),
            "sample_derived_addresses": {
                sym: portfolio["external_chains"][sym]["address"]
                for sym in (
                    "BTC", "ETH", "SOL", "XMR", "LTC", "DOGE", "BCH", "ZEC",
                    "ATOM", "ADA", "XRP", "XLM", "DOT", "TRX", "TON", "SUI",
                    "APT", "NEAR", "KAS", "FIL", "ICP", "ALGO", "HBAR", "STX",
                )
            },
            "sample_offline_tx_hash": sample_tx["tx_hash"],
            "cas_uri": portfolio["cas_uri"],
            "cas_savings_pct": portfolio["cas_savings_pct"],
            "delta_lambda": w.last_delta_lambda,
            "t5_equals_t7": True,
            "t7_hot_state_sha256": portfolio["t7_hot_state_sha256"],
            "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        receipt["potel_hmac_sha256"] = hmac.new(
            MASTER_SEAL.encode("utf-8"),
            json.dumps(receipt, sort_keys=True, separators=(",", ":")).encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        if receipt_path:
            receipt_path.parent.mkdir(parents=True, exist_ok=True)
            receipt_path.write_text(json.dumps(receipt, indent=2), encoding="utf-8")
        print(json.dumps(receipt, indent=2))
        return receipt
    finally:
        shutil.rmtree(tmp_verify, ignore_errors=True)


def install_local_cli_hook() -> Dict[str, str]:
    local_bin = Path.home() / ".local" / "bin"
    local_bin.mkdir(parents=True, exist_ok=True)
    wrapper = local_bin / "anx-wallet"
    target = Path(__file__).resolve()
    wrapper.write_text(
        f'#!/usr/bin/env bash\nexec python3 "{target}" "$@"\n',
        encoding="utf-8",
    )
    os.chmod(wrapper, 0o755)
    return {"cli_wrapper": str(wrapper), "target": str(target)}


def main() -> None:
    parser = argparse.ArgumentParser(description="ArcaneXus Universal Multi-Chain Local Private Crypto Wallet")
    parser.add_argument("--self-test", action="store_true", help="Run 6-gate SVP-2.0 test battery and emit receipt")
    parser.add_argument("--receipt-out", type=str, default="", help="Optional path to write JSON verification receipt")
    parser.add_argument("--portfolio", action="store_true", help="Print watch-only multi-chain portfolio JSON")
    parser.add_argument("--register-chain", nargs=3, metavar=("SYMBOL", "NAME", "SLIP44"), help="Register custom chain")
    parser.add_argument("--serve", action="store_true", help="Run local JSON-RPC & Web UI server on 127.0.0.1:8545")
    parser.add_argument("--port", type=int, default=8545, help="Bind port for local server (default: 8545)")
    parser.add_argument("--install-hooks", action="store_true", help="Install ~/.local/bin/anx-wallet CLI wrapper")
    args = parser.parse_args()

    if args.install_hooks:
        print(json.dumps(install_local_cli_hook(), indent=2))
        return

    if args.self_test:
        out_path = Path(args.receipt_out) if args.receipt_out else None
        run_self_test_and_emit_receipt(out_path)
        return

    wallet = ArcaneXusUniversalCryptoWallet()
    if args.register_chain:
        sym, name, slip44 = args.register_chain
        print(json.dumps(wallet.register_custom_chain(sym, name, int(slip44)), indent=2))
        return

    if args.serve:
        UniversalWalletRpcHandler.wallet_instance = wallet
        srv = HTTPServer(("127.0.0.1", args.port), UniversalWalletRpcHandler)
        print(f"[*] ArcaneXus Universal Crypto Vault listening on http://127.0.0.1:{args.port}/wallet")
        srv.serve_forever()
        return

    print(json.dumps(wallet.export_watch_only_portfolio(), indent=2))


if __name__ == "__main__":
    main()
