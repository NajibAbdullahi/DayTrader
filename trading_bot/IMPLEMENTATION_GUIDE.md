# Implementation Guide: Cryptocurrency Trading Bot

Complete step-by-step implementation guide for building and deploying the trading bot.

## Phase 1: Project Setup & Data Collection (Week 1-2)

### Step 1.1: Environment Setup

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install ccxt asyncio numpy pandas ta websockets aiohttp pyyaml

# Create project structure
mkdir -p trading_bot/{data,signals,risk,execution,backtest,utils,logs}
```

### Step 1.2: Configure API Credentials

Edit `config.yaml`:
```yaml
exchanges:
  hyperliquid:
    enabled: true
    api_key: "your_hyperliquid_api_key"
    api_secret: "your_hyperliquid_api_secret"
    testnet: true  # Start with testnet!
    symbols: [BTC-PERP, ETH-PERP]

  binance:
    enabled: false  # Enable after Hyperliquid works
    api_key: "your_binance_api_key"
    api_secret: "your_binance_api_secret"
    testnet: true
    symbols: [BTCUSDT, ETHUSDT]
```

**Important**: Use testnet initially!

### Step 1.3: Implement Order Book Data Collection

File: `data/orderbook.py` - Implementation priorities:

1. **WebSocket Connection**:
```python
async def _connect_websocket(self, exchange_name):
    """Connect to exchange order book websocket"""
    # For Hyperliquid:
    # URL: wss://api.hyperliquid.xyz/ws
    # Subscribe to L2 updates for BTC-PERP, ETH-PERP
    
    # For Binance:
    # URL: wss://stream.binance.com:9443/ws
    # Subscribe to <symbol>@depth@100ms
```

2. **Maintain Local Order Book**:
```python
def _update_orderbook(self, snapshot):
    """Update local orderbook from websocket data"""
    self.orderbooks[exchange][symbol] = {
        'bids': snapshot['bids'][:20],
        'asks': snapshot['asks'][:20],
        'timestamp': time.time()
    }
```

3. **Calculate Metrics Every Second**:
```python
async def _calculate_metrics(self):
    """Calculate imbalance metrics"""
    while self.running:
        for exchange, symbols in self.orderbooks.items():
            for symbol, orderbook in symbols.items():
                metrics = self.get_orderbook_imbalance(exchange, symbol, 20)
                await self.db_manager.store_orderbook_snapshot(...)
        await asyncio.sleep(1)
```

### Step 1.4: Implement Trade Data Collection

File: `data/trades.py` - Focus areas:

1. **Trade Stream Parsing**:
```python
async def _on_trade_message(self, msg):
    """Handle incoming trade"""
    # Parse exchange-specific format
    trade = {
        'timestamp': msg['ts'],
        'price': float(msg['px']),
        'size': float(msg['sz']),
        'side': 'buy' if msg['side'] == 'A' else 'sell'
    }
    self.add_trade(exchange, symbol, trade)
```

2. **CVD Calculation**:
```python
def _update_cvd(self, trade):
    """Update CVD for all timeframes"""
    delta = 1 if trade['side'] == 'buy' else -1
    for tf in ['1m', '5m', '15m', '1h']:
        self.cvd_data[symbol][tf] += trade['size'] * delta
        # Reset on timeframe boundary
```

### Step 1.5: Implement OHLCV Collection

File: `data/ohlcv.py` - Key features:

1. **REST API Polling**:
```python
async def _fetch_ohlcv(self, exchange, symbol, timeframe):
    """Fetch OHLCV from exchange REST API"""
    # Use CCXT's fetch_ohlcv
    # Handle pagination for historical data
    # Store in database
```

2. **Indicator Calculation** (NumPy-based for speed):
```python
def _update_indicators(self, bars):
    """Calculate all indicators"""
    # Use numpy arrays for performance
    closes = np.array([bar['close'] for bar in bars])
    
    # EMAs
    for period in [8, 21, 55, 200]:
        ema = calculate_ema(closes, period)
    
    # RSI, ATR, Bollinger Bands
    # Store in circular buffers
```

### Step 1.6: Database Schema Testing

```bash
# Test database initialization
python -c "
from data.database import DatabaseManager
import asyncio

async def test():
    db = DatabaseManager({'database': {'path': 'test.db'}})
    await db.initialize()
    print('Database initialized successfully')

