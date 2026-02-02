# Quick Start Guide

Get the trading bot up and running in 5 minutes.

## 1. Prerequisites

- Python 3.8+
- pip package manager
- API credentials for Hyperliquid or Binance
- ~500MB disk space

## 2. Installation (2 minutes)

```bash
# Navigate to trading_bot directory
cd c:\Users\NAJIB\Downloads\DayTrader\trading_bot

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

## 3. Configuration (1 minute)

Edit `config.yaml`:

```yaml
exchanges:
  hyperliquid:
    enabled: true
    api_key: "your_api_key_here"
    api_secret: "your_secret_here"
    testnet: true  # Important: Start with testnet!
    symbols: [BTC-PERP, ETH-PERP]
```

**Get API credentials**:
1. Go to https://hyperliquid.io
2. Account → API → Generate key
3. Copy API key and secret
4. Paste into config.yaml

## 4. Run the Bot (1 minute)

```bash
# Start the bot
python main.py

# You should see:
# [INFO] Configuration loaded from config.yaml
# [INFO] Initializing trading bot components...
# [INFO] Database initialized at trading_bot.db
# [INFO] Starting data collection...
# [INFO] Starting trading loop...
```

## 5. Monitor (1 minute)

Open another terminal:

```bash
# Watch logs in real-time
tail -f logs/trading_bot.log

# Or check database (PowerShell):
sqlite3 trading_bot.db "SELECT COUNT(*) FROM orderbook_snapshots;"
```

---

## Common Commands

### Check Bot Status

```bash
# See recent signals
sqlite3 trading_bot.db "SELECT symbol, direction, score, confidence FROM signals ORDER BY timestamp DESC LIMIT 10;"

# See open positions
sqlite3 trading_bot.db "SELECT symbol, side, amount, entry_price FROM positions WHERE status = 'open';"

# Today's P&L
sqlite3 trading_bot.db "SELECT SUM(realized_pnl) FROM positions WHERE DATE(closed_at) = DATE('now');"
```

### Stop the Bot

```bash
# Gracefully shutdown: Press Ctrl+C
# Bot will close all positions and save state
```

### Check Logs

```bash
# Last 50 lines
tail -50 logs/trading_bot.log

# Last 100 lines
tail -100 logs/trading_bot.log

# Search for errors
grep ERROR logs/trading_bot.log

# Search for signals
grep "signal" logs/trading_bot.log
```

---

## What to Expect (First 24 Hours)

**Hour 1**:
- ✅ Data collection starting
- ✅ Order book snapshots every 1 second
- ✅ Trades flowing in
- ✅ OHLCV bars updating

**Hour 1-6**:
- ✅ First signals generating
- ✅ Indicators calculating
- ✅ Database filling up

**Day 1**:
- ✅ 50+ signals generated
- ✅ Database has 100k+ orderbook snapshots
- ✅ All timeframes populated

---

## Troubleshooting

### Bot won't start
```bash
# Check Python version
python --version  # Should be 3.8+

# Check dependencies
pip list

# Reinstall requirements
pip install --upgrade -r requirements.txt
```

### API connection error
```bash
# Verify API credentials in config.yaml
# Check API key validity
# Ensure internet connection
# Check Hyperliquid API status
```

### No signals being generated
```bash
# Check minimum score threshold in config.yaml
# View signal scores in database:
sqlite3 trading_bot.db "SELECT symbol, score FROM signals ORDER BY timestamp DESC LIMIT 1;"

# If score < 70, increase min_signal_score in config.yaml
```

### Database errors
```bash
# Check database integrity
sqlite3 trading_bot.db "PRAGMA integrity_check;"

# Backup and reset (if corrupted)
cp trading_bot.db trading_bot.db.backup
rm trading_bot.db
# Restart bot - it will recreate database
```

---

## Next Steps

1. **Monitor for 24 hours**: Let it collect data, don't trade yet
2. **Review signals**: Check if they make sense with market conditions
3. **Backtest**: Run on historical data to validate
4. **Paper trade**: Enable trading with small positions
5. **Go live**: Gradually increase position sizes

---

## Important Notes

⚠️ **TESTNET FIRST**: Always start with `testnet: true` in config.yaml

⚠️ **SMALL POSITIONS**: Start with `risk_per_trade: 0.005` (0.5%)

⚠️ **MONITOR CLOSELY**: Watch logs and P&L daily

⚠️ **UNDERSTAND THE CODE**: Don't deploy without understanding how it works

⚠️ **RISK MANAGEMENT**: Use stop losses - always!

---

## File Locations

```
c:\Users\NAJIB\Downloads\DayTrader\trading_bot\
├── config.yaml          ← Configure here
├── main.py              ← Entry point
├── logs/                ← Check logs here
│   └── trading_bot.log
├── trading_bot.db       ← Database file
└── data/                ← Data collection modules
    ├── orderbook.py
    ├── trades.py
    ├── ohlcv.py
    └── exchange_data.py
```

---

## Getting Help

1. **Check logs**: `tail -f logs/trading_bot.log`
2. **View README.md**: Full documentation
3. **Review config.yaml**: Check all parameters
4. **Check database**: Verify data is being collected
5. **Test components**: Run individual modules

---

## Time to Production Timeline

| Phase | Duration | Status |
|-------|----------|--------|
| Setup & Testing | 3-5 days | Start here |
| Data Collection | 3-5 days | Running? |
| Signal Validation | 5-7 days | Good signals? |
| Paper Trading | 7-14 days | Profitable? |
| Live (Small) | 7-14 days | Testing live |
| Live (Medium) | 14+ days | Scaling up |

---

## Success Metrics

**Week 1**:
- Data collection stable
- 0 connection drops
- Database growing normally

**Week 2**:
- 50+ signals generated
- 50%+ win rate on signals
- Consistent metrics

**Week 3**:
- 100+ closed trades
- Positive P&L
- < 5% max drawdown

**Week 4+**:
- Monthly P&L > 5%
- Scaling up position size
- Refining strategy

---

Now you're ready to run the bot! 🚀

**Next**: Review the README.md for full documentation.