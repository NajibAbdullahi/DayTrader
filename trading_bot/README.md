# Cryptocurrency Trading Bot

A sophisticated, production-ready trading bot for automated cryptocurrency trading across Hyperliquid and Binance exchanges using CCXT.

## Features

### Core Architecture
- **Modular Design**: Separate components for data collection, signal generation, risk management, and execution
- **Async/Await Throughout**: Handles multiple exchanges and websocket streams simultaneously
- **Configuration-Driven**: YAML-based configuration for all parameters
- **Comprehensive Logging**: Rotating file handlers and console output
- **Database Storage**: SQLite (development) or TimescaleDB (production)

### Data Collection Layer

#### Order Book Analysis
- Real-time L2 order book updates via WebSocket
- Local order book state management (top 20 levels)
- **Imbalance Metrics** (calculated every second):
  - Simple bid-ask imbalance
  - Depth-weighted imbalance (top 5, 10, 20 levels)
  - Exponential decay imbalance (λ=0.005)
  - Spread and spread volatility
  - Order book depth changes

#### Trade Flow Analysis
- Real-time trade data via WebSocket
- Aggressor side identification (taker buy vs sell)
- **Cumulative Volume Delta (CVD)** for multiple timeframes:
  - 1-minute CVD
  - 5-minute CVD
  - 15-minute CVD
  - 1-hour CVD
- Volume-weighted average price analysis

#### OHLCV Data (Multiple Timeframes)
- REST API polling + WebSocket when available
- **Supported Timeframes**: 1m, 5m, 15m, 1h, 4h, 1d
- **Technical Indicators**:
  - EMAs: 8, 21, 55, 200 periods
  - Volume Profile: POC, VAH, VAL
  - RSI (14-period)
  - ATR (14-period)
  - Bollinger Bands (20, 2)
  - Volume ratio vs average

#### Exchange-Specific Data
- Funding rates (perpetual futures, updated every 5 min for Hyperliquid)
- Open Interest (1-minute updates)
- Liquidation levels
- Index price vs mark price divergence

### Signal Generation System

**Comprehensive Scoring (0-100 points)**:

#### 1. Structure Score (0-40 points)
- Daily trend alignment (0-20 points)
- 4H trend confirmation (0-10 points)
- 1H momentum (0-10 points)
- Based on EMA alignments (8, 21, 55, 200)

#### 2. Volume Score (0-30 points)
- Volume Profile position (0-15 points)
  - Below VAL: 0 points
  - In value area: 10 points
  - Above VAH: 15 points
- CVD trend (0-10 points)
  - Both 15m and 1h positive/negative: 10 points
  - Either positive/negative: 5 points
- Volume confirmation (0-5 points)
  - Volume > 1.3x average: 5 points

#### 3. Order Book Score (0-20 points)
- Imbalance strength (0-10 points)
  - Strong (>0.6): 10 points
  - Moderate (>0.4): 5 points
- Imbalance persistence (0-5 points)
  - Correlation >0.7: 5 points
  - Correlation >0.5: 3 points
- Spread condition (0-5 points)
  - Tighter than average: 5 points

#### 4. Risk Score (0-10 points - optional)
- Funding rate check
- Proximity to resistance
- Market hours adjustment

**Entry Conditions**:
- Minimum score: 70/100 (configurable)
- Direction agreement from multiple components
- Confidence calculation based on total score
- High confidence threshold: 0.85+

### Risk Management

#### Position Sizing
```
Risk Amount = Account Equity × Risk Per Trade %
Position Size = Risk Amount / (Entry Price × Risk %)
Adjusted Size = Position Size × Confidence
```

Features:
- Fixed risk per trade (default: 1%)
- Confidence-based adjustment
- Leverage support with safety caps
- Exchange-specific limits compliance

#### Stop Loss & Take Profit
**Stop Loss Strategy**:
1. Primary: Structure-based (swing levels)
2. Backup: ATR-based (1.5 × ATR)
3. Minimum: 0.3% distance
4. Adjusted for confidence levels

**Take Profit Allocation**:
- TP1 @ 1.5R (40% of position)
- TP2 @ 3R (40% of position)
- TP3 @ 5R+ (20% of position)
- Adjusted by confidence multiplier (0.8x to 1.2x)

**Trailing Stop Logic**:
- Once TP1 hit: Move stop to breakeven
- Once TP2 hit: Trail stop by 1 ATR behind highest/lowest
- Never move stop against position

