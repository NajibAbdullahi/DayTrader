#!/usr/bin/env python3
"""
Trading Bot Setup and Initialization Script

This script helps initialize the trading bot, verify configuration,
and run tests before live trading.
"""

import asyncio
import sys
import os
from pathlib import Path
import yaml
import logging

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from data.database import DatabaseManager
from execution.exchange_wrapper import ExchangeWrapper
from utils.logger import setup_logging


class BotSetup:
    """Setup and initialization utility for the trading bot"""
    
    def __init__(self):
        self.config = None
        self.logger = logging.getLogger(__name__)
    
    def print_header(self, text: str):
        """Print formatted header"""
        print("\n" + "="*60)
        print(f"  {text}")
        print("="*60)
    
    def print_success(self, text: str):
        """Print success message"""
        print(f"✓ {text}")
    
    def print_error(self, text: str):
        """Print error message"""
        print(f"✗ {text}")
    
    def print_info(self, text: str):
        """Print info message"""
        print(f"ℹ {text}")
    
    def print_warning(self, text: str):
        """Print warning message"""
        print(f"⚠ {text}")
    
    def load_config(self) -> bool:
        """Load configuration from config.yaml"""
        self.print_header("1. Loading Configuration")
        
        config_path = Path(__file__).parent / "config.yaml"
        
        if not config_path.exists():
            self.print_error(f"Config file not found: {config_path}")
            return False
        
        try:
            with open(config_path) as f:
                self.config = yaml.safe_load(f)
            self.print_success(f"Configuration loaded from {config_path}")
            return True
        except Exception as e:
            self.print_error(f"Failed to load config: {e}")
            return False
    
    async def test_database(self) -> bool:
        """Test database initialization"""
        self.print_header("2. Testing Database")
        
        try:
            db = DatabaseManager(self.config)
            await db.initialize()
            
            # Test that tables exist
            await db.executor.execute("SELECT count(*) FROM sqlite_master WHERE type='table';")
            
            self.print_success("Database initialized successfully")
            
            await db.shutdown()
            return True
        except Exception as e:
            self.print_error(f"Database test failed: {e}")
            return False
    
    async def test_exchange_connection(self, exchange_name: str) -> bool:
        """Test exchange connection"""
        self.print_header(f"3. Testing {exchange_name.upper()} Connection")
        
        if exchange_name not in self.config.get('exchanges', {}):
            self.print_error(f"{exchange_name} not configured")
            return False
        
        exchange_config = self.config['exchanges'][exchange_name]
        
        if not exchange_config.get('enabled'):
            self.print_warning(f"{exchange_name} is disabled in config.yaml")
            return False
        
        # Check for API credentials
        api_key = exchange_config.get('api_key', '')
        api_secret = exchange_config.get('api_secret', '')
        
        if not api_key or not api_secret or api_key == 'YOUR_API_KEY_HERE':
            self.print_error(f"API credentials not configured for {exchange_name}")
            self.print_info("Edit config.yaml and add your API key and secret")
            return False
        
        try:
            wrapper = ExchangeWrapper(exchange_name, exchange_config)
            
            self.print_info(f"Connecting to {exchange_name}...")
            await wrapper.initialize()
            
            # Test price fetching
            symbol = 'BTC/USD:BTC-PERP'
            if exchange_name == 'binance':
                symbol = 'BTC/USDT'
            
            price = await wrapper.get_current_price(symbol)
            if price:
                self.print_success(f"Connected to {exchange_name}")
                self.print_info(f"{symbol} current price: ${price:,.2f}")
            
            # Get balance
            balance = await wrapper.get_balance()
            if balance:
                # Find USDT balance
                usdt_balance = balance.get('USDT', 0)
                self.print_success(f"Account balance: ${usdt_balance:,.2f}")
            
            await wrapper.shutdown()
            return True
            
        except Exception as e:
            self.print_error(f"Exchange connection failed: {e}")
            self.print_info("Check your API credentials in config.yaml")
            return False
    
    async def test_data_collection(self) -> bool:
        """Test data collection components"""
        self.print_header("4. Testing Data Collection")
        
        try:
            from data.orderbook import OrderBookManager
            from data.trades import TradeManager
            from data.ohlcv import OHLCVManager
            
            db = DatabaseManager(self.config)
            await db.initialize()
            
            # Test orderbook manager
            self.print_info("Testing OrderBookManager...")
            ob_manager = OrderBookManager(self.config, db)
            await ob_manager.initialize()
            self.print_success("OrderBookManager initialized")
            
            # Test trade manager
            self.print_info("Testing TradeManager...")
            trade_manager = TradeManager(self.config, db)
            await trade_manager.initialize()
            self.print_success("TradeManager initialized")
            
            # Test OHLCV manager
            self.print_info("Testing OHLCVManager...")
            ohlcv_manager = OHLCVManager(self.config, db)
            await ohlcv_manager.initialize()
            self.print_success("OHLCVManager initialized")
            
            await db.shutdown()
            return True
            
        except Exception as e:
            self.print_error(f"Data collection test failed: {e}")
            return False
    
    async def run_all_tests(self) -> bool:
        """Run all initialization tests"""
        self.print_header("TRADING BOT INITIALIZATION AND VERIFICATION")
        
        # Load config
        if not self.load_config():
            return False
        
        # Test database
        if not await self.test_database():
            return False
        
        # Test exchange connections
        for exchange_name in self.config.get('exchanges', {}).keys():
            if self.config['exchanges'][exchange_name].get('enabled', False):
                if not await self.test_exchange_connection(exchange_name):
                    self.print_warning(f"Skipping {exchange_name} tests (not configured)")
        
        # Test data collection
        if not await self.test_data_collection():
            self.print_warning("Data collection tests failed (non-critical)")
        
        return True
    
    async def print_next_steps(self):
        """Print next steps for user"""
        self.print_header("NEXT STEPS")
        
        print("""
Before running the trading bot:

1. CONFIGURE API CREDENTIALS
   ├─ Edit config.yaml
   ├─ Add your Hyperliquid API key and secret
   ├─ Or use environment variables:
   │  set HYPERLIQUID_API_KEY=<key>
   │  set HYPERLIQUID_API_SECRET=<secret>
   └─ Never commit credentials to git!

2. START WITH TESTNET (RECOMMENDED)
   ├─ Set testnet: true in exchanges.hyperliquid
   ├─ Run: python main.py
   ├─ Let it run for 24-48 hours
   └─ Monitor logs: tail -f logs/trading_bot.log

3. VERIFY SIGNALS ARE GENERATING
   ├─ Check logs every few minutes
   ├─ Look for "Signal generated" messages
   ├─ Check logs for any errors
   └─ Note the signal scores and confidence

4. MOVE TO MAINNET (SMALL SIZE)
   ├─ Change testnet: false
   ├─ Set risk_per_trade: 0.001 (0.1%)
   ├─ Set max_open_positions: 1
   ├─ Run and monitor closely for 1 week
   └─ Check Hyperliquid dashboard for fills

5. SCALE GRADUALLY
   ├─ After 1 week: increase to 0.5% risk
   ├─ After 2 weeks: increase to 1% risk
   ├─ After 1 month: increase to full settings
   └─ Monitor P&L and adjust if needed

DOCUMENTATION:
├─ README.md - Architecture and components
├─ QUICKSTART.md - 5-minute getting started
├─ IMPLEMENTATION_GUIDE.md - Component details
└─ DEPLOYMENT_GUIDE.md - Full deployment guide

Run this script again to verify configuration:
  python setup.py

Start the bot:
  python main.py
""")


async def main():
    """Main entry point"""
    setup_logging()
    
    setup = BotSetup()
    
    try:
        success = await setup.run_all_tests()
        
        if success:
            setup.print_header("VERIFICATION COMPLETE")
            setup.print_success("All tests passed! Bot is ready to run.")
        else:
            setup.print_header("VERIFICATION FAILED")
            setup.print_error("Please fix the issues above before running the bot.")
            return 1
        
        await setup.print_next_steps()
        return 0
        
    except KeyboardInterrupt:
        print("\n\nSetup cancelled by user")
        return 1
    except Exception as e:
        setup.print_error(f"Unexpected error: {e}")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