asyncio.run(test())
"
```

**Verify tables created**:
```sql
sqlite3 trading_bot.db ".tables"
```

### Step 1.7: Testing Data Collection

Create test script:
```python
# test_data_collection.py
import asyncio
from data.orderbook import OrderBookManager
from data.trades import TradeManager
from data.ohlcv import OHLCVManager

async def test_collection():
    # Initialize managers
    # Verify data is being collected
    # Check database entries
    # Monitor websocket connections
    pass

asyncio.run(test_collection())
```

**What to check**:
- ✅ Orderbook snapshots every second
- ✅ Trade data flowing in real-time
- ✅ OHLCV bars updating
- ✅ No data gaps
- ✅ Correct timestamps

---

## Phase 2: Signal Generation (Week 2-3)

### Step 2.1: Structure Analysis

File: `signals/structure.py`:

```python
async def analyze(self, exchange, symbol):
    """Complete structure analysis"""
    # Get OHLCV bars for daily, 4h, 1h
    daily_bars = await self._get_bars(symbol, '1d', lookback=200)
    h4_bars = await self._get_bars(symbol, '4h', lookback=100)
    h1_bars = await self._get_bars(symbol, '1h', lookback=50)
    
    # Calculate EMAs
    daily_ema_200 = calculate_ema(daily_bars[-200:], 200)
    daily_ema_55 = calculate_ema(daily_bars[-55:], 55)
    # ... etc
    
    # Score structure
    score = self._calculate_structure_score(...)
    return score
```

**Testing**:
```bash
# Generate test signals
python -c "
from signals.structure import StructureAnalyzer
import asyncio

async def test():
    analyzer = StructureAnalyzer(config, db)
    score = await analyzer.analyze('hyperliquid', 'BTC-PERP')
    print(f'Structure Score: {score}')

asyncio.run(test())
"
```

### Step 2.2: Volume Analysis

File: `signals/volume.py`:

```python
async def analyze(self, exchange, symbol):
    """Volume analysis with CVD"""
    # Get volume profile
    vp = await self._analyze_volume_profile(exchange, symbol)
    
    # Get CVD trends
    cvd_15m = trade_manager.get_cvd(exchange, symbol, '15m')
    cvd_1h = trade_manager.get_cvd(exchange, symbol, '1h')
    
    # Score
    score = self._calculate_volume_score(vp, cvd_15m, cvd_1h)
    return score
```

### Step 2.3: Order Book Imbalance

File: `signals/orderbook.py`:

```python
async def analyze(self, exchange, symbol):
    """Order book imbalance analysis"""
    # Get imbalance metrics
    imbalance = await self._analyze_imbalance(exchange, symbol)
    
    # Check persistence (correlation over time)
    persistence = await self._get_imbalance_persistence(
        exchange, symbol
    )
    
    # Score
    score = self._calculate_orderbook_score(imbalance, persistence)
    return score
```

### Step 2.4: Combined Signal Generation

File: `signals/generator.py`:

```python
async def generate_signals(self):
    """Generate signals for all symbols"""
    signals = []
    
    for exchange in enabled_exchanges:
        for symbol in symbols:
            structure = await structure_analyzer.analyze(...)
            volume = await volume_analyzer.analyze(...)
            orderbook = await orderbook_analyzer.analyze(...)
            
            # Combine scores
            total = structure['score'] + volume['score'] + orderbook['score']
            
            if total >= MIN_SCORE:
                signal = {
                    'direction': direction,
                    'confidence': total / 100,
                    'score': total,
                    'timestamp': time.time()
                }
                signals.append(signal)
    
    return signals
```

### Step 2.5: Signal Backtesting

Test signals against historical data:

```python
# Test signal quality
# - How many false signals?
# - What's the win rate?
# - Are scores predictive?

# If win rate < 50%, adjust thresholds
# If many whipsaws, increase min score
```

---

## Phase 3: Risk Management (Week 3-4)

### Step 3.1: Position Sizing

File: `risk/position_sizing.py`:

Test calculations:
```python
sizer = PositionSizer(config)

# Test case: Account = $100k, risk = 1%, entry = $50k, stop = $49k
size = await sizer.calculate(
    account_equity=100000,
    risk_per_trade=0.01,
    entry_price=50000,
    stop_loss_distance=1000,  # $1k from entry
    confidence=0.85
)

# Expected: (100k * 0.01) / (1000 / 50000) = 5 BTC
# Adjusted by confidence: 5 * 0.85 = 4.25 BTC
```

Verify:
- ✅ Size calculations correct
- ✅ Leverage properly applied
- ✅ Minimum sizes enforced
- ✅ Risk limits respected

### Step 3.2: Stop Loss & Take Profit

File: `risk/tp_sl.py`:

```python
calculator = DynamicTPSL(config)