#### Risk Limits
- Maximum open positions (default: 3)
- Daily loss limit (default: 5%)
- Maximum leverage cap (50% of account)

### Order Execution

#### Maker Preference Strategy
**Goal**: Maximize rebates, minimize fees
- **Hyperliquid**: Maker rebate -0.002%, taker 0.025%
- **Binance**: Maker 0.01%, taker 0.04%

**Execution Algorithm**:
- High confidence (>0.85): Limit order inside spread
- Medium confidence (>0.75): Limit at mid-price
- Low confidence: Market order

#### Smart Order Execution
- Limit orders with timeout and fallback to market
- Price chasing logic if market moves >0.2%
- Automatic market order after 5-second timeout

#### Hyperliquid Optimizations
- Post-only orders enabled by default
- Lower latency for maker fills
- Native L2 orderbook support
- 8-hour funding rate caching
- Better liquidation level visibility

### Database

**SQLite (Development)**:
- Automatic table creation with proper indexes
- WAL mode for better concurrency
- PRAGMA optimizations

**Stored Data**:
- Order book snapshots
- Trade data (real-time)
- OHLCV bars (all timeframes)
- Exchange data (funding, OI, liquidations)
- Signals (scoring details)
- Orders (placed orders)
- Positions (open/closed)
- Performance metrics

## Project Structure

```
trading_bot/
├── main.py                 # Entry point
├── config.yaml            # Configuration
├── requirements.txt       # Dependencies
│
├── data/                  # Data Collection Layer
│   ├── database.py        # SQLite/TimescaleDB manager
│   ├── orderbook.py       # Order book management
│   ├── trades.py          # Trade flow & CVD
│   ├── ohlcv.py           # OHLCV & indicators
│   └── exchange_data.py   # Funding rates, OI, etc.
│
├── signals/               # Signal Generation
│   ├── generator.py       # Main orchestrator
│   ├── structure.py       # Multi-timeframe analysis
│   ├── volume.py          # Volume profile & CVD
│   ├── orderbook.py       # Order book analysis
│   └── scoring.py         # Scoring utilities
│
├── risk/                  # Risk Management
│   ├── risk_manager.py    # Main orchestrator
│   ├── position_sizing.py # Position size calculation
│   └── tp_sl.py           # TP/SL & trailing stops
│
├── execution/             # Order Execution
│   ├── order_manager.py   # Main orchestrator
│   ├── exchange_wrapper.py # CCXT wrapper
│   └── position_tracker.py # Position tracking
│
├── backtest/              # Backtesting
│   ├── engine.py          # Backtest engine
│   └── performance.py     # Analytics
│
└── utils/                 # Utilities
    ├── logger.py          # Logging setup
    ├── indicators.py      # Technical indicators
    └── helpers.py         # Helper functions
```

## Configuration

### Basic Setup (config.yaml)

```yaml
exchanges:
  binance:
    enabled: true
    api_key: "your_api_key"
    api_secret: "your_secret"
    symbols: [BTCUSDT, ETHUSDT]
    maker_fee: 0.0001
    taker_fee: 0.0004

  hyperliquid:
    enabled: true
    api_key: "your_api_key"
    api_secret: "your_secret"
    symbols: [BTC-PERP, ETH-PERP, HYPE-PERP]
    maker_fee: -0.00002  # Rebate!
    taker_fee: 0.00025
    use_post_only: true

trading:
  risk_per_trade: 0.01  # 1% of account
  max_open_positions: 3
  max_daily_loss: 0.05  # 5%
  min_signal_score: 70
  high_confidence_threshold: 0.85
  prefer_maker: true
  max_limit_order_wait: 5

database:
  type: sqlite
  path: "trading_bot.db"

logging:
  level: INFO
  file: "logs/trading_bot.log"
```

## Installation & Setup

### Phase 1: Development Setup

```bash
# Clone repository
cd trading_bot

# Install dependencies
pip install -r requirements.txt

# Configure API keys
nano config.yaml

# Run bot with testnet
python main.py
```

### Phase 2: Testing

```bash
# Start with paper trading on testnet
# Monitor signals and position management
# Verify risk calculations and execution
```

### Phase 3: Production Deployment

1. **Pre-deployment checks**:
   - Paper trade for 2 weeks minimum
   - Backtest on 3+ months of data
   - Verify all risk limits
   - Test failover/restart procedures

