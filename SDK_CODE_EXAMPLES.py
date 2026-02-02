"""
QUICK CODE REFERENCE - Using Hyperliquid SDK Data
==================================================

Copy-paste examples for your trading bot
"""

# ============================================================================
# 1. GET ACCOUNT BALANCE
# ============================================================================
async def get_balance():
    """Get account balance from Hyperliquid"""
    result = await info.user_state(address=WALLET_ADDRESS)
    if result.is_ok():
        data = result.unwrap()
        balance_usd = float(data['marginSummary']['accountValue'])
        return balance_usd
    return None

# Example output: 40.254761


# ============================================================================
# 2. GET CURRENT PRICE
# ============================================================================
async def get_price(symbol: str):
    """Get current mid price for any symbol"""
    result = await info.all_mids()
    if result.is_ok():
        prices = result.unwrap()
        return float(prices.get(symbol))
    return None

# Example:
# price = await get_price('BTC')  # Returns: 98765.43


# ============================================================================
# 3. GET ORDER BOOK
# ============================================================================
async def get_order_book(symbol: str):
    """Get level 2 order book for a symbol"""
    result = await info.l2_book(coin=symbol)
    if result.is_ok():
        book = result.unwrap()
        bids = book.get('bids', [])  # [[price, size], ...]
        asks = book.get('asks', [])  # [[price, size], ...]
        
        top_bid = bids[0] if bids else None
        top_ask = asks[0] if asks else None
        
        return {
            'bids': bids,
            'asks': asks,
            'spread': top_ask[0] - top_bid[0] if top_bid and top_ask else None
        }
    return None

# Example output:
# {
#   'bids': [[98765.10, 1.5], [98764.90, 2.3], ...],
#   'asks': [[98766.10, 0.8], [98766.50, 1.2], ...],
#   'spread': 1.0
# }


# ============================================================================
# 4. GET OHLCV CANDLES
# ============================================================================
async def get_candles(symbol: str, interval: str = '1h', bars: int = 50):
    """Get historical OHLCV data"""
    import time
    
    end_time = int(time.time() * 1000)
    
    # Calculate start time based on interval and number of bars
    interval_ms = {
        '1m': 60 * 1000,
        '5m': 5 * 60 * 1000,
        '15m': 15 * 60 * 1000,
        '1h': 60 * 60 * 1000,
        '4h': 4 * 60 * 60 * 1000,
        '1d': 24 * 60 * 60 * 1000,
    }
    
    start_time = end_time - (bars * interval_ms.get(interval, interval_ms['1h']))
    
    result = await info.candle_snapshot(
        coin=symbol,
        interval=interval,
        start_time=start_time,
        end_time=end_time
    )
    
    if result.is_ok():
        candles = result.unwrap()
        
        ohlcv_data = []
        for candle in candles:
            ohlcv_data.append({
                'time': candle['t'],
                'open': float(candle['o']),
                'high': float(candle['h']),
                'low': float(candle['l']),
                'close': float(candle['c']),
                'volume': float(candle['v']),
            })
        
        return ohlcv_data
    return None

# Example output:
# [
#   {
#     'time': 1770024000000,
#     'open': 98700.0,
#     'high': 98800.0,
#     'low': 98650.0,
#     'close': 98765.5,
#     'volume': 125.3
#   },
#   ...
# ]


# ============================================================================
# 5. GET OPEN ORDERS
# ============================================================================
async def get_open_orders():
    """Get all currently open orders"""
    result = await info.user_open_orders(address=WALLET_ADDRESS)
    if result.is_ok():
        orders = result.unwrap()
        
        open_orders = []
        for order in orders:
            open_orders.append({
                'order': order['order'],
                'status': order['status'],
                'timestamp': order['statusTimestamp'],
            })
        
        return open_orders
    return None

# Example output (if you had open orders):
# [
#   {
#     'order': {...order details...},
#     'status': 'open',
#     'timestamp': 1770024400000
#   }
# ]


# ============================================================================
# 6. GET TRADE FILLS
# ============================================================================
async def get_recent_fills(limit: int = 10):
    """Get recent trade fills"""
    result = await info.user_fills(address=WALLET_ADDRESS)
    if result.is_ok():
        fills = result.unwrap()
        
        recent = fills[-limit:] if len(fills) > limit else fills
        
        fill_data = []
        for fill in recent:
            fill_data.append({
                'coin': fill['coin'],
                'price': float(fill['px']),
                'size': float(fill['sz']),
                'side': fill['side'],  # 'B' or 'S'
                'time': fill['time'],
                'pnl': float(fill['closedPnl']),
                'fee': float(fill['fee']),
            })
        
        return fill_data
    return None

# Example output:
# [
#   {
#     'coin': 'HYPE',
#     'price': 27.315,
#     'size': 0.55,
#     'side': 'B',
#     'time': 1769522839755,
#     'pnl': 0.0,
#     'fee': 0.002163
#   },
#   ...
# ]


