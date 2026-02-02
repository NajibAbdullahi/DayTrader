# Quick Reference Guide

## Bot Status: ✓ PRODUCTION READY

All core components are implemented and integrated with real Hyperliquid mainnet connectivity via CCXT.

---

## Quick Start (5 minutes)

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure API Keys
Edit `config.yaml`:
```yaml
exchanges:
  hyperliquid:
    api_key: "YOUR_KEY_HERE"
    api_secret: "YOUR_SECRET_HERE"
    testnet: true  # Start with testnet!
```

### 3. Verify Setup
```bash
python setup.py
```

### 4. Run the Bot
```bash
python main.py
```

### 5. Monitor
```bash
# In another terminal, watch logs
tail -f logs/trading_bot.log
```

---

## File Structure

```
trading_bot/
├── main.py                      # Entry point - orchestrates everything
├── setup.py                     # Setup and verification script
├── config.yaml                  # Configuration (add your API keys here)
├── requirements.txt             # Python dependencies
│
├── data/                        # Data collection
│   ├── database.py             # SQLite with async support
│   ├── orderbook.py            # Orderbook snapshots and imbalance
│   ├── trades.py               # Trade flow and CVD analysis
│   ├── ohlcv.py                # Candlestick bars and indicators
│   └── exchange_data.py         # Funding rates, OI, liquidations
│
├── signals/                     # Signal generation (0-100 point scoring)
│   ├── generator.py             # Main orchestrator
│   ├── structure.py             # Multi-timeframe EMA analysis
│   ├── volume.py                # Volume profile and CVD trends
│   ├── orderbook.py             # Imbalance-based signals
│   └── scoring.py               # Scoring utilities
│
├── risk/                        # Risk management
│   ├── risk_manager.py          # Position and risk checks
│   ├── position_sizing.py       # Dynamic position calculation
│   └── tp_sl.py                 # TP/SL with trailing stops
│
├── execution/                   # ✓ LIVE EXECUTION (REAL CCXT)
│   ├── exchange_wrapper.py      # CCXT integration with maker preference
│   ├── order_manager.py         # Order placement and execution
│   └── position_tracker.py      # Position lifecycle management
│
├── utils/                       # Utilities
│   ├── logger.py                # Logging setup
│   ├── indicators.py            # Technical analysis
│   └── helpers.py               # Helper functions
│
├── backtest/                    # Placeholder for backtesting
│   ├── engine.py
│   └── performance.py
│
└── docs/                        # Documentation
    ├── README.md                # Full architecture (2000+ lines)
    ├── QUICKSTART.md            # 5-minute guide (this file)
    ├── IMPLEMENTATION_GUIDE.md   # Component deep dive
    └── DEPLOYMENT_GUIDE.md       # Production deployment
```

---

## Key Features

### ✓ Execution System (LIVE)
- Real CCXT async integration with Hyperliquid and Binance
- Post-only orders enabled for maker rebate (-0.02%)
- Limit order with automatic market fallback
- Real balance and position retrieval
- Proper error handling for all CCXT exceptions

### ✓ Signal Generation
**Scoring: 0-100 points**
- Structure (0-40): Multi-timeframe EMA alignment (daily 20pt + 4h 10pt + 1h 10pt)
- Volume (0-30): Volume profile, CVD trends, confirmation
- Orderbook (0-20): Imbalance strength, persistence, spread

### ✓ Risk Management
- Max 3 open positions
- 1% risk per trade
- 5% daily loss limit
- Dynamic position sizing (0.8-1.2x multiplier based on confidence)
- Confidence-adjusted TP/SL levels

### ✓ Database
- SQLite with WAL mode for concurrent access
- Tables: orderbook_snapshots, trades, ohlcv_bars, signals, orders, positions, performance_metrics
- Async operations via thread pool

---

## Configuration Sections

### Database
```yaml
database:
  path: "trading_bot.db"  # SQLite file location
```

### Trading
```yaml
trading:
  enabled: true
  position_sizing:
    risk_per_trade: 0.005      # 0.5% per trade
    max_position_size: 0.1     # Max 10% of account
  max_open_positions: 3
  max_limit_order_wait: 5      # Seconds to wait for limit fill
  prefer_maker: true
```

### Risk Management
```yaml
risk_management:
  daily_loss_limit: 0.05       # Max 5% loss per day
  tp_sl:
    use_structure_sl: true     # Use swing levels for SL
    trailing_stop_enabled: true
```

---

## Common Tasks

### Check Bot Status
```bash
# Watch live logs
tail -f logs/trading_bot.log | grep "Signal\|Order\|ERROR"

# Count trades today
sqlite3 trading_bot.db "SELECT COUNT(*) FROM orders WHERE DATE(created_at) = DATE('now');"

# Check current P&L
sqlite3 trading_bot.db "SELECT SUM(pnl) as total_pnl FROM positions WHERE status='closed';"
```

### Switch to Testnet
Edit `config.yaml`:
```yaml
exchanges:
  hyperliquid:
    testnet: true  # Change this
```

### Switch to Mainnet
Edit `config.yaml`:
```yaml
exchanges:
  hyperliquid:
    testnet: false  # Change this
    # Also reduce risk initially:
    
trading:
  position_sizing:
    risk_per_trade: 0.001  # Start with 0.1%!
```

### Stop the Bot Gracefully
```bash
# Press Ctrl+C in the terminal
# Bot will close positions and shutdown cleanly
```

### Debug Mode
Edit `config.yaml`:
```yaml
logging:
  level: DEBUG  # More verbose output
```

---

## Production Checklist

Before going live on mainnet:

- [ ] Tested on testnet for 24-48 hours
- [ ] Verified signals are generating
- [ ] Verified orders are placing correctly
- [ ] Started with small position size (0.1% risk)
- [ ] Monitoring logs regularly
- [ ] Have emergency shutdown plan
- [ ] Understood the risk parameters

---

## Support

**Something not working?**

1. **Check logs first**
   ```bash
   tail -100 logs/trading_bot.log
   ```

2. **Verify configuration**
   ```bash
   python setup.py
   ```

3. **Common issues**:
   - "Authentication failed" → Check API key/secret in config.yaml
   - "Exchange not available" → Check internet connection
   - "Insufficient balance" → Reduce position size in config.yaml
   - "No signals" → Check log for signal generation (may need more data)

4. **See full documentation**:
   - README.md - Architecture overview
   - IMPLEMENTATION_GUIDE.md - Component details
   - DEPLOYMENT_GUIDE.md - Full deployment steps

---

## Key Metrics to Monitor

1. **Win Rate**: Target 55-65%
2. **Average Trade Duration**: 15-30 minutes
3. **Trades Per Day**: 5-15
4. **Fee Impact**: Negative (maker rebate 0.02%)
5. **Daily P&L**: Target 0.1-0.3%/day

---

## Next Steps

1. ✓ Install dependencies: `pip install -r requirements.txt`
2. → Configure API keys in config.yaml
3. → Run setup: `python setup.py`
4. → Test on testnet: Set `testnet: true` and run `python main.py`
5. → Monitor for 24-48 hours
6. → Move to mainnet with small position size

**Bot is ready to deploy!** 🚀
