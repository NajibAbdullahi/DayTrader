#!/usr/bin/env python3
"""Direct Hyperliquid connection test without bot modules."""

import asyncio
import sys

async def test():
    try:
        # Import CCXT directly
        import ccxt.async_support as ccxt_async
        
        print("=" * 70)
        print("HYPERLIQUID CONNECTION TEST")
        print("=" * 70)
        
        # Hardcoded credentials from config
        api_key = "0x3478a2B34c8207a85FCf8B9C0ECC8BB0E1df06e0"
        api_secret = "86f55b0de75d1f9afe7c73546ef0d25ac1c474867a285eacdc6796ed0dfba95e"
        
        print(f"\nInitializing Hyperliquid exchange...")
        print(f"Wallet Address: {api_key}")
        
        exchange = ccxt_async.hyperliquid({
            'apiKey': api_key,
            'secret': api_secret,
            'enableRateLimit': True,
            'timeout': 30000,
        })
        
        print("✓ Exchange object created")
        print(f"\nAttempting to fetch account balance...")
        
        # Fetch balance with wallet address parameter
        balance = await exchange.fetch_balance({'user': api_key})
        
        print("\n✅ SUCCESS - Connected to Hyperliquid!")
        print("\n" + "=" * 70)
        print("ACCOUNT BALANCE")
        print("=" * 70)
        
        if balance:
            print(f"\n✓ Balance fetched successfully")
            
            # Show summary
            total = balance.get('total', {})
            print(f"\nTotal Holdings:")
            if total:
                for asset, amount in sorted(total.items()):
                    if amount and amount > 0:
                        print(f"  {asset:10s}: {amount:20.8f}")
            else:
                print("  No holdings found")
            
            # Show free/available
            free = balance.get('free', {})
            if any(v > 0 for v in free.values()):
                print(f"\nAvailable for Trading:")
                for asset, amount in sorted(free.items()):
                    if amount and amount > 0:
                        print(f"  {asset:10s}: {amount:20.8f}")
        
        await exchange.close()
        return True
        
    except Exception as e:
        print(f"\n❌ ERROR: {type(e).__name__}")
        print(f"\nMessage: {e}")
        
        error_str = str(e).lower()
        if "dns" in error_str or "cannot connect" in error_str or "connection" in error_str:
            print("\n⚠️  CONNECTION ERROR")
            print("   - No internet connection available")
            print("   - Cannot reach Hyperliquid API")
        elif "key" in error_str or "auth" in error_str or "signature" in error_str:
            print("\n⚠️  AUTHENTICATION ERROR")
            print("   - Invalid API credentials")
            print("   - Check api_key and api_secret in config")
        else:
            print("\n⚠️  UNKNOWN ERROR")
            import traceback
            traceback.print_exc()
        
        return False

if __name__ == "__main__":
    result = asyncio.run(test())
    sys.exit(0 if result else 1)