# ============================================================================
# 7. GET FUNDING RATES
# ============================================================================
async def get_predicted_funding():
    """Get predicted funding rates for all perpetuals"""
    result = await info.predicted_fundings()
    if result.is_ok():
        predictions = result.unwrap()
        
        funding_data = []
        for pred in predictions:
            funding_data.append({
                'coin': pred['coin'],
                'funding_rate': float(pred['fundingRate']),
                'time': pred['time'],
            })
        
        # Sort by funding rate (highest first)
        return sorted(funding_data, key=lambda x: abs(x['funding_rate']), reverse=True)
    return None

# Example output:
# [
#   {'coin': 'PEPE', 'funding_rate': 0.0125, 'time': 1770024600000},
#   {'coin': 'DOGE', 'funding_rate': 0.0098, 'time': 1770024600000},
#   ...
# ]


# ============================================================================
# 8. PLACE AN ORDER
# ============================================================================
async def place_order(symbol: str, is_buy: bool, size: float, 
                     price: float = None, order_type: str = 'limit'):
    """Place a new order"""
    
    if order_type == 'limit' and price is None:
        raise ValueError("Price required for limit orders")
    
    try:
        result = await exchange.order(
            coin=symbol,
            is_buy=is_buy,
            sz=size,
            limit_px=price,
            order_type=order_type,  # 'limit' or 'market'
            reduce_only=False,
        )
        
        if result.is_ok():
            order_response = result.unwrap()
            return {
                'success': True,
                'order': order_response
            }
        else:
            error = result.unwrap_err()
            return {
                'success': False,
                'error': str(error)
            }
    
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }

# Example:
# await place_order('BTC', is_buy=True, size=0.01, price=98765.0, order_type='limit')


# ============================================================================
# 9. CANCEL AN ORDER
# ============================================================================
async def cancel_order(order_id: int):
    """Cancel an open order"""
    try:
        result = await exchange.cancel(oid=order_id)
        
        if result.is_ok():
            return {
                'success': True,
                'response': result.unwrap()
            }
        else:
            error = result.unwrap_err()
            return {
                'success': False,
                'error': str(error)
            }
    
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }


# ============================================================================
# 10. GET TRADING FEES
# ============================================================================
async def get_trading_fees():
    """Get your trading fees and statistics"""
    result = await info.user_fees(address=WALLET_ADDRESS)
    if result.is_ok():
        fees = result.unwrap()
        
        return {
            'cross_rate': float(fees['userCrossRate']),      # 0.00045
            'add_rate': float(fees['userAddRate']),          # 0.00015
            'spot_cross_rate': float(fees['userSpotCrossRate']),
            'spot_add_rate': float(fees['userSpotAddRate']),
            'referral_discount': float(fees['activeReferralDiscount']),
            'daily_volume': fees['dailyUserVlm'],  # List of daily volumes
        }
    return None

# Example output:
# {
#   'cross_rate': 0.00045,
#   'add_rate': 0.00015,
#   'spot_cross_rate': 0.0007,
#   'spot_add_rate': 0.0004,
#   'referral_discount': 0.04,
#   'daily_volume': [...]
# }


# ============================================================================
# COMPLETE BOT INITIALIZATION EXAMPLE
# ============================================================================
from hl import Account, Exchange, Info, HttpTransport, Universe, MAINNET

WALLET_ADDRESS = '0x3478a2B34c8207a85FCf8B9C0ECC8BB0E1df06e0'
PRIVATE_KEY = 'your_private_key_here'

async def initialize_sdk():
    """Initialize Hyperliquid SDK clients"""
    global info, exchange
    
    # Create transports
    transport_info = HttpTransport(network=MAINNET, endpoint='info')
    transport_exchange = HttpTransport(network=MAINNET, endpoint='exchange')
    
    # Create account
    account = Account(address=WALLET_ADDRESS, secret_key=PRIVATE_KEY)
    
    # Create universe
    universe = Universe()
    
    # Create clients
    info = Info(transport=transport_info, universe=universe, account=account)
    exchange = Exchange(transport=transport_exchange, universe=universe, account=account)
    
    print("SDK Initialized!")


# ============================================================================
# RUN ALL EXAMPLES
# ============================================================================
async def main():
    """Run all example functions"""
    
    # Get data
    balance = await get_balance()
    print(f"Balance: ${balance:,.2f}")
    
    btc_price = await get_price('BTC')
    print(f"BTC Price: ${btc_price:,.2f}")
    
    book = await get_order_book('BTC')
    print(f"BTC Spread: {book['spread']}")
    
    candles = await get_candles('BTC', interval='1h', bars=5)
    print(f"Last candle close: ${candles[-1]['close']:.2f}")
    
    open_orders = await get_open_orders()
    print(f"Open orders: {len(open_orders)}")
    
    fills = await get_recent_fills(limit=5)
    print(f"Recent fills: {len(fills)}")
    
    funding = await get_predicted_funding()
    print(f"Top funded coins: {funding[:3]}")
    
    fees = await get_trading_fees()
    print(f"Trading fee rate: {fees['cross_rate']:.4%}")


# Run: asyncio.run(main())
