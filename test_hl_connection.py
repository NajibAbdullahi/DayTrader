#!/usr/bin/env python3
"""Test Hyperliquid real connection and data fetching."""

import asyncio
import yaml
from pathlib import Path

async def test_hyperliquid():
    """Test real Hyperliquid connection."""
    
    print("\n" + "=" * 70)
    print("HYPERLIQUID REAL CONNECTION TEST")
    print("=" * 70)
    
    try:
        # Load config
        config_path = Path("config.yaml")
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        hl_config = config['exchanges']['hyperliquid']
        
        if not hl_config.get('enabled', False):
            print("\n⚠️  Hyperliquid is DISABLED in config")
            print("   Set 'enabled: true' to enable connection")
            return False
        
        print(f"\n✓ Hyperliquid is ENABLED")
        print(f"  Wallet Address: {hl_config.get('api_key', 'NOT SET')}")
        
        # Import CCXT
        import ccxt.async_support as ccxt_async
        
        # Initialize exchange
        print("\n📡 Connecting to Hyperliquid mainnet...")
        
        exchange = ccxt_async.hyperliquid({
            'apiKey': hl_config.get('api_key', ''),
            'secret': hl_config.get('api_secret', ''),
            'enableRateLimit': True,
            'timeout': 30000,
        })
        
        # Get wallet address
        wallet_address = hl_config.get('api_key', '').strip()
        
        # Fetch balance
        print(f"📊 Fetching account balance for {wallet_address}...")
        balance = await exchange.fetch_balance({'user': wallet_address})
        
        print("\n✅ SUCCESSFULLY CONNECTED TO HYPERLIQUID!")
        print("\n" + "=" * 70)
        print("ACCOUNT INFORMATION")
        print("=" * 70)
        
        # Display balance
        if balance:
            total = balance.get('total', {})
            free = balance.get('free', {})
            
            print(f"\n💰 TOTAL ASSETS:")
            if total:
                for asset in sorted(total.keys()):
                    amount = total[asset]
                    if amount and amount > 0:
                        print(f"   {asset:10s}: {amount:20.8f}")
            else:
                print("   (no assets)")
            
            print(f"\n📈 AVAILABLE FOR TRADING:")
            if free:
                for asset in sorted(free.keys()):
                    amount = free[asset]
                    if amount and amount > 0:
                        print(f"   {asset:10s}: {amount:20.8f}")
            else:
                print("   (no available assets)")
        
        # Load markets and show available pairs
        print(f"\n📋 Loading market data...")
        await exchange.load_markets()
        
        symbols = exchange.symbols
        print(f"\n✓ Loaded {len(symbols)} trading pairs")
        
        # Show configured trading pairs
        configured_symbols = hl_config.get('symbols', [])
        print(f"\n🎯 CONFIGURED TRADING PAIRS:")
        for symbol in configured_symbols:
            if symbol in symbols:
                print(f"   ✓ {symbol} - Available")
            else:
                print(f"   ✗ {symbol} - NOT available")
        
        # Get ticker data for configured pairs
        print(f"\n📊 CURRENT PRICE DATA:")
        for symbol in configured_symbols:
            if symbol in symbols:
                try:
                    ticker = await exchange.fetch_ticker(symbol)
                    price = ticker.get('last', 0)
                    bid = ticker.get('bid', 0)
                    ask = ticker.get('ask', 0)
                    print(f"   {symbol:10s}: Last=${price:15,.2f} | Bid=${bid:15,.2f} | Ask=${ask:15,.2f}")
                except Exception as e:
                    print(f"   {symbol:10s}: Error fetching price - {e}")
        
        # Close connection
        await exchange.close()
        print(f"\n✓ Connection closed")
        
        print("\n" + "=" * 70)
        print("✅ All tests passed - Bot is ready to trade!")
        print("=" * 70 + "\n")
        
        return True
        
    except ConnectionError as e:
        print(f"\n❌ CONNECTION ERROR:")
        print(f"   {type(e).__name__}: {e}")
        print("\n   Possible causes:")
        print("   - No internet connection")
        print("   - DNS resolution failed")
        print("   - Firewall blocking connection")
        return False
        
    except Exception as e:
        print(f"\n❌ ERROR: {type(e).__name__}")
        print(f"   {e}")
        
        error_str = str(e).lower()
        if "auth" in error_str or "signature" in error_str or "key" in error_str:
            print("\n⚠️  AUTHENTICATION ERROR")
            print("   - Invalid API credentials")
            print("   - Check api_key and api_secret in config.yaml")
            print("   - Ensure wallet address format is correct: 0x...")
        elif "balance" in error_str or "user" in error_str:
            print("\n⚠️  BALANCE FETCH ERROR")
            print("   - Issue with wallet address parameter")
            print("   - Check that api_key is a valid Hyperliquid wallet address")
        else:
            import traceback
            print("\n📋 Full error trace:")
            traceback.print_exc()
        
        return False

if __name__ == "__main__":
    import sys
    import logging
    
    # Suppress logging noise
    logging.disable(logging.CRITICAL)
    
    result = asyncio.run(test_hyperliquid())
    sys.exit(0 if result else 1)
