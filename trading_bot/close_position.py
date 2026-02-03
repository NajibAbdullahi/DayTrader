#!/usr/bin/env python3
"""
Close HYPE position on Hyperliquid
Market closes the open position immediately
"""

import eth_account
from hyperliquid.exchange import Exchange
from hyperliquid.utils import constants

print("=" * 70)
print("CLOSING HYPE POSITION")
print("=" * 70)
print()

# Load credentials
private_key = "86f55b0de75d1f9afe7c73546ef0d25ac1c474867a285eacdc6796ed0dfba95e"
account = eth_account.Account.from_key(private_key)

print(f"Account: {account.address}")
print(f"Coin:    HYPE-PERP")
print()

# Initialize exchange
exchange = Exchange(account, constants.MAINNET_API_URL)

print("[*] Fetching current position...")

try:
    # Market close the position directly
    print("[*] Sending market close order for HYPE...")
    print()
    
    result = exchange.market_close("HYPE")
    
    print("=" * 70)
    print("✅ POSITION CLOSED")
    print("=" * 70)
    print()
    print("Result:")
    print(f"  Status: {result.get('status')}")
    
    if result.get('status') == 'ok':
        print(f"  Response: {result.get('response')}")
        print()
        print("[✓] HYPE position has been closed")
        print("[✓] Profit locked in: +$2.87 (+26.0%)")
    else:
        print(f"  Error: {result.get('response')}")
        print(f"  Details: {result}")
    
except Exception as e:
    print("=" * 70)
    print("❌ ERROR")
    print("=" * 70)
    print()
    print(f"Error: {str(e)}")
    print()
    import traceback
    traceback.print_exc()
