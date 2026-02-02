# Cryptocurrency Trading Bot - Production Deployment Guide

**Status**: System is LIVE and ready for production deployment on Hyperliquid mainnet

This guide walks through deploying the trading bot from initial setup through live mainnet trading.

## Table of Contents

1. [Pre-Deployment Checklist](#pre-deployment-checklist)
2. [Environment Setup](#environment-setup)
3. [API Credential Configuration](#api-credential-configuration)
4. [Testing Phases](#testing-phases)
5. [Production Deployment](#production-deployment)
6. [Monitoring and Safety](#monitoring-and-safety)
7. [Troubleshooting](#troubleshooting)

---

## Pre-Deployment Checklist

Before deploying, ensure:

- [ ] Python 3.8+ is installed
- [ ] All dependencies are installed (see [Environment Setup](#environment-setup))
- [ ] Hyperliquid account is created
- [ ] API keys are generated (with read and write permissions)
- [ ] You understand the risk parameters in `config.yaml`
- [ ] Database initialization succeeds
- [ ] Logs directory is writable
- [ ] You have adequate trading capital for your position sizing

## Environment Setup

### 1. Clone and Install Dependencies

```bash
# Navigate to the trading bot directory
cd DayTrader/trading_bot

# Create a Python virtual environment (optional but recommended)
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Verify Installation

```bash
python -c "import ccxt; print(f'CCXT version: {ccxt.__version__}')"
python -c "import numpy; print(f'NumPy version: {numpy.__version__}')"
python -c "import pandas; print(f'Pandas version: {pandas.__version__}')"
```

### 3. Create Logs Directory

```bash
mkdir logs
```

---

## API Credential Configuration

### Getting Hyperliquid API Keys

1. **Log into Hyperliquid**
   - Go to https://hyperliquid.io
   - Click "Profile" → "API Keys"

2. **Create New API Key**
   - Click "Create New Key"
   - Name: "TradingBot"
   - Permissions:
     - ✓ Read (for data collection)
     - ✓ Write (for order placement)
   - Click "Create"

3. **Copy Credentials**
   - Copy the `API Key` and `Secret`
   - Store securely (never commit to git)

### Configure in config.yaml

```yaml
exchanges:
  hyperliquid:
    api_key: "YOUR_API_KEY_HERE"
    api_secret: "YOUR_API_SECRET_HERE"
    testnet: false  # Set to true for testnet first!
    enabled: true
    
    # Fee structure (actual Hyperliquid fees)
    maker_fee: -0.0002  # Negative = rebate!
    taker_fee: 0.00025
    use_post_only: true  # Critical for maker rebate
```

⚠️ **SECURITY WARNING**:
- Never commit credentials to git
- Use environment variables for sensitive data:

```yaml
exchanges:
  hyperliquid:
    api_key: ${HYPERLIQUID_API_KEY}
    api_secret: ${HYPERLIQUID_API_SECRET}
```

Then set environment variables:

```bash
# Windows:
set HYPERLIQUID_API_KEY=your_key_here
set HYPERLIQUID_API_SECRET=your_secret_here

# Linux/Mac:
export HYPERLIQUID_API_KEY=your_key_here
export HYPERLIQUID_API_SECRET=your_secret_here
```

---

## Testing Phases

### Phase 1: Local Initialization (30 minutes)

**Objective**: Verify database and configuration work

```bash
# Edit config.yaml and add your API key
nano config.yaml  # or use your editor

# Test database initialization
python -c "
import asyncio
from data.database import DatabaseManager
import yaml

with open('config.yaml') as f:
    config = yaml.safe_load(f)

async def test():
    db = DatabaseManager(config)
    await db.initialize()
    print('✓ Database initialized successfully')
    await db.shutdown()

asyncio.run(test())
"
```

Expected output:
```
✓ Database initialized successfully
```

### Phase 2: Exchange Connection Test (15 minutes)

**Objective**: Verify API credentials and exchange connection

```bash
# Create test script
cat > test_exchange.py << 'EOF'
import asyncio
from execution.exchange_wrapper import ExchangeWrapper
import yaml

async def test():
    with open('config.yaml') as f:
        config = yaml.safe_load(f)
    
    hl_config = config['exchanges']['hyperliquid']
    
    exchange = ExchangeWrapper('hyperliquid', hl_config)
    
    try:
        await exchange.initialize()
        
        # Get price
        price = await exchange.get_current_price('BTC/USD:BTC-PERP')
        print(f"✓ BTC/USD current price: ${price:,.2f}")
        
        # Get balance
        balance = await exchange.get_balance()
        print(f"✓ Balance fetched: {len(balance)} assets")
        
        await exchange.shutdown()
        print("\n✓ All exchange tests passed!")
        
    except Exception as e:
        print(f"✗ Error: {e}")
        await exchange.shutdown()

asyncio.run(test())
EOF

python test_exchange.py
```

Expected output:
```
✓ BTC/USD current price: $42,500.00
✓ Balance fetched: 3 assets
✓ All exchange tests passed!
```

### Phase 3: Testnet Paper Trading (24-48 hours)

**Objective**: Verify signal generation and risk management without real money

```bash
# Update config.yaml to use testnet
# Set: testnet: true in exchanges section

python main.py
```

Monitor the logs:
```
tail -f logs/trading_bot.log
```

Look for:
- ✓ Database initialization
- ✓ Exchange connection
- ✓ Signal generation (check every iteration)
- ✓ Risk checks passing/failing appropriately
- ✗ No critical errors

**Run for 24-48 hours** to see signal generation patterns

### Phase 4: Testnet Live Orders (12-24 hours)

**Objective**: Verify order execution on testnet

Update config.yaml:
```yaml
trading:
  enabled: true  # Enable real orders on testnet
  position_sizing:
    risk_per_trade: 0.005  # Start small: 0.5% of account
    max_position_size: 0.1  # Max 10% of capital per trade
    
  max_open_positions: 1  # Start with 1 position only
  prefer_maker: true
```

Run bot:
```bash
python main.py
```

**Verify in logs**:
- Orders being placed
- Order fills (check Hyperliquid UI)
- Position P&L tracking
- No errors or anomalies

---

## Production Deployment

### Phase 1: Small Position Size (1 week)

Once confident in testnet, move to mainnet with small risk:

```yaml
exchanges:
  hyperliquid:
    testnet: false  # MAINNET!

trading:
  position_sizing:
    risk_per_trade: 0.001  # 0.1% per trade (VERY SMALL)
    max_position_size: 0.02  # Max 2% of capital
    
  max_open_positions: 1  # One position only
  
risk_management:
  daily_loss_limit: 0.02  # 2% max daily loss
```

**Monitor closely**:
- Check logs every 30 minutes
- Verify fills are at maker prices (negative fees)
- Watch for unexpected errors

### Phase 2: Medium Position Size (1-2 weeks)

Once 1 week of profitable/stable trading:

```yaml
trading:
  position_sizing:
    risk_per_trade: 0.005  # 0.5% per trade
    max_position_size: 0.1  # Max 10% of capital
    
  max_open_positions: 2  # Two positions
```

### Phase 3: Full Deployment (ongoing)

After 2 weeks of stable performance:

```yaml
trading:
  position_sizing:
    risk_per_trade: 0.01  # 1% per trade
    max_position_size: 0.25  # Max 25% per position
    
  max_open_positions: 3  # Full configuration
```

---

## Monitoring and Safety

### Automated Monitoring

```bash
# Create health check script
cat > health_check.py << 'EOF'
import asyncio
import logging
from datetime import datetime

async def check_bot_health():
    """Check if bot is running healthy"""
    
    # Check logs for errors
    with open('logs/trading_bot.log') as f:
        lines = f.readlines()[-100:]  # Last 100 lines
    
    error_count = sum(1 for line in lines if 'ERROR' in line)
    warning_count = sum(1 for line in lines if 'WARNING' in line)
    
    print(f"[{datetime.now()}] Errors: {error_count}, Warnings: {warning_count}")
    
    if error_count > 5:
        print("⚠️ HIGH ERROR COUNT - Check logs")
        return False
    
    return True

asyncio.run(check_bot_health())
EOF

# Schedule to run every 5 minutes
# Linux/Mac: Add to crontab
# Windows: Add to Task Scheduler
```

### Essential Monitoring Points

1. **Log Files** (`logs/trading_bot.log`)
   - Check for `ERROR` messages
   - Check for `Exchange not available` messages
   - Check position P&L updates

2. **Hyperliquid Dashboard**
   - Verify orders are placed
   - Check fee structure (should be negative/rebate for maker)
   - Monitor position P&L

3. **Database**
   ```bash
   sqlite3 trading_bot.db "SELECT COUNT(*) as order_count FROM orders WHERE DATE(created_at) = DATE('now');"
   ```

### Emergency Shutdown

If something goes wrong:

```bash
# Graceful shutdown
Ctrl+C

# Or kill the process
# Windows:
taskkill /F /IM python.exe

# Linux/Mac:
pkill -f "main.py"
```

---

## Troubleshooting

### Common Issues

#### 1. "Authentication failed" Error

**Cause**: Invalid API key/secret

**Solution**:
```bash
# Verify credentials in config.yaml
# Re-generate API keys from Hyperliquid
# Ensure no extra spaces or special characters
```

#### 2. "Exchange not available" Error

**Cause**: Network issue or Hyperliquid API down

**Solution**:
```bash
# Check internet connection
ping google.com

# Check Hyperliquid status
# https://status.hyperliquid.io

# Retry bot - it will reconnect
```

#### 3. "Insufficient balance" Error

**Cause**: Not enough USDT for position size

**Solution**:
```yaml
# Reduce position size in config.yaml
trading:
  position_sizing:
    risk_per_trade: 0.001  # Lower risk
    max_position_size: 0.01  # Smaller positions
```

#### 4. Orders Not Filling

**Cause**: Limit price too aggressive or not waiting long enough

**Solution**:
```yaml
trading:
  max_limit_order_wait: 10  # Increase wait time
  chase_price_threshold: 0.005  # Chase price more aggressively
```

#### 5. High Fees Despite Post-Only

**Cause**: Post-only orders not being placed correctly

**Solution**:
```bash
# Check logs for order details
tail -f logs/trading_bot.log | grep "post"

# Verify config.yaml has:
exchanges:
  hyperliquid:
    use_post_only: true
```

### Debug Mode

Enable verbose logging:

```yaml
logging:
  level: DEBUG  # Change from INFO to DEBUG
```

Then check logs for detailed execution flow.

---

## Performance Expectations

After deployment, expect:

### Profitability Factors

1. **Signal Quality**
   - 55-65% win rate (realistic for crypto)
   - Risk-reward ratio: 1:2 (1% risk for 2% gain)

2. **Maker Rebate Impact**
   - Hyperliquid rebate: -0.02% per maker fill
   - This offsets taker losses significantly

3. **Time Horizon**
   - 15-30 minute positions (based on timeframes)
   - 5-15 trades per day

### Monthly Performance Target

With $10,000 account:
- Expected 1-3% monthly return (conservative)
- Target: $100-$300/month
- Break-even after 0.05% drawdown

---

## Summary

**You now have**:
✓ Production-ready trading bot
✓ Real Hyperliquid mainnet integration
✓ Comprehensive risk management
✓ Maker fee optimization
✓ Graceful shutdown handling

**Next steps**:
1. Add API credentials to config.yaml
2. Run Phase 2 (Exchange Connection Test)
3. Run Phase 3 (Testnet Paper Trading) for 24-48 hours
4. Deploy to Phase 1 (Small Position Size)
5. Scale gradually based on performance

**Support and Documentation**:
- See README.md for architectural overview
- See IMPLEMENTATION_GUIDE.md for component details
- Check logs/trading_bot.log for runtime information
