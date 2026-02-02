#!/usr/bin/env python3
"""Test Hyperliquid connection and fetch account balance."""

import asyncio
import yaml
import ccxt.async_support as ccxt_async
from pathlib import Path
import logging

# Disable all logging
logging.disable(logging.CRITICAL)

async def test_hyperliquid_connection():
    """Test Hyperliquid connection and fetch balance."""
    
    print("=" * 70)
    print("HYPERLIQUID CONNECTION TEST")
    print("=" * 70)
    
    try:
        # Load config
        config_path = Path("config.yaml")
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        hl_config = config['exchanges']['hyperliquid']
        
        print(f"\n✓ Config loaded")
        print(f"  - Enabled: {hl_config.get('enabled', False)}")
        print(f"  - API Key (wallet): {hl_config.get('api_key', 'NOT SET')}")
        
        # Initialize CCXT Hyperliquid exchange
        print("\n📡 Initializing Hyperliquid connection...")
        
        exchange = ccxt_async.hyperliquid({
            'apiKey': hl_config.get('api_key', ''),
            'secret': hl_config.get('api_secret', ''),
            'enableRateLimit': True,
            'timeout': 30000,
        })
        
        print("✓ Exchange object created")
        
        # Try to fetch balance
        print("\n💰 Fetching account balance...")
        
        wallet_address = hl_config.get('api_key', '').strip()
        balance = await exchange.fetch_balance({'user': wallet_address})
        
        print("\n✅ SUCCESS - Connected to Hyperliquid!")
        print("\n" + "=" * 70)
        print("ACCOUNT BALANCE")
        print("=" * 70)
        
        # Pretty print balance
        if balance:
            print(f"\nTotal Assets:")
            if 'total' in balance:
                for asset, amount in balance['total'].items():
                    if amount and amount > 0:
                        print(f"  {asset}: {amount}")
            
            print(f"\nFree Assets:")
            if 'free' in balance:
                for asset, amount in balance['free'].items():
                    if amount and amount > 0:
                        print(f"  {asset}: {amount}")
            
            print(f"\nUsed Assets:")
            if 'used' in balance:
                for asset, amount in balance['used'].items():
                    if amount and amount > 0:
                        print(f"  {asset}: {amount}")
            
            print(f"\nFull Balance Response:")
            import json
            print(json.dumps(balance, indent=2, default=str))
        else:
            print("❌ Empty balance response")
        
        # Close exchange
        await exchange.close()
        print("\n✓ Connection closed")
        
        return True
        
    except ConnectionError as e:
        print(f"\n❌ CONNECTION ERROR:")
        print(f"   {type(e).__name__}: {e}")
        print("\n   Possible causes:")
        print("   - No internet connection")
        print("   - DNS resolution failed")
        print("   - Hyperliquid API is down")
        return False
        
    except Exception as e:
        print(f"\n❌ ERROR:")
        print(f"   {type(e).__name__}: {e}")
        import traceback
        print("\n   Full traceback:")
        traceback.print_exc()
        return False

if __name__ == "__main__":
    result = asyncio.run(test_hyperliquid_connection())
    exit(0 if result else 1)
