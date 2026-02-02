"""
SDK Data Summary - All Data Available from Hyperliquid
Shows actual data structures from your account
"""

import asyncio
from hl import Info, HttpTransport, MAINNET, Account
import json

WALLET_ADDRESS = '0x3478a2B34c8207a85FCf8B9C0ECC8BB0E1df06e0'
PRIVATE_KEY = '0x' + 'a' * 64


async def main():
    """Show actual data from SDK."""
    
    transport = HttpTransport(network=MAINNET, endpoint='info')
    account = Account(address=WALLET_ADDRESS, secret_key=PRIVATE_KEY)
    info = Info(transport=transport, account=account)
    
    print("=" * 90)
    print(" " * 20 + "HYPERLIQUID SDK - COMPLETE DATA INVENTORY")
    print("=" * 90)
    
    # 1. User State
    print("\n┌─ 1. USER STATE / ACCOUNT DATA")
    print("│")
    result = await info.user_state(address=WALLET_ADDRESS)
    if result.is_ok():
        data = result.unwrap()
        print("├─ Method: info.user_state(address)")
        print("├─ Purpose: Get complete account state")
        print("│")
        print("├─ Data Fields:")
        for key, value in data.items():
            if isinstance(value, dict):
                print(f"│  ├─ {key} (dict)")
                for k, v in value.items():
                    print(f"│  │  ├─ {k}: {v}")
            elif isinstance(value, list):
                print(f"│  ├─ {key} (list of {len(value)} items)")
            else:
                print(f"│  ├─ {key}: {value}")
    
    # 2. Open Orders
    print("\n├─ 2. OPEN ORDERS")
    print("│")
    result = await info.user_open_orders(address=WALLET_ADDRESS)
    if result.is_ok():
        orders = result.unwrap()
        print("├─ Method: info.user_open_orders(address)")
        print(f"├─ Purpose: Get currently open orders")
        print(f"├─ Count: {len(orders)} orders")
        if orders:
            print("├─ Order Structure:")
            for key in orders[0].keys():
                print(f"│  ├─ {key}")
    
    # 3. Trade Fills
    print("\n├─ 3. TRADE FILLS (Execution History)")
    print("│")
    result = await info.user_fills(address=WALLET_ADDRESS)
    if result.is_ok():
        fills = result.unwrap()
        print("├─ Method: info.user_fills(address)")
        print(f"├─ Purpose: Get your trade execution history")
        print(f"├─ Count: {len(fills)} fills")
        if fills:
            print("├─ Fill Structure:")
            for key in fills[0].keys():
                print(f"│  ├─ {key}")
            print("│")
            print("├─ Sample Fill (most recent):")
            sample = fills[-1]
            print(f"│  ├─ Coin: {sample.get('coin')}")
            print(f"│  ├─ Price: {sample.get('px')}")
            print(f"│  ├─ Size: {sample.get('sz')}")
            print(f"│  ├─ Side: {sample.get('side')}")
            print(f"│  ├─ Time: {sample.get('time')}")
            print(f"│  ├─ PnL: {sample.get('closedPnl')}")
            print(f"│  └─ Fee: {sample.get('fee')}")
    
    # 4. Historical Orders
    print("\n├─ 4. HISTORICAL ORDERS")
    print("│")
    result = await info.user_historical_orders(address=WALLET_ADDRESS)
    if result.is_ok():
        hist_orders = result.unwrap()
        print("├─ Method: info.user_historical_orders(address)")
        print(f"├─ Purpose: Complete order history")
        print(f"├─ Count: {len(hist_orders)} orders")
        if hist_orders:
            print("├─ Order Structure:")
            for key in hist_orders[0].keys():
                print(f"│  ├─ {key}")
    
    # 5. User Fees
    print("\n├─ 5. TRADING FEES & STATISTICS")
    print("│")
    result = await info.user_fees(address=WALLET_ADDRESS)
    if result.is_ok():
        fees = result.unwrap()
        print("├─ Method: info.user_fees(address)")
        print("├─ Purpose: Get your fee tier and statistics")
        print("├─ Fee Data:")
        if isinstance(fees, dict):
            for key, val in fees.items():
                print(f"│  ├─ {key}: {val}")
    
    # 6. Market Data - Prices
    print("\n├─ 6. CURRENT MARKET PRICES")
    print("│")
    result = await info.all_mids()
    if result.is_ok():
        mids = result.unwrap()
        print("├─ Method: info.all_mids()")
        print("├─ Purpose: Current mid prices for ALL instruments")
        print(f"├─ Count: {len(mids)} symbols")
        print("├─ Sample Prices:")
        for i, (symbol, price) in enumerate(list(mids.items())[:5]):
            print(f"│  ├─ {symbol}: {price}")
        print("│  └─ ... and more")
    
    # 7. Order Book
    print("\n├─ 7. ORDER BOOK (Level 2)")
    print("│")
    result = await info.l2_book(coin='BTC')
    if result.is_ok():
        book = result.unwrap()
        print("├─ Method: info.l2_book(coin)")
        print("├─ Purpose: Get order book with bid/ask levels")
        print("├─ Parameters: coin='BTC' (example)")
        print(f"├─ Bid Levels: {len(book.get('bids', []))}")
        print(f"├─ Ask Levels: {len(book.get('asks', []))}")
        if book.get('bids'):
            print(f"├─ Top Bid: Price={book['bids'][0][0]}, Size={book['bids'][0][1]}")
        if book.get('asks'):
            print(f"├─ Top Ask: Price={book['asks'][0][0]}, Size={book['asks'][0][1]}")
    
    # 8. Candles
    print("\n├─ 8. OHLCV CANDLES (Historical Data)")
    print("│")
    import time
    end_time = int(time.time() * 1000)
    start_time = end_time - (60 * 60 * 1000)
    result = await info.candle_snapshot(coin='BTC', interval='1h', start_time=start_time, end_time=end_time)
    if result.is_ok():
        candles = result.unwrap()
        print("├─ Method: info.candle_snapshot(coin, interval, start_time, end_time)")
        print("├─ Purpose: Get historical OHLCV data")
        print("├─ Parameters: coin='BTC', interval='1h', timeframe=last 1 hour")
        print(f"├─ Count: {len(candles)} candles")
        if candles:
            print("├─ Candle Structure:")
            for key in candles[0].keys():
                print(f"│  ├─ {key}")
            print("│")
            print("├─ Sample Candle:")
            sample = candles[0]
            print(f"│  ├─ Time: {sample.get('t')}")
            print(f"│  ├─ Open: {sample.get('o')}")
            print(f"│  ├─ High: {sample.get('h')}")
            print(f"│  ├─ Low: {sample.get('l')}")
            print(f"│  ├─ Close: {sample.get('c')}")
            print(f"│  └─ Volume: {sample.get('v')}")
    
    # 9. Market Metadata
    print("\n├─ 9. PERPETUAL MARKETS METADATA")
    print("│")
    result = await info.perpetual_meta()
    if result.is_ok():
        meta = result.unwrap()
        print("├─ Method: info.perpetual_meta()")
        print("├─ Purpose: Information about all perpetual markets")
        print(f"├─ Top-level Keys: {list(meta.keys())}")
        
        # Try to get actual coin data
        if 'universe' in meta:
            universe = meta['universe']
            if isinstance(universe, list) and len(universe) > 0:
                first_coin = universe[0]
                print(f"├─ First Coin Structure:")
                if isinstance(first_coin, dict):
                    for key in list(first_coin.keys())[:10]:
                        print(f"│  ├─ {key}")
    
    # 10. Predicted Funding
    print("\n├─ 10. PREDICTED FUNDING RATES")
    print("│")
    result = await info.predicted_fundings()
    if result.is_ok():
        predictions = result.unwrap()
        print("├─ Method: info.predicted_fundings()")
        print("├─ Purpose: Next predicted funding rates for all perpetuals")
        print(f"├─ Count: {len(predictions)} predictions")
        if predictions:
            print("├─ Prediction Structure:")
            for key in predictions[0].keys():
                print(f"│  ├─ {key}")
            print("│")
            print("├─ Sample Predictions (first 3):")
            for pred in predictions[:3]:
                print(f"│  ├─ {pred.get('coin')}: {pred.get('fundingRate')} (time: {pred.get('time')})")
    
    # 11. Referral Data
    print("\n├─ 11. REFERRAL DATA")
    print("│")
    result = await info.user_referral(address=WALLET_ADDRESS)
    if result.is_ok():
        referral = result.unwrap()
        print("├─ Method: info.user_referral(address)")
        print("├─ Purpose: Referral program data")
        if isinstance(referral, dict):
            for key, val in referral.items():
                print(f"│  ├─ {key}: {val}")
    
    # 12. Vault Data
    print("\n├─ 12. VAULT EQUITIES")
    print("│")
    result = await info.user_vault_equities(address=WALLET_ADDRESS)
    if result.is_ok():
        vaults = result.unwrap()
        print("├─ Method: info.user_vault_equities(address)")
        print("├─ Purpose: Your vault equity data")
        print(f"├─ Type: {type(vaults)}")
        if isinstance(vaults, list):
            print(f"├─ Count: {len(vaults)} vaults")
    
    print("\n" + "=" * 90)
    print(" " * 30 + "END OF DATA INVENTORY")
    print("=" * 90)
    
    # Summary
    print("\nQUICK REFERENCE - DATA FOR YOUR BOT:")
    print("""
ACCOUNT & TRADING:
  user_state()              → Balance, margin usage, positions, withdrawable
  user_open_orders()        → Active orders with details
  user_fills()              → Trade execution history (223 fills)
  user_historical_orders()  → All orders ever placed
  user_fees()               → Trading fees and statistics

MARKET DATA:
  all_mids()                → Real-time prices for all symbols
  l2_book(coin)             → Order book for specific coin
  candle_snapshot()         → OHLCV bars (configurable interval)
  perpetual_meta()          → Market info and parameters
  spot_meta()               → Spot market information

FUNDING & RATES:
  predicted_fundings()      → Next funding rates

OTHER:
  user_referral()           → Referral information
  user_vault_equities()     → Vault data
""")


if __name__ == '__main__':
    asyncio.run(main())
