# PRODUCTION DEPLOYMENT CHECKLIST

**Status**: READY FOR DEPLOYMENT ✅

Use this checklist to ensure your bot is properly configured and tested before going live.

---

## Pre-Deployment Phase

### Environment Setup
- [ ] Python 3.8+ installed
- [ ] Virtual environment created and activated
- [ ] `pip install -r requirements.txt` completed successfully
- [ ] All packages installed without errors
- [ ] `python setup_environment.py` passed all checks

### Code Verification
- [ ] `python test.py` passes all tests
- [ ] No errors in component imports
- [ ] Database initialization successful
- [ ] All directories created (logs/, data/, etc.)

### Configuration
- [ ] `config.yaml` exists and is readable
- [ ] Database section configured with valid path
- [ ] At least one exchange configured (hyperliquid recommended)
- [ ] Trading parameters reviewed and understood
- [ ] Risk management limits appropriate for your account size

### API Credentials
- [ ] Hyperliquid API key obtained from https://hyperliquid.io
- [ ] API key has read AND write permissions
- [ ] API secret safely stored (never commit to git)
- [ ] Credentials added to `config.yaml` OR environment variables
- [ ] Test connection successful: `python setup.py` shows balance

### Initial Testing
- [ ] `python main.py` starts without errors
- [ ] Initial database creation completes
- [ ] Data collection tasks start (check logs)
- [ ] No immediate exceptions in logs
- [ ] Logs directory being written to

---

## Testnet Phase (24-48 hours)

### Pre-Testnet
- [ ] Set `testnet: true` in exchanges.hyperliquid section
- [ ] Hyperliquid testnet account created
- [ ] Testnet API credentials configured
- [ ] Starting balance visible in logs

### Data Collection
- [ ] Orderbook data being collected (check database)
- [ ] Trade data being stored
- [ ] OHLCV bars generating for all timeframes
- [ ] Exchange data (funding rates, OI) updating
- [ ] No data collection errors in logs

### Signal Generation
- [ ] Signals generating every 1-5 seconds
- [ ] Signal scores between 0-100
- [ ] Confidence values between 0-1
- [ ] No "No signals" messages for extended periods
- [ ] Structure, volume, and orderbook components active

### Risk Management
- [ ] Position checks running (visible in logs)
- [ ] Risk calculations completing successfully
- [ ] Position sizing producing reasonable sizes
- [ ] TP/SL levels being calculated correctly
- [ ] No risk management errors in logs

### Order Execution (Testnet)
- [ ] Enable: `trading.enabled: true` in config
- [ ] Orders being placed on Hyperliquid testnet
- [ ] Order confirmations in logs with prices
- [ ] Order fills visible in Hyperliquid UI
- [ ] No "Insufficient balance" errors after first fill

### Monitoring
- [ ] Check logs every 30 minutes: `tail -f logs/trading_bot.log`
- [ ] No persistent ERROR messages
- [ ] Position P&L tracking in database
- [ ] Closed positions visible with P&L
- [ ] No unhandled exceptions

### Testnet Duration
- [ ] Run continuously for minimum 24 hours
- [ ] Preferably 48 hours for statistical significance
- [ ] Observe at least 10-20 trades
- [ ] Monitor for any anomalies

### Testnet Exit Criteria
- [ ] At least 10 successful trades executed
- [ ] No critical errors in logs
- [ ] Position tracking working correctly
- [ ] Database storing all data properly
- [ ] Order execution latency acceptable

---

## Production Deployment - Phase 1 (Small Size, 1 Week)

### Pre-Production Setup
- [ ] Set `testnet: false` in exchanges.hyperliquid
- [ ] Real Hyperliquid account ready with funding
- [ ] Real API credentials configured
- [ ] Risk settings reduced to minimum:
  - `risk_per_trade: 0.001` (0.1%)
  - `max_position_size: 0.02` (2% of capital)
  - `max_open_positions: 1`
- [ ] Daily loss limit set: `daily_loss_limit: 0.02` (2%)
- [ ] Position sizing confirmed: `echo "Equity * 0.001 / distance_to_sl = position_size"`