tp_sl = await calculator.calculate(
    entry_price=50000,
    direction='LONG',
    confidence=0.85,
    atr=500,
    swing_high=52000,
    swing_low=48000
)

# Verify:
# - SL below swing low (structure-based)
# - TPs at proper R-multiples
# - All adjusted for confidence
# - Risk-reward ratio > 2:1
```

Test different scenarios:
- High confidence → Wider TPs
- Low confidence → Tighter SL
- Extreme ATR → Larger moves
- Swing levels near entry → Different SL

### Step 3.3: Risk Manager Integration

File: `risk/risk_manager.py`:

```python
rm = RiskManager(config, db)

# Test position opening checks
can_open = await rm.can_open_position(signal)
# Should check:
# - Max open positions not exceeded
# - Daily loss limit not hit
# - Risk per trade within limits

# Test position sizing
position_data = await rm.calculate_position_size(signal)
# Should return:
# - Position size
# - Account equity used
# - Risk amount
```

---

## Phase 4: Order Execution (Week 4-5)

### Step 4.1: Exchange Wrapper Setup

File: `execution/exchange_wrapper.py`:

```python
# Initialize CCXT
import ccxt

class ExchangeWrapper:
    def __init__(self, exchange_name, config):
        if exchange_name == 'hyperliquid':
            self.exchange = ccxt.hyperliquid({
                'apiKey': config['api_key'],
                'secret': config['api_secret'],
                'enableRateLimit': True
            })
        # ... similar for binance
```

Test API connections:
```bash
python -c "
from execution.exchange_wrapper import ExchangeWrapper
import asyncio

async def test():
    hl = ExchangeWrapper('hyperliquid', config)
    await hl.initialize()
    
    # Test basic calls
    price = await hl.get_current_price('BTC-PERP')
    print(f'BTC price: {price}')
    
    orderbook = await hl.get_orderbook('BTC-PERP')
    print(f'Orderbook spread: {orderbook[\"asks\"][0][0] - orderbook[\"bids\"][0][0]}')

asyncio.run(test())
"
```

### Step 4.2: Smart Order Execution

Implement maker preference logic:

```python
async def _execute_with_maker_preference(self, signal, size, current_price):
    """
    High confidence (>0.85): Place limit inside spread
    Medium confidence: Place at mid
    Low confidence: Market order
    """
    
    orderbook = await exchange.get_orderbook(symbol)
    bid = orderbook['bids'][0][0]
    ask = orderbook['asks'][0][0]
    spread = ask - bid
    
    if signal['confidence'] > 0.85:
        # Try to join the bid/ask slightly inside
        limit_price = bid + (spread * 0.3)
        order = await exchange.create_limit_order_with_fallback(
            symbol, 'buy', size, limit_price, timeout=5
        )
    else:
        # Market order
        order = await exchange.create_market_order(
            symbol, 'buy', size
        )
    
    return order
```

### Step 4.3: Position Tracking

File: `execution/position_tracker.py`:

```python
tracker = PositionTracker(config, db)

# Add position when opened
await tracker.add_position({
    'exchange': 'hyperliquid',
    'symbol': 'BTC-PERP',
    'side': 'long',
    'amount': 5.0,
    'entry_price': 50000,
    'stop_loss': 49000,
    'take_profits': {...}
})

# Update with current prices
await tracker.update_position_price(position_id, 50500)

# Close when TP/SL hit
await tracker.close_position(position_id, close_price)
```

### Step 4.4: Testnet Trading

```bash
# Run on testnet for 1 week
python main.py --mode testnet

# Monitor:
# - Order placement success
# - Fill rates
# - Slippage
# - P&L tracking
# - Position management
```

**Check metrics**:
- ✅ <5% rejection rate
- ✅ Average slippage <0.1%
- ✅ All positions close properly
- ✅ P&L calculations accurate

---

## Phase 5: Production Deployment (Week 5-6)

### Step 5.1: Pre-Production Checklist

```bash
□ Data collection stable for 7 days
□ 0 data gaps in database
□ Signal generation tested on 3 months historical data
□ Win rate > 50% on backtests
□ Paper trade for 2 weeks with no issues
□ Risk manager tested with edge cases
□ All error handling working
□ Logging comprehensive
□ Database backups configured
□ Kill switch implemented
□ Graceful shutdown tested
□ Monitor/alert system configured
```

### Step 5.2: Production Configuration

Update `config.yaml`:
```yaml
exchanges:
  hyperliquid:
    enabled: true
    testnet: false  # Live!
    symbols: [BTC-PERP, ETH-PERP, HYPE-PERP]

