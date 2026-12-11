import fs from 'node:fs';
import path from 'node:path';
import { execFile } from 'node:child_process';
import { createEVMClient } from '@metamask/connect-evm';

const STATE_PATH = path.join(process.env.HOME, 'ArcaneXus/06_Wallet_Integration/wallet_state.json');
const cmd = process.argv[2] || 'status';

const CHAINS = {
  '0x1': { name: 'Ethereum Mainnet', symbol: 'ETH', rpc: 'https://ethereum-rpc.publicnode.com', explorer: 'https://etherscan.io', tokens: [{ symbol: 'USDC', address: '0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48', decimals: 6 }, { symbol: 'USDT', address: '0xdAC17F958D2ee523a2206206994597C13D831ec7', decimals: 6 }] },
  '0x89': { name: 'Polygon Mainnet', symbol: 'POL', rpc: 'https://polygon-bor-rpc.publicnode.com', explorer: 'https://polygonscan.com', tokens: [{ symbol: 'USDC', address: '0x3c499c542cEF5E3811e1192ce70d8cC03d5c3359', decimals: 6 }, { symbol: 'USDT', address: '0xc2132D05D31c914a87C6611C10748AEb04B58e8F', decimals: 6 }] },
  '0x2105': { name: 'Base', symbol: 'ETH', rpc: 'https://base-rpc.publicnode.com', explorer: 'https://basescan.org', tokens: [{ symbol: 'USDC', address: '0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913', decimals: 6 }] },
  '0xa4b1': { name: 'Arbitrum One', symbol: 'ETH', rpc: 'https://arbitrum-one-rpc.publicnode.com', explorer: 'https://arbiscan.io', tokens: [{ symbol: 'USDC', address: '0xaf88d065e77c8cC2239327C5EDb3A432268e5831', decimals: 6 }] }
};

const openMM = () => execFile('am', ['start', '-n', 'io.metamask/.MainActivity'], () => {});
const readState = () => JSON.parse(fs.readFileSync(STATE_PATH, 'utf8'));
const fmt = (raw, dec) => `${raw / 10n ** BigInt(dec)}.${(raw % 10n ** BigInt(dec)).toString().padStart(dec, '0').slice(0, 6)}`;

async function rpc(url, method, params) {
  const r = await fetch(url, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ jsonrpc: '2.0', id: 1, method, params }) });
  const j = await r.json();
  if (j.error) throw new Error(j.error.message);
  return j.result;
}

async function loadBalances() {
  const s = readState();
  s.balances = {};
  for (const [id, c] of Object.entries(CHAINS)) {
    const wei = BigInt(await rpc(c.rpc, 'eth_getBalance', [s.address, 'latest']));
    const tokens = {};
    for (const t of c.tokens) {
      const hex = await rpc(c.rpc, 'eth_call', [{ to: t.address, data: '0x70a08231' + s.address.slice(2).padStart(64, '0') }, 'latest']);
      tokens[t.symbol] = fmt(BigInt(hex === '0x' ? '0x0' : hex), t.decimals);
    }
    s.balances[id] = { name: c.name, native: `${fmt(wei, 18)} ${c.symbol}`, tokens };
    console.log(`[${id}] ${c.name}: ${s.balances[id].native} | ${Object.entries(tokens).map(([k, v]) => `${v} ${k}`).join(' | ')}`);
  }
  s.lastBalanceSync = new Date().toISOString();
  fs.writeFileSync(STATE_PATH, JSON.stringify(s, null, 2));
}

if (cmd === 'status') console.log(JSON.stringify(readState(), null, 2));
else if (cmd === 'load' || cmd === 'balance') await loadBalances();
else if (cmd === 'push') {
  await loadBalances();
  const id = process.argv[3] || '0x89';
  const c = CHAINS[id];
  const client = await createEVMClient({ dapp: { name: 'ArcaneXus', url: 'https://arcanexus.local' }, api: { supportedNetworks: Object.fromEntries(Object.entries(CHAINS).map(([k, v]) => [k, v.rpc])) } });
  const { accounts } = await client.connect({ chainIds: ['0x1'] });
  const p = client.getProvider();
  if (id !== '0x1') {
    openMM();
    await p.request({ method: 'wallet_addEthereumChain', params: [{ chainId: id, chainName: c.name, nativeCurrency: { name: c.symbol, symbol: c.symbol, decimals: 18 }, rpcUrls: [c.rpc], blockExplorerUrls: [c.explorer] }] });
    openMM();
    await p.request({ method: 'wallet_switchEthereumChain', params: [{ chainId: id }] });
  }
  const toks = process.argv[4] ? [{ address: process.argv[4], symbol: process.argv[5] || 'TKZ', decimals: Number(process.argv[6] || 18) }] : c.tokens;
  for (const t of toks) {
    try {
      openMM();
      await p.request({ method: 'wallet_watchAsset', params: { type: 'ERC20', options: t } });
      console.log(`ADDED_ASSET: ${t.symbol} on ${id}`);
    } catch (e) {
      console.warn(`SKIP_ASSET ${t.symbol}: ${e.message}`);
    }
  }
  console.log('PUSH_COMPLETE:', accounts[0]);
  process.exit(0);
}
