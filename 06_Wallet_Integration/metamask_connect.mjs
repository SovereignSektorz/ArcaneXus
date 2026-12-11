import { createEVMClient } from '@metamask/connect-evm';

const client = await createEVMClient({
  dapp: {
    name: 'ArcaneXus',
    url: 'https://arcanexus.local'
  },
  api: {
    supportedNetworks: {
      '0x1': 'https://ethereum-rpc.publicnode.com'
    }
  }
});

try {
  console.log('[1/2] Launching MetaMask Android handshake...');
  const { accounts, chainId } = await client.connect({
    chainIds: ['0x1']
  });
  console.log('\nARCANEXUS WALLET CONNECTED');
  console.log('Address:', accounts[0]);
  console.log('Chain:', chainId);
  const provider = client.getProvider();
  const balance = await provider.request({
    method: 'eth_getBalance',
    params: [accounts[0], 'latest']
  });
  console.log('Balance (wei):', balance);
  process.exit(0);
} catch (error) {
  console.error('Connection failed:', error.message || error);
  process.exit(1);
}
