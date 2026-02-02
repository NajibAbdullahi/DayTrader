#!/usr/bin/env python3
"""
Comprehensive test suite for the trading bot.

Tests all major components and validates configuration.
"""

import asyncio
import sys
import logging
from pathlib import Path
from typing import Dict, List, Tuple
import yaml

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from data.database import DatabaseManager
from execution.exchange_wrapper import ExchangeWrapper
from utils.logger import setup_logging


class TestSuite:
    """Comprehensive test suite for trading bot"""
    
    def __init__(self):
        self.config = None
        self.logger = logging.getLogger(__name__)
        self.passed = 0
        self.failed = 0
        self.warnings = 0
    
    def load_config(self) -> bool:
        """Load configuration"""
        try:
            config_path = Path(__file__).parent / "config.yaml"
            with open(config_path) as f:
                self.config = yaml.safe_load(f)
            return True
        except Exception as e:
            self.logger.error(f"Failed to load config: {e}")
            return False
    
    async def test_database(self) -> bool:
        """Test database functionality"""
        print("\n[DATABASE TESTS]")
        try:
            db = DatabaseManager(self.config)
            await db.initialize()
            
            # Check tables exist
            tables_to_check = [
                'orderbook_snapshots',
                'trades', 
                'ohlcv_bars',
                'exchange_data',
                'signals',
                'orders',
                'positions',
                'performance_metrics'
            ]
            
            for table in tables_to_check:
                cursor = await db.executor.execute(
                    f"SELECT COUNT(*) FROM {table}"
                )
                result = cursor.fetchone()
                if result is not None:
                    print(f"  ✓ Table '{table}' exists")
                    self.passed += 1
                else:
                    print(f"  ✗ Table '{table}' failed")
                    self.failed += 1
            
            await db.shutdown()
            return True
        except Exception as e:
            print(f"  ✗ Database test failed: {e}")
            self.failed += 1
            return False
    
    async def test_exchange_hyperliquid(self) -> bool:
        """Test Hyperliquid exchange connection"""
        print("\n[HYPERLIQUID TESTS]")
        
        if 'hyperliquid' not in self.config.get('exchanges', {}):
            print("  ⚠ Hyperliquid not configured")
            self.warnings += 1
            return True
        
        hl_config = self.config['exchanges']['hyperliquid']
        
        # Check API credentials
        if not hl_config.get('api_key') or hl_config.get('api_key') == 'YOUR_API_KEY_HERE':
            print("  ⚠ API key not configured")
            self.warnings += 1
            return True
        
        try:
            wrapper = ExchangeWrapper('hyperliquid', hl_config)
            
            # Test initialization
            await wrapper.initialize()
            print("  ✓ Exchange connection successful")
            self.passed += 1
            
            # Test price fetching
            try:
                price = await wrapper.get_current_price('BTC/USD:BTC-PERP')
                if price:
                    print(f"  ✓ Price fetch: BTC = ${price:,.2f}")
                    self.passed += 1
                else:
                    print("  ✗ Price fetch returned None")
                    self.failed += 1
            except Exception as e:
                print(f"  ⚠ Price fetch warning: {e}")
                self.warnings += 1
            
            # Test balance
            try:
                balance = await wrapper.get_balance()
                if balance:
                    print(f"  ✓ Balance fetch: {len(balance)} assets")
                    self.passed += 1
                else:
                    print("  ⚠ Balance returned empty")
                    self.warnings += 1
            except Exception as e:
                print(f"  ⚠ Balance fetch warning: {e}")
                self.warnings += 1
            
            await wrapper.shutdown()
            return True
            
        except Exception as e:
            print(f"  ✗ Hyperliquid test failed: {e}")
            self.failed += 1
            return False
    
    async def test_exchange_binance(self) -> bool:
        """Test Binance exchange connection"""
        print("\n[BINANCE TESTS]")
        
        if 'binance' not in self.config.get('exchanges', {}):
            print("  ⚠ Binance not configured")
            self.warnings += 1
            return True
        
        binance_config = self.config['exchanges']['binance']
        
        # Check API credentials
        if not binance_config.get('api_key') or binance_config.get('api_key') == 'YOUR_API_KEY_HERE':
            print("  ⚠ API key not configured")
            self.warnings += 1
            return True
        
        try:
            wrapper = ExchangeWrapper('binance', binance_config)
            await wrapper.initialize()
            print("  ✓ Exchange connection successful")
            self.passed += 1
            
            await wrapper.shutdown()
            return True
            
        except Exception as e:
            print(f"  ✗ Binance test failed: {e}")
            self.failed += 1
            return False
    
    async def test_configuration(self) -> bool:
        """Test configuration validity"""
        print("\n[CONFIGURATION TESTS]")
        
        checks = [
            ('database.path exists', 'database' in self.config and 'path' in self.config.get('database', {})),
            ('exchanges configured', 'exchanges' in self.config and len(self.config['exchanges']) > 0),
            ('trading settings', 'trading' in self.config),
            ('risk_management settings', 'risk_management' in self.config),
            ('logging settings', 'logging' in self.config),
        ]
        
        for check_name, check_result in checks:
            if check_result:
                print(f"  ✓ {check_name}")
                self.passed += 1
            else:
                print(f"  ✗ {check_name}")
                self.failed += 1
        
        return True
    
    async def test_directories(self) -> bool:
        """Test required directories"""
        print("\n[DIRECTORY TESTS]")
        
        required_dirs = [
            Path('logs'),
            Path('data'),
            Path('signals'),
            Path('execution'),
            Path('risk'),
            Path('utils'),
        ]
        
        for dir_path in required_dirs:
            if dir_path.exists() and dir_path.is_dir():
                print(f"  ✓ Directory '{dir_path}' exists")
                self.passed += 1
            else:
                print(f"  ✗ Directory '{dir_path}' missing")
                self.failed += 1
        
        return True
    
    async def test_components(self) -> bool:
        """Test component imports"""
        print("\n[COMPONENT TESTS]")
        
        components = [
            ('DatabaseManager', 'data.database'),
            ('OrderBookManager', 'data.orderbook'),
            ('TradeManager', 'data.trades'),
            ('OHLCVManager', 'data.ohlcv'),
            ('ExchangeDataManager', 'data.exchange_data'),
            ('SignalGenerator', 'signals.generator'),
            ('RiskManager', 'risk.risk_manager'),
            ('OrderManager', 'execution.order_manager'),
        ]
        
        for component_name, module_path in components:
            try:
                module = __import__(module_path, fromlist=[component_name])
                getattr(module, component_name)
                print(f"  ✓ {component_name}")
                self.passed += 1
            except Exception as e:
                print(f"  ✗ {component_name}: {e}")
                self.failed += 1
        
        return True
    
    async def run_all_tests(self) -> int:
        """Run all tests"""
        print("="*60)
        print("TRADING BOT TEST SUITE")
        print("="*60)
        
        if not self.load_config():
            print("✗ Failed to load configuration")
            return 1
        
        # Run tests
        await self.test_configuration()
        await self.test_directories()
        await self.test_components()
        await self.test_database()
        await self.test_exchange_hyperliquid()
        await self.test_exchange_binance()
        
        # Print summary
        print("\n" + "="*60)
        print("TEST SUMMARY")
        print("="*60)
        print(f"✓ Passed: {self.passed}")
        print(f"✗ Failed: {self.failed}")
        print(f"⚠ Warnings: {self.warnings}")
        print("="*60)
        
        if self.failed > 0:
            print("\n⚠ Some tests failed. Please review the errors above.")
            return 1
        else:
            print("\n✓ All critical tests passed!")
            if self.warnings > 0:
                print(f"  ({self.warnings} warnings - see above)")
            return 0


async def main():
    """Main test entry point"""
    setup_logging()
    
    suite = TestSuite()
    exit_code = await suite.run_all_tests()
    
    return exit_code


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