trading:
  risk_per_trade: 0.01  # Start conservative
  max_open_positions: 3
  max_daily_loss: 0.05
  min_signal_score: 75  # Higher threshold
  
database:
  type: sqlite
  path: "/data/trading_bot.db"  # Backed up location
```

### Step 5.3: Monitoring Setup

```python
# monitoring.py
async def monitor_health():
    """Monitor bot health and performance"""
    while running:
        # Check:
        # - Data freshness (latest orderbook age < 2s)
        # - Position counts
        # - Daily P&L
        # - Error rates
        # - Database size
        
        # Alert if issues
        if data_stale:
            alert("Data source disconnected")
        if daily_loss > max_daily_loss:
            alert("Daily loss limit hit - stopping trading")
        
        await asyncio.sleep(60)
```

### Step 5.4: Gradual Rollout

**Week 1**: Small position sizes
```yaml
risk_per_trade: 0.005  # 0.5% instead of 1%
max_open_positions: 1
```

Monitor:
- Real fill quality
- Actual execution costs
- System reliability
- Drawdown behavior

**Week 2**: Medium position sizes
```yaml
risk_per_trade: 0.01  # 1%
max_open_positions: 2
```

**Week 3+**: Full deployment
```yaml
risk_per_trade: 0.01
max_open_positions: 3
```

---

## Phase 6: Continuous Improvement

### Performance Analysis

Monthly review:
```sql
-- Win rate
SELECT COUNT(CASE WHEN realized_pnl > 0 THEN 1 END) * 100.0 / COUNT(*) 
FROM positions 
WHERE status = 'closed' AND DATE(closed_at) >= DATE('now', '-30 days');

-- Average R-multiple
SELECT AVG(realized_pnl / (entry_price - stop_loss)) 
FROM positions 
WHERE status = 'closed';

-- Drawdown
SELECT MIN(daily_pnl) FROM (
  SELECT DATE(timestamp), SUM(realized_pnl) as daily_pnl 
  FROM positions 
  GROUP BY DATE(timestamp)
);
```

### Signal Quality Optimization

If win rate drops:
1. Increase min_signal_score
2. Review losing trades for patterns
3. Adjust component weights
4. Check for market regime changes

### Risk Management Adjustment

Based on performance:
- If drawdown too high → Lower position size
- If returns insufficient → Increase risk per trade
- If too many stops hit → Adjust TP levels
- If not enough signals → Lower min score

---

## Troubleshooting Guide

### Issue: No data being collected

**Check**:
```bash
# Verify websocket connections
tail -f logs/trading_bot.log | grep websocket

# Check database tables populated
sqlite3 trading_bot.db "SELECT COUNT(*) FROM orderbook_snapshots WHERE DATE(created_at) = DATE('now');"

# Verify API keys
python -c "
from execution.exchange_wrapper import ExchangeWrapper
import asyncio
async def test():
    hl = ExchangeWrapper('hyperliquid', config)
    await hl.initialize()
asyncio.run(test())
"
```

### Issue: Signals too rare or too frequent

**Adjust in config.yaml**:
```yaml
trading:
  min_signal_score: 70  # Lower for more signals
  high_confidence_threshold: 0.80  # Lower threshold
```

### Issue: Slippage too high

**Solutions**:
1. Increase limit order wait time (5s → 10s)
2. Reduce position size
3. Use smaller symbols/more liquid pairs
4. Check order timing (avoid news times)

---

## Performance Targets

By week 8-12:

**Minimum targets**:
- Win rate: >55%
- Profit factor: >1.5
- Max drawdown: <5%
- Sharpe ratio: >1.0
- Monthly ROI: >5%

**Excellent targets**:
- Win rate: >60%
- Profit factor: >2.0
- Max drawdown: <3%
- Sharpe ratio: >2.0
- Monthly ROI: >10%

---

## Next Steps

1. **Week 1-2**: Execute Phase 1, test data collection
2. **Week 2-3**: Implement signal generation, backtest
3. **Week 3-4**: Build risk management, test calculations
4. **Week 4-5**: Execute orders on testnet
5. **Week 5-6**: Production deployment & monitoring
6. **Week 6-12**: Optimization & scale-up

Questions or issues? Review the relevant section above or check the code comments.