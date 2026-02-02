"""
COMPLETE HYPERLIQUID SDK DATA INVENTORY FOR TRADING BOT
========================================================

This document shows ALL data available from Hyperliquid SDK that your trading bot can use.

Generated from actual SDK calls with your account.
"""

print("""
╔════════════════════════════════════════════════════════════════════════════════════════════╗
║                   HYPERLIQUID SDK - COMPLETE DATA SOURCES FOR BOT                         ║
╚════════════════════════════════════════════════════════════════════════════════════════════╝


1. ACCOUNT & BALANCE DATA
────────────────────────────────────────────────────────────────────────────────────────────
📍 Method: info.user_state(address)

Fields Available:
  ✓ marginSummary
      └─ accountValue: Total account value in USD
      └─ totalNtlPos: Total notional position value
      └─ totalRawUsd: Total raw USD value
      └─ totalMarginUsed: Margin currently in use

  ✓ crossMarginSummary
      └─ accountValue: Cross margin account value
      └─ totalNtlPos: Cross margin total position
      └─ totalRawUsd: Cross margin raw USD
      └─ totalMarginUsed: Cross margin used

  ✓ crossMaintenanceMarginUsed: Maintenance margin required

  ✓ withdrawable: Amount available to withdraw

  ✓ assetPositions: List of current positions (currently empty in your account)

  ✓ time: Timestamp of state

Data from Your Account:
  Total Account Value: $40.25 USD
  Withdrawable: $40.25 USD
  Current Positions: None (0 open)


2. OPEN ORDERS
────────────────────────────────────────────────────────────────────────────────────────────
📍 Method: info.user_open_orders(address)

Returns: List of currently open orders

Order Fields:
  ✓ order           - Order details and parameters
  ✓ status          - Order status
  ✓ statusTimestamp - When status was updated

Your Account: 0 open orders


3. TRADE FILLS / EXECUTION HISTORY
────────────────────────────────────────────────────────────────────────────────────────────
📍 Method: info.user_fills(address)

Returns: Historical list of all trade fills/executions

Fill Fields:
  ✓ coin         - Trading pair (e.g., "BTC", "HYPE")
  ✓ px           - Execution price
  ✓ sz           - Size/quantity filled
  ✓ side         - Buy (B) or Sell (S)
  ✓ time         - Execution timestamp
  ✓ startPosition - Starting position size
  ✓ dir          - Direction (U/D for up/down)
  ✓ closedPnl    - Closed P&L from this trade
  ✓ hash         - Transaction hash
  ✓ oid          - Order ID
  ✓ crossed      - Whether order crossed the spread
  ✓ fee          - Trading fee paid
  ✓ tid          - Trade ID
  ✓ feeToken     - Token used for fee payment
  ✓ twapId       - TWAP order ID if applicable

Your Account: 223 total fills
  Most Recent Trade:
    - Coin: HYPE
    - Price: 27.315
    - Size: 0.55
    - Side: Buy
    - Fee: 0.002163


4. HISTORICAL ORDERS
────────────────────────────────────────────────────────────────────────────────────────────
📍 Method: info.user_historical_orders(address)

Returns: Complete list of all orders (filled, cancelled, etc.)

Order Fields:
  ✓ order    - Order specification
  ✓ status   - Final order status
  ✓ statusTimestamp - When order reached this status

Your Account: 1030 total orders


5. TRADING FEES & STATISTICS
────────────────────────────────────────────────────────────────────────────────────────────
📍 Method: info.user_fees(address)

Returns: Detailed fee structure and personal statistics

Your Fee Tiers:
  ✓ userCrossRate: 0.045% (0.00045)
  ✓ userAddRate: 0.015% (0.00015)
  ✓ userSpotCrossRate: 0.07% (0.0007)
  ✓ userSpotAddRate: 0.04% (0.0004)
  ✓ activeReferralDiscount: 4% (0.04)

Available Tier Benefits:
  - VIP tiers with volume-based discounts up to 0.024% for cross
  - Maker rebates up to -0.00003%
  - Staking discounts up to 0.4%

Daily Volume History:
  - Available for: Last 15 days (2026-01-19 to 2026-02-02)
  - Fields: userCross, userAdd, exchange total volume


6. REAL-TIME MARKET PRICES
────────────────────────────────────────────────────────────────────────────────────────────
📍 Method: info.all_mids()

Returns: Current mid prices for ALL 505 trading instruments

Sample Symbols Available: 505 total
  0G, 2Z, @1, @10, @100, ... BTC, ETH, SOL, etc.

Price Format: Mid price (bid+ask)/2 for each symbol

Your Bot Can: Use this for real-time price lookups


7. ORDER BOOK (LEVEL 2)
────────────────────────────────────────────────────────────────────────────────────────────
📍 Method: info.l2_book(ticker)

Returns: Order book with bid and ask levels for a specific asset

Parameters: ticker (e.g., "BTC", "ETH")

Order Book Data:
  ✓ bids: List of [price, size] for each bid level
  ✓ asks: List of [price, size] for each ask level

Sample BTC Order Book:
  Top Bid: Price × Size
  Top Ask: Price × Size
  ... (multiple levels available)


8. OHLCV CANDLES (Historical Bars)
────────────────────────────────────────────────────────────────────────────────────────────
📍 Method: info.candle_snapshot(coin, interval, start_time, end_time)

Returns: Historical OHLCV data for technical analysis

Parameters:
  ✓ coin: Trading pair (e.g., "BTC")
  ✓ interval: "1m", "5m", "15m", "1h", "4h", "1d"
  ✓ start_time: Millisecond timestamp (start)
  ✓ end_time: Millisecond timestamp (end)

Candle Fields:
  ✓ t: Timestamp
  ✓ o: Open price
  ✓ h: High price
  ✓ l: Low price
  ✓ c: Close price
  ✓ v: Volume

Your Bot Can: Fetch 1-hour BTC candles for the last hour


9. MARKET METADATA - PERPETUALS
────────────────────────────────────────────────────────────────────────────────────────────
📍 Method: info.perpetual_meta()

Returns: Metadata for all perpetual futures markets

Available Information:
  ✓ Market parameters and limits
  ✓ Trading requirements
  ✓ Leverage information
  ✓ Maintenance margin rates


10. MARKET METADATA - SPOT
────────────────────────────────────────────────────────────────────────────────────────────
📍 Method: info.spot_meta()

Returns: Metadata for all spot markets

Available Information:
  ✓ Spot market configuration
  ✓ Trading rules for spot pairs


11. PREDICTED FUNDING RATES
────────────────────────────────────────────────────────────────────────────────────────────
📍 Method: info.predicted_fundings()

Returns: Next predicted funding rates for ALL perpetuals

Funding Data:
  ✓ coin: Trading pair
  ✓ fundingRate: Predicted funding rate %
  ✓ time: Time of prediction

Your Bot Can: Use for funding rate-aware trading decisions


12. REFERRAL DATA
────────────────────────────────────────────────────────────────────────────────────────────
📍 Method: info.user_referral(address)

Returns: Referral program data for your account

Available Data:
  ✓ Referral link/code
  ✓ Referred users
  ✓ Referral earnings
  ✓ Discount benefits


13. VAULT EQUITIES
────────────────────────────────────────────────────────────────────────────────────────────
📍 Method: info.user_vault_equities(address)

Returns: Your equity in any vault positions

Available Data:
  ✓ Vault holdings
  ✓ Vault equity values


14. EXCHANGE TRADING METHODS
────────────────────────────────────────────────────────────────────────────────────────────
📍 Object: exchange (Exchange client instance)

Available Trading Methods:
  ✓ exchange.order()       - Place new orders
  ✓ exchange.cancel()      - Cancel open orders
  ✓ exchange.modify()      - Modify existing orders
  ✓ exchange.batch_modify() - Modify multiple orders at once


═════════════════════════════════════════════════════════════════════════════════════════════

SUMMARY: WHAT YOUR BOT CAN ACCESS
──────────────────────────────────────────────────────────────────────────────────────────

REAL-TIME MARKET DATA:
  • Current prices for 505+ trading pairs
  • Live order books (bid/ask levels)
  • Current funding rates (predicted)
  • Market metadata and parameters

YOUR ACCOUNT DATA:
  • Account balance and margin usage ($40.25)
  • Open positions (currently 0)
  • Open orders (currently 0)
  • Withdrawable amount ($40.25)

HISTORICAL DATA:
  • 223 past trade fills
  • 1030 historical orders
  • OHLCV candles for any timeframe
  • Funding rate history
  • Daily trading volume

TRADING CAPABILITIES:
  • Place market/limit orders
  • Cancel orders
  • Modify existing orders
  • Batch operations

STATISTICS:
  • Trading fees and tier benefits
  • Volume history (daily)
  • Referral data
  • Vault holdings


═════════════════════════════════════════════════════════════════════════════════════════════

USE CASES FOR YOUR BOT:
──────────────────────────────────────────────────────────────────────────────────────────

1. PRICE MONITORING
   Use: all_mids() → Check any symbol price anytime

2. ENTRY SIGNALS
   Use: candle_snapshot() → Analyze OHLCV for technical signals
   Use: predicted_fundings() → Factor in upcoming funding

3. ORDER PLACEMENT
   Use: l2_book() → Check spread before placing orders
   Use: exchange.order() → Execute trades

4. RISK MANAGEMENT
   Use: user_state() → Monitor margin usage
   Use: user_open_orders() → Track position exposure

5. PERFORMANCE TRACKING
   Use: user_fills() → Analyze execution quality
   Use: user_fees() → Track trading costs

═════════════════════════════════════════════════════════════════════════════════════════════
""")