### Mainnet Testing
- [ ] Connection to Hyperliquid successful
- [ ] Account balance displaying correctly
- [ ] First order placed and filled on mainnet
- [ ] Fill price reasonable (maker rebate visible)
- [ ] Position tracking accurate
- [ ] P&L calculations correct

### Risk Validation
- [ ] Position size calculated correctly for first trade
- [ ] Confidence-based sizing adjustment working
- [ ] TP/SL levels set appropriately
- [ ] Position never exceeds risk limit
- [ ] Daily loss tracking functional

### Daily Monitoring (First Week)
- [ ] Morning: Check overnight logs
- [ ] Check P&L every 2 hours
- [ ] Verify orders filled at maker prices
- [ ] Monitor for unexpected errors
- [ ] No emergency shutdown needed
- [ ] Fee structure as expected (negative for maker fills)

### End of Phase 1 Criteria
- [ ] 5+ trades completed
- [ ] Overall P&L positive or small loss (learning phase OK)
- [ ] No critical errors
- [ ] Order execution stable
- [ ] Risk management working

---

## Production Deployment - Phase 2 (Medium Size, 1-2 Weeks)

### Configuration Update
- [ ] Review Phase 1 performance
- [ ] Increase if comfortable: `risk_per_trade: 0.005` (0.5%)
- [ ] Increase: `max_position_size: 0.1` (10%)
- [ ] Increase: `max_open_positions: 2`
- [ ] Keep daily loss limit: `daily_loss_limit: 0.05` (5%)

### Performance Validation
- [ ] Phase 1 profitable or neutral
- [ ] All risk checks working properly
- [ ] Order execution latency acceptable
- [ ] No database corruption or slowdown

### Monitoring (Continued)
- [ ] Daily check of P&L
- [ ] Weekly performance review
- [ ] No accumulated errors in logs
- [ ] Database staying healthy

### Phase 2 Exit Criteria
- [ ] 20+ total trades completed
- [ ] Consistent order execution
- [ ] Positive P&L or small loss
- [ ] No critical issues

---

## Production Deployment - Phase 3 (Full Size, Ongoing)

### Final Configuration
- [ ] Review all metrics from Phase 1-2
- [ ] Increase to target: `risk_per_trade: 0.01` (1%)
- [ ] Increase to target: `max_position_size: 0.25` (25%)
- [ ] Increase to target: `max_open_positions: 3`
- [ ] Daily loss limit remains: `daily_loss_limit: 0.05` (5%)

### Deployment
- [ ] All previous phases passed successfully
- [ ] Account equity stable and growing
- [ ] System runs for extended periods (days+) without issues
- [ ] Ready for continuous operation

### Ongoing Monitoring
- [ ] Daily P&L review
- [ ] Weekly performance analysis
- [ ] Monthly strategy review
- [ ] Quarterly parameter optimization

---

## Safety Procedures

### Before Going Live
- [ ] Written down your stop-loss thresholds
- [ ] Identified kill switch procedure (Ctrl+C)
- [ ] Have command ready: `pkill -f "main.py"`
- [ ] Know how to force close positions in Hyperliquid UI
- [ ] Understand your max loss tolerance

### During Trading
- [ ] Monitor logs: `tail -f logs/trading_bot.log`
- [ ] Check position P&L regularly
- [ ] Verify orders are placing correctly
- [ ] Watch for any anomalies
- [ ] Maintain daily backup of database

### Emergency Procedures
- [ ] If critical error appears: Stop bot (Ctrl+C)
- [ ] Check logs for error details
- [ ] Manually close any open positions in Hyperliquid UI
- [ ] Fix issue or report error
- [ ] Restart with corrected configuration

### Database Backup
- [ ] Daily backup: `cp trading_bot.db trading_bot.db.backup`
- [ ] Weekly backup with timestamp
- [ ] Before any configuration changes
- [ ] Version control for config.yaml

---

## Performance Tracking

