"""
Bot Orchestrator - Main coordinator for all trading bot components
Manages data collection, signal generation, and execution
"""
import asyncio
import signal
import os
import json
from datetime import datetime, timedelta
from typing import Dict, Optional
import yaml
import eth_account
from hyperliquid.exchange import Exchange
from hyperliquid.info import Info
from hyperliquid.utils import constants
from data import OrderBookManager, TradeFlowManager, OHLCVManager, ExchangeDataManager
from signals import StructureAnalyzer, VolumeAnalyzer, OrderBookAnalyzer, RiskScorer, SignalGenerator, AdvancedMetricsAnalyzer, UnifiedAlphaScorer
from risk import PositionSizer, TPSLCalculator
from execution import OrderManager
from db import TradingDatabase

class TradingBotOrchestrator:
    def __init__(self, config_path: str = "config.yaml"):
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
        # Circuit breaker tracking
        self.daily_loss_tracking = {
            'date': datetime.utcnow().date(),
            'starting_balance': None,
            'current_balance': None,
            'daily_loss': 0.0,
            'max_daily_loss_pct': self.config.get('trading', {}).get('max_daily_loss', 0.10),
            'is_circuit_broken': False
        }
        # Volatility tracking
        self.volatility_cache = {}  # {coin: {'atr': float, 'updated_at': datetime}}
        self.min_atr_threshold = 0.0001  # Minimum ATR as % of price to consider trading

    def _load_config(self, config_path: str) -> Dict:
        if not os.path.exists(config_path):
            return {
                'trading': {'risk_per_trade': 0.01, 'symbols': ['BTC', 'ETH']},
                'tp_levels': {'tp1': {'r_multiple': 1.5}, 'tp2': {'r_multiple': 3.0}, 'tp3': {'r_multiple': 5.0}},
                'polling': {'orderbook': 1, 'account': 5, 'candles': 60}
            }
        with open(config_path, 'r') as f:
            return yaml.safe_load(f)

    def _init_sdk(self):
        """Initialize Hyperliquid SDK clients"""
        # Try to get credentials from config.yaml first, then fall back to environment variables
        wallet_address = None
        private_key = None
        
        if self.config and 'exchanges' in self.config and 'hyperliquid' in self.config['exchanges']:
            hl_config = self.config['exchanges']['hyperliquid']
            wallet_address = hl_config.get('api_key')
            private_key = hl_config.get('api_secret')
        
        # Fall back to environment variables if not in config
        if not wallet_address:
            wallet_address = os.getenv('WALLET_ADDRESS')
        if not private_key:
            private_key = os.getenv('WALLET_SECRET_KEY')
        
        if not wallet_address or not private_key:
            raise ValueError("Set WALLET_ADDRESS and WALLET_SECRET_KEY in config.yaml (exchanges.hyperliquid.api_key and api_secret) or environment variables")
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
        self.advanced_metrics = AdvancedMetricsAnalyzer(self.ohlcv_mgr, self.orderbook_mgr, self.exchange_data_mgr)
        
        # --- MASTER SIGNAL SCORER ---
        self.unified_alpha = UnifiedAlphaScorer(self.ohlcv_mgr, self.orderbook_mgr, self.exchange_data_mgr, self.trade_flow_mgr)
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

    def _check_volatility_filter(self, coin: str, atr: float, current_price: float) -> tuple[bool, str]:
        """
        Check if volatility is sufficient to trade.
        
        Returns: (can_trade, reason)
        """
        if not atr or not current_price or current_price == 0:
            return False, "Invalid ATR or price data"
        
        # Calculate ATR as percentage of current price
        atr_pct = (atr / current_price) * 100
        
        # Minimum volatility threshold (configurable, default 0.1%)
        min_vol_threshold = self.config.get('trading', {}).get('min_volatility_pct', 0.1)
        
        if atr_pct < min_vol_threshold:
            return False, f"Low volatility: ATR={atr_pct:.4f}% (threshold={min_vol_threshold}%)"
        
        return True, f"Volatility OK: ATR={atr_pct:.4f}%"

    def _check_circuit_breaker(self, account_balance: float) -> tuple[bool, str]:
        """
        Check if daily loss limit has been exceeded (Circuit Breaker).
        
        Returns: (can_trade, reason)
        """
        import logging
        logger = logging.getLogger("Orchestrator")
        
        today = datetime.utcnow().date()
        
        # Reset if it's a new day
        if today != self.daily_loss_tracking['date']:
            self.daily_loss_tracking['date'] = today
            self.daily_loss_tracking['starting_balance'] = account_balance
            self.daily_loss_tracking['current_balance'] = account_balance
            self.daily_loss_tracking['daily_loss'] = 0.0
            self.daily_loss_tracking['is_circuit_broken'] = False
            logger.info(f"[CIRCUIT BREAKER] New day reset. Starting balance: ${account_balance:,.2f}")
        
        # Update current balance
        if self.daily_loss_tracking['starting_balance'] is None:
            self.daily_loss_tracking['starting_balance'] = account_balance
        
        self.daily_loss_tracking['current_balance'] = account_balance
        
        # Calculate daily loss
        starting = self.daily_loss_tracking['starting_balance']
        daily_loss_pct = ((starting - account_balance) / starting) if starting > 0 else 0
        self.daily_loss_tracking['daily_loss'] = daily_loss_pct
        
        # Check circuit breaker
        max_loss_pct = self.daily_loss_tracking['max_daily_loss_pct']
        
        if daily_loss_pct >= max_loss_pct:
            self.daily_loss_tracking['is_circuit_broken'] = True
            logger.error(
                f"❌ [CIRCUIT BREAKER] TRIGGERED! Daily loss: {daily_loss_pct*100:.2f}% "
                f"(limit: {max_loss_pct*100:.2f}%). Stopping trading."
            )
            return False, f"Circuit breaker: daily loss {daily_loss_pct*100:.2f}% >= {max_loss_pct*100:.2f}%"
        
        if daily_loss_pct > max_loss_pct * 0.75:  # Warn at 75% of limit
            logger.warning(
                f"⚠️ [CIRCUIT BREAKER] WARNING: Daily loss {daily_loss_pct*100:.2f}% "
                f"approaching limit ({max_loss_pct*100:.2f}%)"
            )
        
        return True, f"Daily loss: {daily_loss_pct*100:.2f}% (limit: {max_loss_pct*100:.2f}%)"

    def _calculate_dynamic_move_to_breakeven(self, atr: float, current_price: float) -> float:
        """
        Calculate dynamic move_to_breakeven based on ATR.
        
        Logic: If ATR is large relative to price, move to breakeven sooner (higher R-multiple).
               If ATR is small, be more patient (lower R-multiple).
        
        Formula: move_to_breakeven_at = base_multiplier * (current_ATR / average_ATR)
        """
        if not atr or atr == 0:
            # Fallback to static config value
            return self.config.get('trading', {}).get('move_to_breakeven_at', 1.5)
        
        # Base multiplier from config (default 1.5R)
        base_multiplier = self.config.get('trading', {}).get('move_to_breakeven_at', 1.5)
        
        # Calculate ATR as percentage of price
        atr_pct = (atr / current_price) * 100 if current_price > 0 else 0
        
        # Expected volatility (can be adjusted based on market regime)
        expected_atr_pct = self.config.get('trading', {}).get('expected_atr_pct', 1.0)  # default 1%
        
        # Adjust multiplier dynamically
        if atr_pct > 0:
            volatility_ratio = atr_pct / expected_atr_pct
            # Scale between 0.8x and 2.0x the base multiplier
            # Low vol -> higher multiple (be patient), High vol -> lower multiple (move to breakeven faster)
            adjusted_multiplier = base_multiplier / (1 + (volatility_ratio * 0.5))
            adjusted_multiplier = max(0.8 * base_multiplier, min(2.0 * base_multiplier, adjusted_multiplier))
        else:
            adjusted_multiplier = base_multiplier
        
        return adjusted_multiplier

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
                        current_price = signal.get('entry_price', 0)

                        # --- IMPROVEMENT 1: Volatility Filter ---
                        can_trade_vol, vol_reason = self._check_volatility_filter(symbol, atr, current_price)
                        logger.info(f"[VOLATILITY FILTER] {symbol}: {vol_reason}")
                        if not can_trade_vol:
                            logger.warning(f"⏭️ Skipping {symbol} due to: {vol_reason}")
                            continue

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

                        # --- IMPROVEMENT 3: Circuit Breaker (Daily Loss Limit) ---
                        can_trade_cb, cb_reason = self._check_circuit_breaker(account_balance)
                        logger.info(f"[CIRCUIT BREAKER] {cb_reason}")
                        if not can_trade_cb:
                            logger.error(f"🛑 {cb_reason}. Stopping all trading.")
                            # Trigger shutdown
                            if self._shutdown_event:
                                self._shutdown_event.set()
                            continue

                        # --- IMPROVEMENT 2: Dynamic move_to_breakeven ---
                        dynamic_move_be = self._calculate_dynamic_move_to_breakeven(atr, current_price)
                        logger.info(f"[DYNAMIC MOVE_TO_BREAKEVEN] ATR-adjusted: {dynamic_move_be:.2f}R (static would be: 1.5R)")
                        # Store for later use in position monitoring
                        signal['dynamic_move_to_breakeven'] = dynamic_move_be

                        # ================================================================
                        # UNIFIED ALPHA SCORING - Master Signal Filter
                        # ================================================================
                        # This is the ONLY signal filter. It combines all 6 metrics into
                        # a coherent framework: Filter → Confirm → Execute
                        # ================================================================
                        
                        alpha_score = self.unified_alpha.calculate_unified_alpha_score(
                            coin=symbol,
                            direction=signal['direction']
                        )
                        
                        # Store alpha score with signal for later analysis
                        signal['alpha_score'] = alpha_score['total_score']
                        signal['alpha_conviction'] = alpha_score['conviction']
                        signal['alpha_recommendation'] = alpha_score['recommendation']
                        signal['alpha_components'] = alpha_score['components']
                        
                        # ================================================================
                        # APPLY UNIFIED ALPHA RECOMMENDATION
                        # ================================================================
                        
                        if alpha_score['recommendation'] == 'AVOID':
                            logger.warning(
                                f"🛑 [UNIFIED ALPHA] Trade REJECTED. "
                                f"Score: {alpha_score['total_score']:.1f}/200. "
                                f"Reason: Critical conditions detected."
                            )
                            continue
                        
                        if alpha_score['recommendation'] == 'WAIT':
                            logger.info(
                                f"⏳ [UNIFIED ALPHA] Trade WAITING for better conditions. "
                                f"Score: {alpha_score['total_score']:.1f}/200. "
                                f"Conviction: {alpha_score['conviction']}"
                            )
                            continue
                        
                        # Only proceed if recommendation is TAKE_TRADE
                        if alpha_score['recommendation'] != 'TAKE_TRADE':
                            logger.info(
                                f"[UNIFIED ALPHA] No clear signal. "
                                f"Score: {alpha_score['total_score']:.1f}/200."
                            )
                            continue
                        
                        logger.info(
                            f"✅ [UNIFIED ALPHA] Trade APPROVED. "
                            f"Score: {alpha_score['total_score']:.1f}/200 ({alpha_score['conviction']}). "
                            f"Proceeding with execution..."
                        )

                        # --- Calculate position size ---
                        position_size = self.position_sizer.calculate_size(
                            account_balance=account_balance,
                            entry_price=signal['entry_price'],
                            stop_loss=tpsl['stop_loss'],
                            confidence=signal['confidence']
                        )

                        # --- IMPROVEMENT 4: Optimize for Maker Rebate (1 tick inside spread) ---
                        # This will be handled in the order_manager when placing the order
                        # For now, just log that it's enabled
                        if self.config.get('trading', {}).get('use_post_only'):
                            logger.info(f"[MAKER REBATE] use_post_only=true. Order will be placed 1 tick inside spread.")

                        # --- Execute trade (batch order) ---
                        result = await self.order_manager.execute_trade_batch_order(
                            coin=symbol,
                            direction=signal['direction'],
                            entry_price=signal['entry_price'],
                            position_size=position_size,
                            stop_loss=tpsl['stop_loss'],
                            take_profits=tpsl['take_profits'],
                            use_market_order=False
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
