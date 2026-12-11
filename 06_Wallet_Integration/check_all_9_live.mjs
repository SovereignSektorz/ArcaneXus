import fs from 'node:fs';
import path from 'node:path';

const STATE_PATH = path.join(process.env.HOME, 'ArcaneXus/06_Wallet_Integration/wallet_state.json');

const WALLETS = [
  { label: '1. MetaMask Prime (1121 ROOT)', address: '0x173E4467356c13682fDeb1f512A0d3cD5BFFBA11' },
  { label: '2. Spendable Bounty EVM (Go-Hybrid)', address: '0xdd0db373783b2AF09788A2720c87367344e8C282' },
  { label: '3. Audit Wallet 3', address: '0x150818606b7cfef3d6acc408009e9878ff34db61' },
  { label: '4. Check Wallet 4', address: '0x55082a8499f65336222668167c5045561591ed9b' },
  { label: '5. Check Wallet 5', address: '0xAbc2C3DAfFa4c1963299DA225c25f2aa7d4ddf62' },
  { label: '6. Check Wallet 6', address: '0xC345C07229307d4f1c7935aD2cAe48e390215808' },
  { label: '7. Check Wallet 7', address: '0x53Db454a5eac9e42618d4405C92F463A8A562776' },
  { label: '8. Transfer Payout Wallet 8', address: '0xF56366Ed5731A5d424e686eb594FC8982BcEbbe1' },
  { label: '9. Base USDC Fallback Wallet 9', address: '0x85A19c533C87CcbF9459b609C05c733BF189890e' }
];

const CHAINS = {
  '0x1': {
    name: 'Ethereum',
    symbol: 'ETH',
    rpc: 'https://ethereum-rpc.publicnode.com',
    tokens: [
      { symbol: 'USDC', address: '0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48', decimals: 6 },
      { symbol: 'USDT', address: '0xdAC17F958D2ee523a2206206994597C13D831ec7', decimals: 6 },
      { symbol: 'DAI',  address: '0x6B175474E89094C44Da98b954EedeAC495271d0F', decimals: 18 },
      { symbol: 'WETH', address: '0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2', decimals: 18 }
    ]
  },
  '0x89': {
    name: 'Polygon',
    symbol: 'POL',
    rpc: 'https://polygon-bor-rpc.publicnode.com',
    tokens: [
      { symbol: 'USDC',   address: '0x3c499c542cEF5E3811e1192ce70d8cC03d5c3359', decimals: 6 },
      { symbol: 'USDC.e', address: '0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174', decimals: 6 },
      { symbol: 'USDT',   address: '0xc2132D05D31c914a87C6611C10748AEb04B58e8F', decimals: 6 },
      { symbol: 'WPOL',   address: '0x0d500B1d8E8eF31E21C99d1Db9A6444d3ADf1270', decimals: 18 }
    ]
  },
  '0x2105': {
    name: 'Base',
    symbol: 'ETH',
    rpc: 'https://base-rpc.publicnode.com',
    tokens: [
      { symbol: 'USDC',  address: '0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913', decimals: 6 },
      { symbol: 'USDbC', address: '0xd9aAEc86B65D86f6A7B5B1b0c42FFA531710b6CA', decimals: 6 },
      { symbol: 'WETH',  address: '0x4200000000000000000000000000000000000006', decimals: 18 }
    ]
  },
  '0xa4b1': {
    name: 'Arbitrum',
    symbol: 'ETH',
    rpc: 'https://arbitrum-one-rpc.publicnode.com',
    tokens: [
      { symbol: 'USDC', address: '0xaf88d065e77c8cC2239327C5EDb3A432268e5831', decimals: 6 },
      { symbol: 'USDT', address: '0xFd086bC7CD5C481DCC9C85ebE478A1C0b69FCbb9', decimals: 6 }
    ]
  }
};

const fmt = (raw, dec) => `${raw / 10n ** BigInt(dec)}.${(raw % 10n ** BigInt(dec)).toString().padStart(dec, '0').slice(0, 6)}`;

async function rpc(url, method, params) {
  const r = await fetch(url, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ jsonrpc: '2.0', id: 1, method, params })
  });
  const j = await r.json();
  if (j.error) throw new Error(j.error.message);
  return j.result || '0x0';
}

const results = {};
const nonZero = [];

for (const w of WALLETS) {
  console.log(`\n=== ${w.label}: ${w.address} ===`);
  results[w.address] = { label: w.label, chains: {} };
  for (const [id, c] of Object.entries(CHAINS)) {
    try {
      const wei = BigInt(await rpc(c.rpc, 'eth_getBalance', [w.address, 'latest']));
      const nativeFmt = fmt(wei, 18);
      if (wei > 0n) nonZero.push(`${w.label} | ${c.name}: ${nativeFmt} ${c.symbol}`);

      const tokMap = {};
      const parts = [`${nativeFmt} ${c.symbol}`];
      for (const t of c.tokens) {
        const hex = await rpc(c.rpc, 'eth_call', [{ to: t.address, data: '0x70a08231' + w.address.slice(2).toLowerCase().padStart(64, '0') }, 'latest']);
        const raw = BigInt(hex === '0x' ? '0x0' : hex);
        const f = fmt(raw, t.decimals);
        tokMap[t.symbol] = f;
        parts.push(`${f} ${t.symbol}`);
        if (raw > 0n) nonZero.push(`${w.label} | ${c.name}: ${f} ${t.symbol}`);
      }
      results[w.address].chains[id] = { chain: c.name, native: `${nativeFmt} ${c.symbol}`, tokens: tokMap };
      console.log(`  [${id}] ${c.name}: ${parts.join(' | ')}`);
    } catch (e) {
      console.log(`  [${id}] ${c.name}: RPC_ERROR (${e.message})`);
    }
  }
}

console.log('\n=== NON-ZERO BALANCES SUMMARY ===');
console.log(nonZero.length ? nonZero.join('\n') : 'ALL 9 EVM WALLETS = 0.000000 ACROSS ETH, POLYGON, BASE, ARBITRUM');

fs.writeFileSync(STATE_PATH, JSON.stringify({
  node: '1121 ROOT',
  identity: 'SOV-MS-001',
  primaryAddress: '0x173E4467356c13682fDeb1f512A0d3cD5BFFBA11',
  spendableBountyAddress: '0xdd0db373783b2AF09788A2720c87367344e8C282',
  lastFullScan: new Date().toISOString(),
  nonZero,
  wallets: WALLETS,
  balancesByWallet: results
}, null, 2));