### Daily Metrics
- [ ] Trades executed
- [ ] Win rate (wins / total trades)
- [ ] Average trade duration
- [ ] Daily P&L
- [ ] Max drawdown
- [ ] Fee impact

### Weekly Metrics
- [ ] Total trades
- [ ] Weekly P&L
- [ ] Win rate average
- [ ] Largest win/loss
- [ ] Average trade size

### Monthly Metrics
- [ ] Monthly return (%)
- [ ] Sharpe ratio (if available)
- [ ] Win rate
- [ ] Max drawdown
- [ ] Total fees paid/rebated

### Tracking Tools
- [ ] Excel/Google Sheets for manual tracking
- [ ] Database queries for automated reporting:
  ```sql
  SELECT DATE(created_at), COUNT(*) as trades, SUM(pnl) as daily_pnl
  FROM positions WHERE status='closed'
  GROUP BY DATE(created_at);
  ```

---

## When to Pause Trading

⚠️ Stop trading and investigate if:

- [ ] More than 3 consecutive losses
- [ ] Daily loss exceeds 2% (Phase 1) or 5% (Phase 3)
- [ ] Position doesn't fill after 30 seconds
- [ ] Order prices wildly different from market
- [ ] Database errors or data corruption
- [ ] API connection repeatedly failing
- [ ] Unusual signal generation patterns
- [ ] Risk management checks failing

---

## Success Indicators

### You're On Track If:
✅ Orders executing at maker prices (negative fees)  
✅ Win rate above 50%  
✅ Average trade duration 15-30 minutes  
✅ 5-15 trades per day  
✅ Monthly return 1-3%  
✅ No critical errors in logs  
✅ Position tracking accurate  
✅ Risk limits enforced properly  

### Red Flags:
❌ Taker fees most of the time (post-only not working)  
❌ Win rate below 40%  
❌ Frequent order rejections  
❌ Database errors  
❌ Critical exceptions in logs  
❌ Position tracking inaccurate  
❌ Risk limits not enforced  

---

## Troubleshooting During Deployment

### "Authentication failed"
- [ ] Check API key in config.yaml
- [ ] Verify no extra spaces/characters
- [ ] Regenerate keys on Hyperliquid
- [ ] Check environment variable spelling

### "Exchange not available"
- [ ] Verify internet connection
- [ ] Check Hyperliquid status: https://status.hyperliquid.io
- [ ] Wait 30 seconds and retry
- [ ] Check rate limiting

### "Insufficient balance"
- [ ] Verify account has USDT
- [ ] Reduce `max_position_size`
- [ ] Wait for previous orders to fill
- [ ] Deposit more capital

### "No signals generated"
- [ ] Check data collection logs
- [ ] Wait 5 minutes (need data)
- [ ] Verify orderbook data exists in database
- [ ] Check signal generation logs

### "Orders not filling"
- [ ] Increase `max_limit_order_wait`
- [ ] Enable more aggressive `chase_price_threshold`
- [ ] Check spread isn't too wide
- [ ] Verify post-only isn't too strict

---

## Sign-Off

Before deployment, confirm:

- [ ] All pre-deployment checks passed
- [ ] Tested minimum 24 hours on testnet
- [ ] Understood risk parameters
- [ ] Have emergency stop plan
- [ ] Starting with small position size (0.1%)
- [ ] Ready to monitor for extended period
- [ ] Agree to scale gradually
- [ ] Have API credentials secured

**You are cleared for deployment!** 🚀

Good luck, and may your trades be profitable! 📈

---

## Quick Reference Commands

```bash
# Run setup
python setup.py

# Run tests
python test.py

# Start bot
python main.py

# Watch logs
tail -f logs/trading_bot.log

# Check specific errors
tail -f logs/trading_bot.log | grep ERROR

# Database queries
sqlite3 trading_bot.db "SELECT COUNT(*) FROM positions;"

# Stop bot gracefully
Ctrl+C

# Force stop
pkill -f "main.py"

# Backup database
cp trading_bot.db trading_bot.db.backup
```

---

**Your production deployment is ready to begin!**
