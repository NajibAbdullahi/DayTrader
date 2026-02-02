"""
Quick Hyperliquid SDK Data Explorer - Shows all available data sources
"""

import asyncio
import json
from hl import Info, HttpTransport, MAINNET, Account

WALLET_ADDRESS = '0x3478a2B34c8207a85FCf8B9C0ECC8BB0E1df06e0'
PRIVATE_KEY = '0x' + 'a' * 64


async def main():
    """Quick exploration of SDK data."""
    
    transport = HttpTransport(network=MAINNET, endpoint='info')
    account = Account(address=WALLET_ADDRESS, secret_key=PRIVATE_KEY)
    info = Info(transport=transport, account=account)
    
    print("=" * 80)
    print("HYPERLIQUID SDK - ALL AVAILABLE DATA SOURCES")
    print("=" * 80)
    
    # User State
    print("\n1. USER STATE DATA")
    print("-" * 80)
    result = await info.user_state(address=WALLET_ADDRESS)
    if result.is_ok():
        data = result.unwrap()
        print(f"Keys available: {list(data.keys())}")
        print(f"\n  marginSummary: {data.get('marginSummary')}")
        print(f"  crossMarginSummary: {data.get('crossMarginSummary')}")
        print(f"  crossMaintenanceMarginUsed: {data.get('crossMaintenanceMarginUsed')}")
        print(f"  withdrawable: {data.get('withdrawable')}")
        print(f"  assetPositions (sample): {data.get('assetPositions')}")
        print(f"  time: {data.get('time')}")
    
    # Open Orders
    print("\n2. OPEN ORDERS")
    print("-" * 80)
    result = await info.user_open_orders(address=WALLET_ADDRESS)
    if result.is_ok():
        orders = result.unwrap()
        print(f"Total open orders: {len(orders)}")
        if orders:
            print(f"Order structure keys: {list(orders[0].keys())}")
    
    # Fills
    print("\n3. TRADE FILLS / EXECUTION HISTORY")
    print("-" * 80)
    result = await info.user_fills(address=WALLET_ADDRESS)
    if result.is_ok():
        fills = result.unwrap()
        print(f"Total fills: {len(fills)}")
        if fills:
            print(f"Fill structure keys: {list(fills[0].keys())}")
    
    # Funding
    print("\n4. FUNDING PAYMENTS")
    print("-" * 80)
    try:
        import time
        end_time = int(time.time() * 1000)
        start_time = end_time - (24 * 60 * 60 * 1000)  # 24 hours ago
        result = await info.user_funding(address=WALLET_ADDRESS, start_time=start_time, end_time=end_time)
        if result.is_ok():
            fundings = result.unwrap()
            print(f"Total funding records (24h): {len(fundings)}")
            if fundings:
                print(f"Funding structure keys: {list(fundings[0].keys())}")
    except Exception as e:
        print(f"Error: {e}")
    
    # Perpetual Markets
    print("\n5. PERPETUAL MARKETS METADATA")
    print("-" * 80)
    result = await info.perpetual_meta()
    if result.is_ok():
        meta = result.unwrap()
        coins = list(meta.keys())
        print(f"Total perpetual coins available: {len(coins)}")
        print(f"Sample coins: {coins[:10]}")
        if coins:
            sample_coin = coins[0]
            print(f"\nSample perpetual market ({sample_coin}) fields:")
            print(f"  {list(meta[sample_coin].keys())}")
    
    # Spot Markets
    print("\n6. SPOT MARKETS METADATA")
    print("-" * 80)
    result = await info.spot_meta()
    if result.is_ok():
        meta = result.unwrap()
        coins = list(meta.keys())
        print(f"Total spot coins available: {len(coins)}")
        print(f"Sample coins: {coins[:10]}")
    
    # All Mids (Prices)
    print("\n7. CURRENT PRICES (all_mids)")
    print("-" * 80)
    result = await info.all_mids()
    if result.is_ok():
        mids = result.unwrap()
        symbols = list(mids.keys())
        print(f"Total symbols with prices: {len(symbols)}")
        print(f"\nSample prices:")
        for symbol in symbols[:5]:
            print(f"  {symbol}: {mids[symbol]}")
    
    # Order Book
    print("\n8. ORDER BOOK (L2 Book)")
    print("-" * 80)
    result = await info.l2_book(coin='BTC')
    if result.is_ok():
        book = result.unwrap()
        print(f"Book keys: {list(book.keys())}")
        print(f"Bids: {len(book.get('bids', []))} levels")
        print(f"Asks: {len(book.get('asks', []))} levels")
        if book.get('bids'):
            print(f"  Top bid: {book['bids'][0]}")
        if book.get('asks'):
            print(f"  Top ask: {book['asks'][0]}")
    
    # Candles
    print("\n9. OHLCV CANDLES (Historical)")
    print("-" * 80)
    import time as time_module
    end_time = int(time_module.time() * 1000)
    start_time = end_time - (60 * 60 * 1000)
    result = await info.candle_snapshot(coin='BTC', interval='1h', start_time=start_time, end_time=end_time)
    if result.is_ok():
        candles = result.unwrap()
        print(f"Total candles: {len(candles)}")
        if candles:
            print(f"Candle structure: {list(candles[0].keys())}")
            print(f"Sample candle: {candles[0]}")
    
    # Predicted Funding
    print("\n10. PREDICTED FUNDING RATES")
    print("-" * 80)
    result = await info.predicted_fundings()
    if result.is_ok():
        predictions = result.unwrap()
        print(f"Total funding predictions: {len(predictions)}")
        if predictions:
            print(f"Prediction structure: {list(predictions[0].keys())}")
            print(f"Sample: {predictions[0]}")
    
    # User Fees
    print("\n11. USER FEES & STATISTICS")
    print("-" * 80)
    result = await info.user_fees(address=WALLET_ADDRESS)
    if result.is_ok():
        fees = result.unwrap()
        print(f"Fees structure keys: {list(fees.keys())}")
        print(f"Data: {fees}")
    
    # Historical Orders
    print("\n12. HISTORICAL ORDERS")
    print("-" * 80)
    result = await info.user_historical_orders(address=WALLET_ADDRESS)
    if result.is_ok():
        orders = result.unwrap()
        print(f"Total historical orders: {len(orders)}")
        if orders:
            print(f"Order structure: {list(orders[0].keys())}")
    
    # Referral
    print("\n13. REFERRAL DATA")
    print("-" * 80)
    result = await info.user_referral(address=WALLET_ADDRESS)
    if result.is_ok():
        referral = result.unwrap()
        print(f"Referral data: {referral}")
    
    print("\n" + "=" * 80)
    print("SUMMARY: DATA AVAILABLE FOR TRADING BOT")
    print("=" * 80)
    print("""
REAL-TIME TRADING DATA:
  ✓ user_state()               - Account balance, margins, positions
  ✓ user_open_orders()         - Currently open orders
  ✓ user_fills()               - Trade execution history
  ✓ user_funding()             - Funding payments
  ✓ user_fees()                - Trading fees statistics

MARKET DATA:
  ✓ all_mids()                 - Current prices for all symbols
  ✓ l2_book(coin)              - Order book with bid/ask levels
  ✓ candle_snapshot()          - OHLCV historical candles
  ✓ perpetual_meta()           - All perpetual market info
  ✓ spot_meta()                - All spot market info

FUNDING & RATES:
  ✓ predicted_fundings()       - Next predicted funding rates
  ✓ funding_history()          - Historical funding payments

HISTORICAL DATA:
  ✓ user_historical_orders()   - Complete order history
  ✓ user_fills()               - Historical fills (with time)
  
OTHER DATA:
  ✓ user_referral()            - Referral information
  ✓ user_delegator_summary()   - Delegator info
  ✓ user_vault_equities()      - Vault equity data

TRADING METHODS (Exchange):
  ✓ order()                    - Place new orders
  ✓ cancel()                   - Cancel orders
  ✓ modify()                   - Modify orders
  ✓ batch_modify()             - Modify multiple orders
""")


if __name__ == '__main__':
    asyncio.run(main())
