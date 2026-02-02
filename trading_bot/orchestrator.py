"""
Bot Orchestrator - Main coordinator for all trading bot components
Manages data collection, signal generation, and execution
"""
import asyncio
import signal
import os
import json
from datetime import datetime
from typing import Dict, Optional
import eth_account
from hyperliquid.exchange import Exchange
from hyperliquid.info import Info
from hyperliquid.utils import constants
from data import OrderBookManager, TradeFlowManager, OHLCVManager, ExchangeDataManager
from signals import StructureAnalyzer, VolumeAnalyzer, OrderBookAnalyzer, RiskScorer, SignalGenerator
from risk import PositionSizer, TPSLCalculator
from execution import OrderManager
from db import TradingDatabase

class TradingBotOrchestrator:
    def __init__(self, config_path: str = "config.json"):
        self.config = self._load_config(config_path)
        self.db = TradingDatabase()
        self._init_sdk()
        self._init_managers()
        self.active_signals = {}
        self.polling_tasks = []
        self._shutdown_event = None
        # Limit to Tier 1 symbols only
        self.symbols = ['BTC', 'ETH', 'SOL', 'HYPE', 'DOGE']
        # Real-time state tracking for dashboard
        self.state = {
            'prices_collected': 0,
            'account_updates': 0,
            'candles_collected': 0,
            'signals_generated': 0,
            'trades_executed': 0,
            'last_price_update': None,
            'last_account_update': None,
            'last_candle_update': None,
            'last_signal_update': None
        }

    def _load_config(self, config_path: str) -> Dict:
        if not os.path.exists(config_path):
            return {
                'trading': {'risk_per_trade': 0.01, 'symbols': ['BTC', 'ETH']},
                'tp_levels': {'tp1': {'r_multiple': 1.5}, 'tp2': {'r_multiple': 3.0}, 'tp3': {'r_multiple': 5.0}},
                'polling': {'orderbook': 1, 'account': 5, 'candles': 60}
            }
        with open(config_path, 'r') as f:
            return json.load(f)

    def _init_sdk(self):
        """Initialize Hyperliquid SDK clients"""
        wallet_address = os.getenv('WALLET_ADDRESS')
        private_key = os.getenv('WALLET_SECRET_KEY')
        if not wallet_address or not private_key:
            raise ValueError("Set WALLET_ADDRESS and WALLET_SECRET_KEY environment variables")
        # Create an eth account object from the private key and initialize
        # the Hyperliquid Info and Exchange clients using the SDK constructors
        wallet = eth_account.Account.from_key(private_key)
        self.info = Info(constants.MAINNET_API_URL)
        self.exchange = Exchange(wallet, constants.MAINNET_API_URL)
        self.wallet = wallet.address
        print(f"[OK] SDK initialized for {self.wallet[:8]}...")

    def _init_managers(self):
        """Initialize all data and signal managers"""
        self.orderbook_mgr = OrderBookManager(self.info)
        self.trade_flow_mgr = TradeFlowManager(self.info)
        self.ohlcv_mgr = OHLCVManager(self.info)
        self.exchange_data_mgr = ExchangeDataManager(self.info, self.wallet)
        self.structure_analyzer = StructureAnalyzer(self.ohlcv_mgr, self.exchange_data_mgr)
        self.volume_analyzer = VolumeAnalyzer(self.ohlcv_mgr, self.trade_flow_mgr)
        self.orderbook_analyzer = OrderBookAnalyzer(self.orderbook_mgr)
        self.risk_scorer = RiskScorer(self.exchange_data_mgr, self.ohlcv_mgr)
        self.signal_generator = SignalGenerator(
            self.structure_analyzer, self.volume_analyzer,
            self.orderbook_analyzer, self.risk_scorer
        )
        self.position_sizer = PositionSizer(self.config)
        self.tp_sl_calc = TPSLCalculator(self.ohlcv_mgr)
        self.order_manager = OrderManager(self.exchange, self.info, self.wallet)
        print("[OK] All managers initialized")

    async def start(self):
        """Start the trading bot"""
        print("[OK] Starting trading bot...")
        try:
            print(f"[OK] Loaded {len(self.symbols)} Tier 1 perps: {self.symbols}")
            await self._initial_load()
            # use an asyncio Event for shutdown notification to avoid creating tasks inside signal handlers
            loop = asyncio.get_running_loop()
            self._shutdown_event = asyncio.Event()
            def _set_shutdown_event():
                try:
                    self._shutdown_event.set()
                except Exception:
                    pass

            try:
                loop.add_signal_handler(signal.SIGINT, lambda: loop.call_soon_threadsafe(_set_shutdown_event))
                loop.add_signal_handler(signal.SIGTERM, lambda: loop.call_soon_threadsafe(_set_shutdown_event))
            except NotImplementedError:
                # Windows fallback: use signal.signal to set the event
                def _sig_handler(sig, frame):
                    try:
                        loop.call_soon_threadsafe(_set_shutdown_event)
                    except Exception:
                        pass
                signal.signal(signal.SIGINT, _sig_handler)
                signal.signal(signal.SIGTERM, _sig_handler)

            tasks = [
                asyncio.create_task(self._poll_prices()),
                asyncio.create_task(self._poll_orderbook()),
                asyncio.create_task(self._poll_account()),
                asyncio.create_task(self._poll_candles()),
                asyncio.create_task(self._signal_loop()),
                asyncio.create_task(self._monitor_loop())
            ]
            # keep a reference so shutdown can cancel them
            self.polling_tasks = tasks

            # wait until shutdown event is set (by signal), or until tasks finish with error
            await self._shutdown_event.wait()
            # once event set, perform shutdown
            await self._shutdown('signal')
        except KeyboardInterrupt:
            print("\n[OK] Shutting down...")
            self.db.close()
        except Exception as e:
            print(f"[ERROR] Bot error: {e}")
            self.db.close()

    async def _shutdown(self, reason: str = 'manual'):
        print(f"[SHUTDOWN] Received {reason}, cancelling tasks...")
        try:
            # Cancel polling tasks
            for t in list(self.polling_tasks or []):
                try:
                    t.cancel()
                except Exception:
                    pass
            # Wait for tasks to finish cancelling
            if self.polling_tasks:
                await asyncio.gather(*self.polling_tasks, return_exceptions=True)
            # Close DB and other resources
            try:
                self.db.close()
            except Exception:
                pass

            # Close SDK HTTP sessions if present to release sockets/threads
            try:
                if hasattr(self, 'exchange'):
                    api_obj = getattr(self.exchange, 'api', None)
                    if api_obj and hasattr(api_obj, 'session'):
                        try:
                            api_obj.session.close()
                        except Exception:
                            pass
                    # some SDKs keep session on exchange.session
                    if hasattr(self.exchange, 'session'):
                        try:
                            self.exchange.session.close()
                        except Exception:
                            pass
            except Exception:
                pass
            try:
                if hasattr(self, 'info'):
                    api_obj = getattr(self.info, 'api', None)
                    if api_obj and hasattr(api_obj, 'session'):
                        try:
                            api_obj.session.close()
                        except Exception:
                            pass
            except Exception:
                pass

            # Shutdown the event loop default executor to stop worker threads
            try:
                loop = asyncio.get_running_loop()
                await loop.shutdown_default_executor()
            except Exception:
                pass

            print("[SHUTDOWN] Graceful shutdown complete.")
            # Some third-party SDKs spawn non-daemon threads which can keep
            # the Python process alive even after asyncio cleanup. Detect
            # any remaining non-daemon threads and forcibly exit as a
            # last-resort to return the terminal to usable state.
            try:
                import threading
                non_daemon = [t for t in threading.enumerate() if not t.daemon and t is not threading.current_thread()]
                if non_daemon:
                    try:
                        names = [t.name for t in non_daemon]
                        print(f"[SHUTDOWN] Non-daemon threads still alive: {names}")
                    except Exception:
                        pass
                    # Force exit to ensure terminal is reusable (last resort)
                    os._exit(0)
            except Exception:
                pass
        except Exception as e:
            print(f"[SHUTDOWN] Error during shutdown: {e}")

    async def _fetch_all_perp_symbols(self):
        """Fetch all tradeable perp symbols from Hyperliquid"""
        # This assumes the Info client has a method like all_mids() or similar that returns all perps
        try:
            if hasattr(self.info, 'all_mids'):
                res = self.info.all_mids()
            elif hasattr(self.info, 'mids'):
                res = self.info.mids()
            else:
                res = None

            if hasattr(res, 'is_ok') and res.is_ok():
                data = res.unwrap()
                self.symbols = list(data.keys())
            elif isinstance(res, dict):
                self.symbols = list(res.keys())
            else:
                self.symbols = ['BTC', 'ETH']  # fallback
        except Exception as e:
            print(f"[ERROR] Could not fetch all perps: {e}")
            self.symbols = ['BTC', 'ETH']

    async def _initial_load(self):
        """Load initial data"""
        print("[OK] Loading initial data...")
        await self.exchange_data_mgr.fetch_prices()
        await self.exchange_data_mgr.fetch_account_state()
        for symbol in self.symbols:
            await self.ohlcv_mgr.fetch_candles(symbol, '1d', 200)
            await self.ohlcv_mgr.fetch_candles(symbol, '4h', 200)
            await self.ohlcv_mgr.fetch_candles(symbol, '1h', 200)
            await self.ohlcv_mgr.fetch_candles(symbol, '15m', 200)
        await self.exchange_data_mgr.fetch_funding_rates()
        print("[OK] Initial data loaded")

    async def _poll_prices(self):
        """Poll prices every 1 second"""
        print("[POLLING] Prices every 1 second")
        count = 0
        while True:
            try:
                await self.exchange_data_mgr.fetch_prices()
                count += 1
                if count % 10 == 0:
                    print(f"[OK] Fetched prices ({count} cycles)")
                    prices = self.exchange_data_mgr.prices
                    if prices:
                        print(f"    Sample: {list(prices.items())[:2]}")
                await asyncio.sleep(1)
            except Exception as e:
                print(f"[ERROR] Price poll: {e}")
                import traceback
                traceback.print_exc()
                await asyncio.sleep(5)

    async def _poll_orderbook(self):
        """Poll orderbook every 1-2 seconds"""
        print(f"[POLLING] Orderbook every 2 seconds for {self.symbols}")
        while True:
            try:
                for symbol in self.symbols:
                    await self.orderbook_mgr.fetch_orderbook(symbol)
                    ob_data = self.orderbook_mgr.get_latest_orderbook(symbol)
                    if ob_data:
                        self.db.save_orderbook(ob_data)
                        print(f"[OK] Orderbook {symbol}: bid={ob_data.get('best_bid', 0):.2f}, ask={ob_data.get('best_ask', 0):.2f}")
                await asyncio.sleep(2)
            except Exception as e:
                print(f"[ERROR] Orderbook poll: {e}")
                import traceback
                traceback.print_exc()
                await asyncio.sleep(5)

    async def _poll_account(self):
        """Poll account state every 5-10 seconds"""
        print("[POLLING] Account every 5 seconds")
        count = 0
        while True:
            try:
                await self.exchange_data_mgr.fetch_account_state()
                count += 1
                if self.exchange_data_mgr.account_state:
                    self.db.save_account_state(self.exchange_data_mgr.account_state)
                    if count % 2 == 0:
                        state = self.exchange_data_mgr.account_state
                        print(f"[OK] Account updated: Balance=${state.get('account_value', 0):.2f}, Positions={state.get('num_positions', 0)}")
                await asyncio.sleep(5)
            except Exception as e:
                print(f"[ERROR] Account poll: {e}")
                import traceback
                traceback.print_exc()
                await asyncio.sleep(10)

    async def _poll_candles(self):
        """Poll candle data based on timeframes"""
        print(f"[POLLING] Candles every 60 seconds for {self.symbols}")
        while True:
            try:
                for symbol in self.symbols:
                    result = await self.ohlcv_mgr.fetch_candles(symbol, '1h')
                    if result:
                        print(f"[OK] Candles {symbol}: fetched {len(result) if isinstance(result, list) else 1}")
                    for candles in self.ohlcv_mgr.candles_cache.get(symbol, {}).items():
                        interval, candle_list = candles
                        if candle_list:
                            for candle in candle_list[-1:]:
                                processed = {
                                    'timestamp': int(float(candle.get('t', 0))),
                                    'coin': symbol,
                                    'interval': interval,
                                    'open': float(candle.get('o', 0)),
                                    'high': float(candle.get('h', 0)),
                                    'low': float(candle.get('l', 0)),
                                    'close': float(candle.get('c', 0)),
                                    'volume': float(candle.get('v', 0))
                                }
                                self.db.save_ohlcv(processed)
                await asyncio.sleep(60)
            except Exception as e:
                print(f"[ERROR] Candle poll: {e}")
                import traceback
                traceback.print_exc()
                await asyncio.sleep(60)

    async def _signal_loop(self):
        """Generate signals and execute trades"""
        import logging
        logger = logging.getLogger("Orchestrator")
        print(f"[POLLING] Signals every 10 seconds for {self.symbols}")
        while True:
            try:
                for symbol in self.symbols:
                    signal = await self.signal_generator.generate_signal(symbol, self.exchange_data_mgr)
                    if signal and signal.get('confidence', 0) > 0.6:
                        # --- Calculate ATR for TP/SL ---
                        h1_candles = self.ohlcv_mgr.get_candles(symbol, '1h')
                        closes = [float(c.get('c', 0)) for c in h1_candles[-200:]] if h1_candles else []
                        highs = [float(c.get('h', 0)) for c in h1_candles[-200:]] if h1_candles else []
                        lows = [float(c.get('l', 0)) for c in h1_candles[-200:]] if h1_candles else []
                        atr = self.ohlcv_mgr.calculate_atr(highs, lows, closes, 14) if closes and highs and lows else 0

                        # --- Calculate TP/SL ---
                        tpsl = self.tp_sl_calc.calculate_tp_sl(
                            symbol,
                            signal['direction'],
                            signal['entry_price'],
                            signal['confidence'],
                            atr
                        )
                        signal['stop_loss'] = tpsl['stop_loss']
                        signal['take_profits'] = tpsl['take_profits']
                        signal['risk_amount'] = tpsl['risk_amount']
                        signal['reward_ratios'] = tpsl['reward_ratios']
                        signal['confidence_multiplier'] = tpsl['confidence_multiplier']

                        # --- Get account balance ---
                        # Use ExchangeDataManager to fetch and normalize account state
                        account_state = await self.exchange_data_mgr.fetch_account_state()
                        account_balance = float(account_state.get('account_value', 0)) if account_state else 0
                        logger.info(f"💰 Account Balance: ${account_balance:,.2f}")

                        # --- Calculate position size ---
                        position_size = self.position_sizer.calculate_size(
                            account_balance=account_balance,
                            entry_price=signal['entry_price'],
                            stop_loss=tpsl['stop_loss'],
                            confidence=signal['confidence']
                        )

                        # --- Execute trade (adaptive TP/SL) ---
                        result = await self.order_manager.execute_trade_with_tpsl(
                            coin=symbol,
                            direction=signal['direction'],
                            entry_price=signal['entry_price'],
                            position_size=position_size,
                            stop_loss=tpsl['stop_loss'],
                            take_profits=tpsl['take_profits'],
                            use_market_order=("market" == "market")
                        )
                        if result.get('status') == 'success':
                            logger.info("✅ Trade executed successfully!")
                        else:
                            logger.error(f"❌ Trade failed: {result.get('error')}")

                        signal_id = self.db.save_signal(signal)
                        self.active_signals[signal_id] = signal
                        print(f"[SIGNAL] {signal['direction']} {symbol} @ {signal['confidence']:.2%}")
                    else:
                        print(f"[DEBUG] {symbol}: Low confidence signal")
                await asyncio.sleep(10)
            except Exception as e:
                print(f"[ERROR] Signal loop: {e}")
                import traceback
                traceback.print_exc()
                await asyncio.sleep(10)

    async def _monitor_loop(self):
        """Monitor open trades"""
        while True:
            try:
                for trade_id, trade in list(self.order_manager.open_trades.items()):
                    await self.order_manager.monitor_position(trade_id)
                await asyncio.sleep(5)
            except Exception as e:
                print(f"[ERROR] Monitor loop: {e}")
                await asyncio.sleep(5)

async def main():
    orchestrator = TradingBotOrchestrator()
    await orchestrator.start()

if __name__ == "__main__":
    asyncio.run(main())
