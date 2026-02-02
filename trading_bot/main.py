#!/usr/bin/env python3
"""
Cryptocurrency Trading Bot Main Entry Point

This bot combines order book imbalance analysis, volume analysis, and multi-timeframe structure
to generate trading signals across Hyperliquid and Binance exchanges.

Architecture:
- Modular design with separate components for data collection, signal generation, risk management, and execution
- Async/await pattern for handling multiple exchanges and websocket streams simultaneously
- Configuration-driven via config.yaml
- Comprehensive logging and database storage
"""

import asyncio
import logging
import signal
import sys
from typing import Dict, List, Optional
import yaml

from data.database import DatabaseManager
from data.orderbook import OrderBookManager
from data.trades import TradeManager
from data.ohlcv import OHLCVManager
from data.exchange_data import ExchangeDataManager
from signals.generator import SignalGenerator
from risk.risk_manager import RiskManager
from execution.order_manager import OrderManager
from utils.logger import setup_logging


class TradingBot:
    """
    Main trading bot orchestrator.

    Coordinates all components:
    - Data collection (orderbook, trades, OHLCV, exchange data)
    - Signal generation
    - Risk management
    - Order execution
    """

    def __init__(self, config_path: str = "config.yaml"):
        """
        Initialize the trading bot.

        Args:
            config_path: Path to configuration file
        """
        # Initialize logger first (before loading config)
        self.logger = logging.getLogger(__name__)
        
        # Now load config
        self.config = self._load_config(config_path)

        # Initialize components
        self.db_manager = DatabaseManager(self.config)
        self.orderbook_manager = OrderBookManager(self.config, self.db_manager)
        self.trade_manager = TradeManager(self.config, self.db_manager)
        self.ohlcv_manager = OHLCVManager(self.config, self.db_manager)
        self.exchange_data_manager = ExchangeDataManager(self.config, self.db_manager)
        self.signal_generator = SignalGenerator(self.config, self.db_manager)
        self.risk_manager = RiskManager(self.config, self.db_manager)
        self.order_manager = OrderManager(self.config, self.db_manager)

        # Control flags
        self.running = False
        self.shutdown_event = asyncio.Event()
        self._shutdown_started = False  # Prevent duplicate shutdown messages

    def _load_config(self, config_path: str) -> Dict:
        """Load configuration from YAML file."""
        try:
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f)
            self.logger.info(f"Configuration loaded from {config_path}")
            return config
        except Exception as e:
            self.logger.error(f"Failed to load config from {config_path}: {e}")
            sys.exit(1)

    async def initialize(self):
        """Initialize all components."""
        self.logger.info("Initializing trading bot components...")

        # Initialize database
        await self.db_manager.initialize()

        # Initialize data managers
        await self.orderbook_manager.initialize()
        await self.trade_manager.initialize()
        await self.ohlcv_manager.initialize()
        await self.exchange_data_manager.initialize()

        # Initialize signal and risk components
        await self.signal_generator.initialize()
        await self.risk_manager.initialize()
        await self.order_manager.initialize()

        self.logger.info("All components initialized successfully")

    async def start_data_collection(self):
        """Start all data collection tasks."""
        self.logger.info("Starting data collection...")

        tasks = [
            self.orderbook_manager.start(),
            self.trade_manager.start(),
            self.ohlcv_manager.start(),
            self.exchange_data_manager.start(),
        ]

        try:
            await asyncio.gather(*tasks, return_exceptions=True)
        except asyncio.CancelledError:
            self.logger.info("Data collection cancelled during shutdown")
            raise

    async def start_trading_loop(self):
        """Main trading loop."""
        self.logger.info("Starting trading loop...")

        while not self.shutdown_event.is_set():
            try:
                # Generate signals
                signals = await self.signal_generator.generate_signals()

                for signal in signals:
                    # Check risk management
                    if await self.risk_manager.can_open_position(signal):
                        # Calculate position size
                        position_size = await self.risk_manager.calculate_position_size(signal)

                        # Execute order
                        await self.order_manager.execute_signal(signal, position_size)

                # Check for position management (TP/SL updates)
                await self.order_manager.manage_positions()

                # Wait before next iteration
                await asyncio.sleep(1)  # 1 second loop

            except Exception as e:
                self.logger.error(f"Error in trading loop: {e}")
                await asyncio.sleep(5)  # Wait before retry

    async def run(self):
        """Run the trading bot."""
        self.logger.info("Starting trading bot...")

        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

        data_task = None
        trading_task = None

        try:
            # Initialize components
            await self.initialize()

            # Start data collection and trading loop concurrently
            self.running = True

            data_task = asyncio.create_task(self.start_data_collection())
            trading_task = asyncio.create_task(self.start_trading_loop())

            # Wait for either task to complete or shutdown event to be set
            while self.running:
                # Check if either task has failed
                if data_task.done() or trading_task.done():
                    # One of the tasks completed unexpectedly
                    break
                
                # Check shutdown event every 100ms
                try:
                    await asyncio.wait_for(self.shutdown_event.wait(), timeout=0.1)
                    # Shutdown event was set
                    break
                except asyncio.TimeoutError:
                    # Continue waiting
                    continue

        except KeyboardInterrupt:
            self.logger.info("Keyboard interrupt received")
        except Exception as e:
            self.logger.error(f"Critical error in trading bot: {e}", exc_info=True)
        finally:
            # Force shutdown of tasks
            self.running = False
            self.shutdown_event.set()
            
            # Cancel running tasks
            if data_task and not data_task.done():
                data_task.cancel()
            if trading_task and not trading_task.done():
                trading_task.cancel()
            
            # Wait for task cancellation to complete
            if data_task:
                try:
                    await asyncio.wait_for(asyncio.shield(data_task), timeout=2.0)
                except (asyncio.TimeoutError, asyncio.CancelledError):
                    pass
            
            if trading_task:
                try:
                    await asyncio.wait_for(asyncio.shield(trading_task), timeout=2.0)
                except (asyncio.TimeoutError, asyncio.CancelledError):
                    pass
            
            # Perform graceful shutdown of components
            await self.shutdown()

    def _signal_handler(self, signum, frame):
        """Handle shutdown signals."""
        # Only log and set shutdown event once
        if not self._shutdown_started:
            self._shutdown_started = True
            self.logger.info(f"Received signal {signum}, initiating graceful shutdown...")
            self.shutdown_event.set()
        # Silently ignore duplicate signals

    async def shutdown(self):
        """Graceful shutdown of all components."""
        self.logger.info("Shutting down trading bot...")

        self.running = False

        # Shutdown components in reverse order with timeout
        shutdown_tasks = [
            self.order_manager.shutdown(),
            self.risk_manager.shutdown(),
            self.signal_generator.shutdown(),
            self.exchange_data_manager.shutdown(),
            self.ohlcv_manager.shutdown(),
            self.trade_manager.shutdown(),
            self.orderbook_manager.shutdown(),
            self.db_manager.shutdown(),
        ]

        try:
            # Wait for all shutdown tasks with a timeout
            await asyncio.wait_for(
                asyncio.gather(*shutdown_tasks, return_exceptions=True),
                timeout=5.0
            )
        except asyncio.TimeoutError:
            self.logger.warning("Shutdown timeout - some components did not shutdown gracefully")

        self.logger.info("Trading bot shutdown complete")


async def main():
    """Main entry point."""
    # Setup logging
    setup_logging()

    # Create and run bot
    bot = TradingBot()
    await bot.run()


if __name__ == "__main__":
    # Run the bot
    asyncio.run(main())