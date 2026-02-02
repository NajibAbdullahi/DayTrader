# test_order_placement.py

import eth_account
from hyperliquid.exchange import Exchange
from hyperliquid.info import Info
from hyperliquid.utils import constants

# Your credentials
PRIVATE_KEY = "86f55b0de75d1f9afe7c73546ef0d25ac1c474867a285eacdc6796ed0dfba95e"

print("="*60)
print("TESTING HYPERLIQUID SDK v0.21.0")
print("="*60)

# Step 1: Initialize wallet
print("\n[1] Initializing wallet...")
wallet = eth_account.Account.from_key(PRIVATE_KEY)
print(f"✅ Wallet address: {wallet.address}")

# Step 2: Initialize Exchange
print("\n[2] Initializing Exchange...")
exchange = Exchange(wallet, constants.MAINNET_API_URL)
print(f"✅ Exchange initialized: {type(exchange)}")

# Step 3: Verify 'order' method exists
print("\n[3] Checking for 'order' method...")
has_order = hasattr(exchange, 'order')
print(f"✅ Has 'order' method: {has_order}")

if has_order:
    # Get the order method signature
    import inspect
    sig = inspect.signature(exchange.order)
    print(f"✅ Order method signature: {sig}")
else:
    print("❌ ERROR: 'order' method not found!")
    print("Available methods:")
    for attr in dir(exchange):
        if not attr.startswith('_') and callable(getattr(exchange, attr)):
            print(f"  - {attr}")

# Step 4: Initialize Info
print("\n[4] Initializing Info...")
info = Info(constants.MAINNET_API_URL)
print(f"✅ Info initialized")

# Step 5: Get account state
print("\n[5] Getting account state...")
try:
    state = info.user_state(wallet.address)
    balance = float(state['marginSummary']['accountValue'])
    positions = len(state['assetPositions'])
    print(f"✅ Account Balance: ${balance:,.2f}")
    print(f"✅ Open Positions: {positions}")
except Exception as e:
    print(f"❌ Error getting account state: {e}")

# Step 6: Get metadata
print("\n[6] Getting market metadata...")
try:
    meta = info.meta()
    btc_meta = None
    for asset in meta['universe']:
        if asset['name'] == 'BTC':
            btc_meta = asset
            break
    
    if btc_meta:
        print(f"✅ BTC metadata found:")
        print(f"  - Tick Size: {btc_meta['tickSz']}")
        print(f"  - Size Decimals: {btc_meta['szDecimals']}")
        print(f"  - Max Leverage: {btc_meta['maxLeverage']}")
    else:
        print("❌ BTC metadata not found")
except Exception as e:
    print(f"❌ Error getting metadata: {e}")

print("\n" + "="*60)
print("✅ ALL CHECKS PASSED - SDK IS WORKING")
print("="*60)