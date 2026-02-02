"""
Comprehensive explorer of Hyperliquid SDK data sources.
Shows all available data methods and their return structures.
"""

import asyncio
import json
from hl import Info, HttpTransport, Account, MAINNET, Exchange, Universe
from pprint import pprint

# Configuration
WALLET_ADDRESS = '0x3478a2B34c8207a85FCf8B9C0ECC8BB0E1df06e0'
PRIVATE_KEY = '0x' + 'a' * 64  # Dummy key for info-only queries


async def explore_sdk():
    """Explore all SDK data sources."""
    
    # Initialize clients
    transport_info = HttpTransport(network=MAINNET, endpoint='info')
    transport_exchange = HttpTransport(network=MAINNET, endpoint='exchange')
    account = Account(address=WALLET_ADDRESS, secret_key=PRIVATE_KEY)
    universe = Universe()
    
    info = Info(transport=transport_info, universe=universe, account=account)
    exchange = Exchange(transport=transport_exchange, universe=universe, account=account)
    
    print("=" * 80)
    print("HYPERLIQUID SDK DATA SOURCES - COMPLETE INVENTORY")
    print("=" * 80)
    print()
    
    # ============================================================================
    # USER/ACCOUNT DATA
    # ============================================================================
    print("\n" + "=" * 80)
    print("1. USER/ACCOUNT DATA")
    print("=" * 80)
    
    try:
        print("\n1.1 user_state(address)")
        print("-" * 40)
        result = await info.user_state(address=WALLET_ADDRESS)
        if result.is_ok():
            data = result.unwrap()
            print(f"Keys: {list(data.keys())}")
            print("\nSample data:")
            print(f"  marginSummary: {data.get('marginSummary')}")
            print(f"  crossMarginSummary: {data.get('crossMarginSummary')}")
            print(f"  assetPositions: {data.get('assetPositions')}")
            print(f"  withdrawable: {data.get('withdrawable')}")
    except Exception as e:
        print(f"Error: {e}")
    
    try:
        print("\n1.2 user_portfolio()")
        print("-" * 40)
        result = await info.user_portfolio(address=WALLET_ADDRESS)
        if result.is_ok():
            data = result.unwrap()
            print(f"Type: {type(data)}")
            print(f"Data: {data}")
    except Exception as e:
        print(f"Note: user_portfolio not available or error: {e}")
    
    try:
        print("\n1.3 user_open_orders(address)")
        print("-" * 40)
        result = await info.user_open_orders(address=WALLET_ADDRESS)
        if result.is_ok():
            data = result.unwrap()
            if isinstance(data, list):
                print(f"Total open orders: {len(data)}")
                if data:
                    print(f"First order keys: {list(data[0].keys())}")
            else:
                print(f"Type: {type(data)}")
    except Exception as e:
        print(f"Error: {e}")
    
    try:
        print("\n1.4 user_fills(address)")
        print("-" * 40)
        result = await info.user_fills(address=WALLET_ADDRESS)
        if result.is_ok():
            data = result.unwrap()
            if isinstance(data, list):
                print(f"Total fills: {len(data)}")
                if data:
                    print(f"First fill keys: {list(data[0].keys())}")
            else:
                print(f"Type: {type(data)}")
    except Exception as e:
        print(f"Error: {e}")
    
    try:
        print("\n1.5 user_funding(address)")
        print("-" * 40)
        result = await info.user_funding(address=WALLET_ADDRESS)
        if result.is_ok():
            data = result.unwrap()
            if isinstance(data, list):
                print(f"Total funding records: {len(data)}")
                if data:
                    print(f"First record keys: {list(data[0].keys())}")
            else:
                print(f"Type: {type(data)}")
    except Exception as e:
        print(f"Error: {e}")
    
    try:
        print("\n1.6 user_fees(address)")
        print("-" * 40)
        result = await info.user_fees(address=WALLET_ADDRESS)
        if result.is_ok():
            data = result.unwrap()
            print(f"Keys: {list(data.keys()) if isinstance(data, dict) else type(data)}")
            if isinstance(data, dict):
                print(f"Data: {data}")
    except Exception as e:
        print(f"Error: {e}")
    
    # ============================================================================
    # MARKET DATA
    # ============================================================================
    print("\n\n" + "=" * 80)
    print("2. MARKET DATA")
    print("=" * 80)
    
    try:
        print("\n2.1 perpetual_meta()")
        print("-" * 40)
        result = await info.perpetual_meta()
        if result.is_ok():
            data = result.unwrap()
            coins = list(data.keys())
            print(f"Total perpetual coins: {len(coins)}")
            print(f"Coins: {coins[:5]}..." if len(coins) > 5 else f"Coins: {coins}")
            if coins:
                first_coin = coins[0]
                sample = data[first_coin]
                print(f"\nSample perpetual ({first_coin}) structure:")
                print(f"  Keys: {list(sample.keys())}")
    except Exception as e:
        print(f"Error: {e}")
    
    try:
        print("\n2.2 spot_meta()")
        print("-" * 40)
        result = await info.spot_meta()
        if result.is_ok():
            data = result.unwrap()
            coins = list(data.keys())
            print(f"Total spot coins: {len(coins)}")
            print(f"Coins: {coins[:5]}..." if len(coins) > 5 else f"Coins: {coins}")
    except Exception as e:
        print(f"Error: {e}")
    
    try:
        print("\n2.3 all_mids()")
        print("-" * 40)
        result = await info.all_mids()
        if result.is_ok():
            data = result.unwrap()
            symbols = list(data.keys())
            print(f"Total symbol prices: {len(symbols)}")
            print(f"Symbols: {symbols[:5]}..." if len(symbols) > 5 else f"Symbols: {symbols}")
            if symbols:
                print(f"\nSample prices:")
                for symbol in symbols[:3]:
                    print(f"  {symbol}: {data[symbol]}")
    except Exception as e:
        print(f"Error: {e}")
    
    try:
        print("\n2.4 l2_book(coin)")
        print("-" * 40)
        # Try with a common coin
        result = await info.l2_book(coin='BTC')
        if result.is_ok():
            data = result.unwrap()
            print(f"Keys: {list(data.keys())}")
            if 'bids' in data:
                print(f"Number of bids: {len(data['bids'])}")
                print(f"First bid: {data['bids'][0]}")
            if 'asks' in data:
                print(f"Number of asks: {len(data['asks'])}")
                print(f"First ask: {data['asks'][0]}")
    except Exception as e:
        print(f"Error: {e}")
    
    try:
        print("\n2.5 candle_snapshot(coin, interval, startTime, endTime)")
        print("-" * 40)
        # Get recent candles
        import time
        end_time = int(time.time() * 1000)
        start_time = end_time - (60 * 60 * 1000)  # 1 hour ago
        
        result = await info.candle_snapshot(coin='BTC', interval='1h', start_time=start_time, end_time=end_time)
        if result.is_ok():
            data = result.unwrap()
            if isinstance(data, list):
                print(f"Total candles: {len(data)}")
                if data:
                    print(f"First candle keys: {list(data[0].keys())}")
                    print(f"First candle: {data[0]}")
    except Exception as e:
        print(f"Error: {e}")
    
    # ============================================================================
    # FUNDING & RATES
    # ============================================================================
    print("\n\n" + "=" * 80)
    print("3. FUNDING & RATES DATA")
    print("=" * 80)
    
    try:
        print("\n3.1 predicted_fundings()")
        print("-" * 40)
        result = await info.predicted_fundings()
        if result.is_ok():
            data = result.unwrap()
            if isinstance(data, list):
                print(f"Total predictions: {len(data)}")
                if data:
                    print(f"First prediction keys: {list(data[0].keys())}")
                    print(f"First prediction: {data[0]}")
            else:
                print(f"Type: {type(data)}, Data: {data}")
    except Exception as e:
        print(f"Error: {e}")
    
    try:
        print("\n3.2 funding_history(coin, startTime, endTime)")
        print("-" * 40)
        import time
        end_time = int(time.time() * 1000)
        start_time = end_time - (24 * 60 * 60 * 1000)  # Last 24 hours
        
        result = await info.funding_history(coin='BTC', start_time=start_time, end_time=end_time)
        if result.is_ok():
            data = result.unwrap()
            if isinstance(data, list):
                print(f"Total funding records: {len(data)}")
                if data:
                    print(f"First record keys: {list(data[0].keys())}")
                    print(f"First record: {data[0]}")
    except Exception as e:
        print(f"Error: {e}")
    
    # ============================================================================
    # POSITION & ORDER DATA
    # ============================================================================
    print("\n\n" + "=" * 80)
    print("4. POSITION & ORDER DATA")
    print("=" * 80)
    
    try:
        print("\n4.1 user_historical_orders(address)")
        print("-" * 40)
        result = await info.user_historical_orders(address=WALLET_ADDRESS)
        if result.is_ok():
            data = result.unwrap()
            if isinstance(data, list):
                print(f"Total historical orders: {len(data)}")
                if data:
                    print(f"First order keys: {list(data[0].keys())}")
            else:
                print(f"Type: {type(data)}")
    except Exception as e:
        print(f"Error: {e}")
    
    try:
        print("\n4.2 order_status(coin, oid, address)")
        print("-" * 40)
        # This requires a valid order ID, so might fail
        result = await info.order_status(coin='BTC', oid=0, address=WALLET_ADDRESS)
        if result.is_ok():
            data = result.unwrap()
            print(f"Order status keys: {list(data.keys()) if isinstance(data, dict) else type(data)}")
    except Exception as e:
        print(f"Note: May fail if no valid order ID. Error: {e}")
    
    # ============================================================================
    # ASSET & DEPLOYMENT DATA
    # ============================================================================
    print("\n\n" + "=" * 80)
    print("5. ASSET & DEPLOYMENT DATA")
    print("=" * 80)
    
    try:
        print("\n5.1 perpetual_meta_and_asset_ctxs()")
        print("-" * 40)
        result = await info.perpetual_meta_and_asset_ctxs()
        if result.is_ok():
            data = result.unwrap()
            print(f"Keys: {list(data.keys())}")
            if 'meta' in data:
                meta = data['meta']
                coins = list(meta.keys())
                print(f"Meta coins: {len(coins)}")
            if 'asset_ctxs' in data:
                print(f"Asset contexts: {len(data['asset_ctxs'])}")
    except Exception as e:
        print(f"Error: {e}")
    
    try:
        print("\n5.2 max_builder_fee()")
        print("-" * 40)
        result = await info.max_builder_fee()
        if result.is_ok():
            data = result.unwrap()
            print(f"Max builder fee: {data}")
    except Exception as e:
        print(f"Error: {e}")
    
    # ============================================================================
    # REFERRAL & DELEGATOR DATA
    # ============================================================================
    print("\n\n" + "=" * 80)
    print("6. REFERRAL & DELEGATOR DATA")
    print("=" * 80)
    
    try:
        print("\n6.1 user_referral(address)")
        print("-" * 40)
        result = await info.user_referral(address=WALLET_ADDRESS)
        if result.is_ok():
            data = result.unwrap()
            print(f"Keys: {list(data.keys()) if isinstance(data, dict) else type(data)}")
            if isinstance(data, dict):
                print(f"Data: {data}")
    except Exception as e:
        print(f"Error: {e}")
    
    try:
        print("\n6.2 user_delegator_summary(address)")
        print("-" * 40)
        result = await info.user_delegator_summary(address=WALLET_ADDRESS)
        if result.is_ok():
            data = result.unwrap()
            print(f"Type: {type(data)}")
            print(f"Data: {data}")
    except Exception as e:
        print(f"Error: {e}")
    
    # ============================================================================
    # VAULT DATA
    # ============================================================================
    print("\n\n" + "=" * 80)
    print("7. VAULT DATA")
    print("=" * 80)
    
    try:
        print("\n7.1 user_vault_equities(address)")
        print("-" * 40)
        result = await info.user_vault_equities(address=WALLET_ADDRESS)
        if result.is_ok():
            data = result.unwrap()
            print(f"Type: {type(data)}")
            if isinstance(data, list):
                print(f"Total vaults: {len(data)}")
            else:
                print(f"Data: {data}")
    except Exception as e:
        print(f"Error: {e}")
    
    # ============================================================================
    # TRADING DATA
    # ============================================================================
    print("\n\n" + "=" * 80)
    print("8. TRADING METHODS (Exchange Client)")
    print("=" * 80)
    
    print("\nAvailable exchange methods:")
    exchange_methods = [m for m in dir(exchange) if not m.startswith('_')]
    for method in sorted(exchange_methods):
        if callable(getattr(exchange, method)):
            print(f"  - {method}")
    
    # ============================================================================
    # SUMMARY
    # ============================================================================
    print("\n\n" + "=" * 80)
    print("SUMMARY - KEY DATA AVAILABLE FROM HYPERLIQUID SDK")
    print("=" * 80)
    print("""
USER/ACCOUNT DATA:
  ✓ user_state() - Full account state including balances, positions, margins
  ✓ user_open_orders() - Currently open orders
  ✓ user_fills() - Trade fills/execution history
  ✓ user_funding() - Funding payments received/paid
  ✓ user_fees() - Fee structure and statistics
  ✓ user_historical_orders() - Historical order records

MARKET DATA:
  ✓ perpetual_meta() - All perpetual markets info
  ✓ spot_meta() - All spot markets info
  ✓ all_mids() - Current mid prices for all instruments
  ✓ l2_book() - Level 2 order book (bids/asks)
  ✓ candle_snapshot() - Historical OHLCV candles
  
FUNDING & RATES:
  ✓ predicted_fundings() - Predicted funding rates
  ✓ funding_history() - Historical funding payments

POSITIONS & ORDERS:
  ✓ user_historical_orders() - Order history
  ✓ order_status() - Status of specific orders

ASSET DATA:
  ✓ perpetual_meta_and_asset_ctxs() - Meta + asset contexts
  ✓ max_builder_fee() - Builder fee information

REFERRAL & DELEGATION:
  ✓ user_referral() - Referral data
  ✓ user_delegator_summary() - Delegator information
  ✓ user_vault_equities() - Vault equity information

TRADING:
  ✓ exchange.order() - Place orders
  ✓ exchange.cancel() - Cancel orders
  ✓ exchange.modify() - Modify orders
  ✓ [Other trading methods available]
""")


if __name__ == '__main__':
    asyncio.run(explore_sdk())
