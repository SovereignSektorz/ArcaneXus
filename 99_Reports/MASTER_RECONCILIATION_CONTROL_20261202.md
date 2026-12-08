# ArcaneXus Master Reconciliation Control
Audit date: 2026-12-02
Status: IN_PROGRESS — source recovery, not a completed wallet or asset audit.
Mode: read-only evidence reconciliation. No original wallet, ledger, or project data modified.

## Scope lock
The user requires a whole-estate reconciliation, not an XCover-only install test. Preserve original names, files, ledgers, repositories, and history. Never reset, clean, overwrite, or rebuild source material. Distinguish LIVE_VERIFIED, IMPLEMENTED, TESTED, HISTORICAL, PROPOSED, and UNKNOWN. Never claim a payment or balance without external evidence.

## Wallet count reconciliation
- User-stated target: 31 different wallets. No complete 31-wallet address list has yet been recovered.
- Oct 30 consolidation receipt: ML-2026-10-30-048 claims crypto_vault_accounts=55. This is a receipt claim, not a verified enumeration.
- Oct 28 universal wallet receipt: 36 supported native chain families; 8 sovereign constellation assets; 24 sample-derived public addresses in the receipt. These are not 31 wallets and are not proof of ownership or current balances.
- The 8 sovereign assets are SOV, TKZ, PRYS, KGAS, KGOV, KSTABLE, AGNL, DMNK.
- Drive backup ArcaneXus_Sovereign_Backups/latest/accounts.json contains four identity/profile records, not a wallet-address registry.
- The Nov 24 secret_count=53 is a count of protected wallet/key files from a prior inventory; no evidence establishes that these are 53 wallets.
- A separate prior record of 31 unique contributions exists; do not conflate that with the user's 31-wallet target.

## Primary wallet source artifacts
- Drive wallet implementation: ArcaneXus/source/anx_universal_crypto_wallet.py (73,000+ bytes; file ID 1YFPiEC4skqO4gO4iywaJErZZLIsx3--D).
- Drive wallet receipt: ArcaneXus/logs/anx_universal_crypto_wallet_receipt.json, release ML-2026-10-28-036 / CR-036.
- Drive wallet HUD audit receipt: ArcaneXus/logs/anx_prime_omega_wallet_hud_audit_receipt.json.
- Drive consolidation receipt: ArcaneXus/logs/anx_master_consolidation_v1.3_receipt.json.
- Drive backup account file: ArcaneXus_Sovereign_Backups/latest/accounts.json.
- Drive backup ledger: ArcaneXus_Sovereign_Backups/latest/infinity_vault_ledger.jsonl (411 lines inspected; it is an ArcaneXus event ledger, not a wallet manifest).
- XCover scripts ~/ArcaneXus/audit_wallets.py and ~/ArcaneXus/bin/anx_check_all_wallets.sh cover only small, overlapping hardcoded subsets. They are not the 31-wallet registry.

## Critical recovery location
The Oct 29 pipeline receipt records the old Dell wallet export at:
/home/michael_sandford/.arcanexus/universal_wallet/vault/spendable_keys_export.json
It also records the old Dell root:
/home/michael_sandford/ArcaneXus
The old Dell device VoidSpace is currently offline. The path is not present on the connected XCover or current Betta-Fish-44 WSL host.
The universal wallet source code separately defines its local encrypted vault as:
~/.arcanexus/universal_wallet/vault/arcane_private_vault.enc
and its cold ledger as:
~/.arcanexus/universal_wallet/ledger/universal_wallet_ledger.jsonl
These are distinct from spendable_keys_export.json.

## Backup behavior
XCover script ~/ArcaneXus/bin/anx_rclone_vault_sync.sh explicitly excludes spendable_keys_export.json, *.key, and *.pem. Therefore absence from the Drive snapshot is expected and is not proof that the original export never existed. Do not upload private-key material to Drive or chat.

## Current host findings
- XCover Termux is connected; ~/.arcanexus currently contains only its XCover SSH keypair, not the universal wallet vault.
- Current WSL host Betta-Fish-44 is connected. It is not the old Dell VoidSpace.
- XCover Drive OAuth remote gdrive: is active.
- Drive backup accounts.json is four identity profiles, not wallet records.
- Drive wallet source supports 36 chain families and 8 constellation assets. Its receipt's 24 sample addresses are samples only until matched to the user's actual vault export.
- XCover anx_check_all_wallets.sh contains 5 EVM + 2 RustChain addresses; audit_wallets.py contains 3 EVM + 2 RustChain addresses. These sets overlap and are not the requested inventory.
- No live wallet balances are asserted by this report.

## Next execution sequence
1. Recover the original Dell wallet export and encrypted vault/ledger from VoidSpace or the original cold-storage medium. Preserve originals; inspect only public metadata and address fields.
2. Generate a watch-only manifest of all unique public addresses, with wallet ID, chain/network, derivation/account index, source file, and ownership-confidence status. Count unique wallets separately from chain addresses and alternate address formats.
3. Reconcile the resulting inventory against the 31 user-stated wallets, the 55-account consolidation claim, the 36-chain engine, and the 8-asset constellation. Explain every difference; do not force counts to match.
4. Query live balances and transaction histories for every verified public address, including native assets and token contracts. Record provider, block height, timestamp, raw units, USD pricing source, and failures.
5. Reconcile GitHub work across both identities and all repositories, Gmail/payment evidence, receivables, proposals, physical assets, and IP valuations against the same master ledger.
6. Publish a single evidence-backed master report and update the Obsidian vault index. No transfer, signing, spending, key export, or cloud upload without explicit authorization.

## Governance
Private keys, seed phrases, recovery phrases, passphrases, encrypted vault contents, and signing material must never be printed, copied into chat, or uploaded to cloud. Do not use the hardcoded source-code test passphrase as proof of wallet ownership or as a production secret. Read-only public-address inventory only.

End state: wallet inventory NOT RECOVERED; 31-wallet target NOT VERIFIED; 55-account claim NOT VERIFIED; current balances UNKNOWN; whole-estate reconciliation IN_PROGRESS.
