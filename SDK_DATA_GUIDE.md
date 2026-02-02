# Hyperliquid SDK - Complete Data Inventory for Trading Bot

## Files Created for Reference

1. **HYPERLIQUID_SDK_DATA_REFERENCE.py** - Complete breakdown of all data sources
2. **SDK_CODE_EXAMPLES.py** - Copy-paste code examples for your bot

---

## Quick Summary: All Data Available

### ACCOUNT & BALANCE DATA
```
info.user_state(address) → Account balance, margins, positions
```
- **Total Account Value**: $40.25 USD
- **Withdrawable**: $40.25 USD
- **Current Positions**: 0
- **Margin Used**: 0%

Fields Available:
- `marginSummary.accountValue` - Total account value
- `marginSummary.totalMarginUsed` - Margin in use
- `marginSummary.totalNtlPos` - Notional position value
- `withdrawable` - Amount available to withdraw
- `assetPositions` - List of open positions

---

### TRADING HISTORY
```
info.user_fills(address) → Trade execution history (223 fills)
info.user_historical_orders(address) → All orders (1030 total)
```

Fill Fields:
- `coin` - Trading pair (BTC, HYPE, etc)
- `px` - Execution price
- `sz` - Quantity
- `side` - Buy (B) or Sell (S)
- `time` - Timestamp
- `fee` - Fee paid
- `closedPnl` - P&L from trade

---

### REAL-TIME MARKET DATA
```
info.all_mids() → Current prices for 505+ symbols
```
Get real-time mid price (bid+ask)/2 for any trading pair

Example: 
```
prices = await info.all_mids()
btc_price = prices['BTC']  # 98765.43
```

---

### ORDER BOOK (Level 2)
```
info.l2_book(coin='BTC') → Bid/ask levels
```

Returns:
- `bids` - [[price, size], [price, size], ...]
- `asks` - [[price, size], [price, size], ...]

Use for: Slippage calculation, order placement strategy

---

### OHLCV CANDLES (Historical)
```
info.candle_snapshot(coin, interval, start_time, end_time)
```

Intervals: 1m, 5m, 15m, 1h, 4h, 1d

Candle Fields:
- `t` - Timestamp
- `o` - Open
- `h` - High
- `l` - Low
- `c` - Close
- `v` - Volume

Use for: Technical analysis, signal generation

---

### FUNDING RATES
```
info.predicted_fundings() → Next predicted funding rates for ALL perpetuals
```

Fields:
- `coin` - Trading pair
- `fundingRate` - Predicted funding rate %
- `time` - Time of prediction

---

### OPEN ORDERS
```
info.user_open_orders(address) → Currently open orders
```

Currently: 0 open orders

Order Fields:
- `order` - Order details
- `status` - Order status
- `statusTimestamp` - When status changed

---

### TRADING FEES
```
info.user_fees(address) → Fee tier information
```

Your Fees:
- Cross Rate: 0.045% (0.00045)
- Add Rate: 0.015% (0.00015)
- Referral Discount: 4%

Available Benefits:
- VIP tiers with volume discounts up to 0.024%
- Maker rebates up to -0.00003%
- Staking discounts up to 0.4%

---

### TRADING CAPABILITIES
```
exchange.order() - Place orders
exchange.cancel() - Cancel orders
exchange.modify() - Modify orders
```

---

## Data Summary Table

| Data Type | Method | Count/Status | Use Case |
|-----------|--------|--------------|----------|
| Account Balance | `user_state()` | $40.25 USD | Risk management |
| Open Orders | `user_open_orders()` | 0 orders | Position tracking |
| Trade Fills | `user_fills()` | 223 fills | Performance analysis |
| Historical Orders | `user_historical_orders()` | 1030 orders | Backtest data |
| Current Prices | `all_mids()` | 505 symbols | Real-time pricing |
| Order Book | `l2_book()` | Dynamic | Spread analysis |
| Candles | `candle_snapshot()` | Any timeframe | Technical analysis |
| Funding Rates | `predicted_fundings()` | All perpetuals | Funding optimization |
| Trading Fees | `user_fees()` | Fee schedule | Cost analysis |

---

## Quick Code Examples

### Get Account Balance
```python
result = await info.user_state(address=WALLET_ADDRESS)
if result.is_ok():
    data = result.unwrap()
    balance = float(data['marginSummary']['accountValue'])
```

### Get Current Price
```python
result = await info.all_mids()
if result.is_ok():
    prices = result.unwrap()
    btc_price = float(prices['BTC'])
```

### Get Order Book
```python
result = await info.l2_book(coin='BTC')
if result.is_ok():
    book = result.unwrap()
    bids = book['bids']  # [[price, size], ...]
    asks = book['asks']  # [[price, size], ...]
```

### Get OHLCV Candles
```python
result = await info.candle_snapshot(
    coin='BTC',
    interval='1h',
    start_time=start_ms,
    end_time=end_ms
)
if result.is_ok():
    candles = result.unwrap()
    for candle in candles:
        o, h, l, c, v = candle['o'], candle['h'], candle['l'], candle['c'], candle['v']
```

### Place Order
```python
result = await exchange.order(
    coin='BTC',
    is_buy=True,
    sz=0.01,
    limit_px=98765.0,
    order_type='limit',
    reduce_only=False
)
```

### Cancel Order
```python
result = await exchange.cancel(oid=order_id)
```

---

## How to Use in Your Bot

1. **Price Feed** → Use `all_mids()` every second for real-time prices
2. **Entry Signals** → Use `candle_snapshot()` for technical analysis
3. **Risk Management** → Use `user_state()` to monitor margin
4. **Trade Execution** → Use `l2_book()` to calculate slippage, then `exchange.order()`
5. **Performance** → Use `user_fills()` to analyze execution quality
6. **Funding Arbitrage** → Use `predicted_fundings()` to factor in funding

---

## SDK Result Handling

All SDK methods return `Result[T, E]` type. Handle like this:

```python
result = await info.user_state(address=WALLET)

if result.is_ok():
    data = result.unwrap()
    # Use data
else:
    error = result.unwrap_err()
    # Handle error
```

---

## Summary

Your Hyperliquid SDK gives you access to:
- ✅ Real-time prices for 505+ trading pairs
- ✅ Live order books with bid/ask depth
- ✅ Complete trade execution history (223 fills)
- ✅ Full order history (1030 orders)
- ✅ Account balance and margin usage
- ✅ Predicted funding rates for all perpetuals
- ✅ Historical OHLCV data for any timeframe
- ✅ Trading capabilities (place/cancel/modify orders)

Everything needed to build a professional trading bot! 🚀
