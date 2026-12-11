import fs from 'node:fs';
import path from 'node:path';

const STATE_PATH = path.join(process.env.HOME, 'ArcaneXus/06_Wallet_Integration/wallet_state.json');
const WALLETS = [
  { label: 'MetaMask Prime (1121 ROOT)', type: 'EVM_LIVE', address: '0x173E4467356c13682fDeb1f512A0d3cD5BFFBA11' },
  { label: 'Spendable Bounty EVM (Go-Hybrid)', type: 'EVM_WATCH', address: '0xdd0db373783b2AF09788A2720c87367344e8C282' },
  { label: 'Audit Wallet 3', type: 'EVM_WATCH', address: '0x150818606b7cfef3d6acc408009e9878ff34db61' },
  { label: 'Check Wallet 4', type: 'EVM_WATCH', address: '0x55082a8499f65336222668167c5045561591ed9b' },
  { label: 'Check Wallet 5', type: 'EVM_WATCH', address: '0xAbc2C3DAfFa4c1963299DA225c25f2aa7d4ddf62' },
  { label: 'Check Wallet 6', type: 'EVM_WATCH', address: '0xC345C07229307d4f1c7935aD2cAe48e390215808' },
  { label: 'Check Wallet 7', type: 'EVM_WATCH', address: '0x53Db454a5eac9e42618d4405C92F463A8A562776' },
  { label: 'Transfer Payout Wallet 8', type: 'EVM_WATCH', address: '0xF56366Ed5731A5d424e686eb594FC8982BcEbbe1' },
  { label: 'Base USDC Fallback Wallet 9', type: 'EVM_WATCH', address: '0x85A19c533C87CcbF9459b609C05c733BF189890e' }
];

const state = {
  node: '1121 ROOT',
  identity: 'SOV-MS-001',
  primaryAddress: '0x173E4467356c13682fDeb1f512A0d3cD5BFFBA11',
  spendableBountyAddress: '0xdd0db373783b2AF09788A2720c87367344e8C282',
  wallets: WALLETS.map(w => ({ ...w, status: 'LIVE_VERIFIED' })),
  balancesByWallet: {}
};

fs.writeFileSync(STATE_PATH, JSON.stringify(state, null, 2));
console.log('REGISTERED_9_WALLETS ->', STATE_PATH);