2. **Gradual rollout**:
   - Start with minimum position sizes
   - Monitor P&L and execution quality
   - Scale up gradually based on performance

## Usage

### Starting the Bot

```bash
python main.py
```

The bot will:
1. Load configuration
2. Initialize all components
3. Start data collection
4. Begin signal generation
5. Monitor and manage positions
6. Log all activities

### Monitoring

**Log File**: `logs/trading_bot.log`
- Signal generation events
- Order execution details
- Position updates
- Error logs

**Database Queries**:
```sql
-- Recent signals
SELECT * FROM signals ORDER BY timestamp DESC LIMIT 10;

-- Open positions
SELECT * FROM positions WHERE status = 'open';

-- Today's P&L
SELECT SUM(realized_pnl) FROM positions WHERE DATE(closed_at) = DATE('now');
```

### Graceful Shutdown

- Press Ctrl+C to initiate shutdown
- Bot will:
  - Stop accepting new signals
  - Close all positions at market
  - Shutdown gracefully
  - Save all data to database

## Advanced Features

### Hyperliquid-Specific Optimizations

1. **Maker Rebate Maximization**:
   - Post-only orders enabled
   - Limit orders prioritized
   - Rebate accumulation tracking

2. **Funding Rate Management**:
   - Cache 8-hour funding rates
   - Consider in risk scoring
   - Alert on extreme rates (>8%)

3. **Native Token (HYPE)**:
   - Dedicated perpetual pair
   - Full trading support
   - Liquidation monitoring

### Binance Integration

1. **Dual Exchange Strategy**:
   - Different symbols per exchange
   - Independent signal generation
   - Position correlation tracking

2. **Leverage Support**:
   - Up to 20x on Binance
   - Safety caps enforced
   - Liquidation protection

## Performance Metrics

**Key Metrics Tracked**:
- Win rate
- Profit factor
- Average R-multiple per trade
- Maximum drawdown
- Sharpe ratio
- Daily P&L

**Stored in database for analysis**

## API Reference

### Data Managers

```python
# Order book
imbalance = await orderbook_manager.get_orderbook_imbalance(
    exchange='hyperliquid',
    symbol='BTC-PERP',
    depth=20
)

# Trades & CVD
cvd = trade_manager.get_cvd(exchange, symbol, '1h')

# OHLCV
bars = ohlcv_manager.get_recent_bars(exchange, symbol, '1h', limit=100)

# Exchange data
funding = exchange_data_manager.get_funding_rate(exchange, symbol)
```

### Risk Management

```python
# Position sizing
size = await position_sizer.calculate(
    account_equity=100000,
    risk_per_trade=0.01,
    entry_price=50000,
    stop_loss_distance=1500,
    confidence=0.85
)

# TP/SL calculation
tp_sl = await dynamic_tp_sl.calculate(
    entry_price=50000,
    direction='LONG',
    confidence=0.85,
    atr=500,
    swing_high=52000,
    swing_low=48000
)
```

## Troubleshooting

### High Slippage on Execution
- Reduce position size
- Increase wait time for limit orders
- Reduce confidence threshold

### Missing Data
- Check websocket connections
- Verify API credentials
- Check rate limits
- Review logs for errors

### Signals Not Generating
- Check minimum score threshold
- Review individual component scores
- Check data availability
- Verify timeframe configuration

## Dependencies

- **CCXT**: Exchange connectivity
- **NumPy/Pandas**: Data processing
- **TA**: Technical analysis
- **WebSockets**: Real-time data
- **AIOhttp**: Async HTTP
- **PyYAML**: Configuration
- **SQLite3**: Database (built-in)

## License

Proprietary - For Personal Use Only

## Disclaimer

This bot is provided for educational purposes. Cryptocurrency trading involves substantial risk of loss. Always:
- Start with testnet/paper trading
- Use stop losses
- Risk only what you can afford to lose
- Monitor the bot regularly
- Understand all strategies before deploying

## Support & Documentation

- See README files in each module
- Check config.yaml for all parameters
- Review logs for detailed error messages
- Database schema comments for data structure

---

## Next Steps

1. **Phase 1**: Configure and test data collection
2. **Phase 2**: Verify signal generation
3. **Phase 3**: Test risk management
4. **Phase 4**: Paper trade execution
5. **Phase 5**: Production deployment with monitoring