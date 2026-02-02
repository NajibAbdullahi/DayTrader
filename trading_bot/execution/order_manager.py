"""
Order Manager - Handles order placement and monitoring
"""
import uuid
from datetime import datetime
from typing import Optional, Dict, List, Tuple
from decimal import Decimal, ROUND_DOWN
import inspect
import asyncio
import functools
from hyperliquid.exchange import Exchange

class OrderManager:
    TICK_SIZES = {
        'BTC': 1.0,
        'ETH': 0.1,
        'SOL': 0.01,
        'HYPE': 0.001,
    }

    MIN_SIZES = {
        'BTC': 0.001,
        'ETH': 0.01,
        'SOL': 0.1,
        'HYPE': 1.0,
        'DOGE': 10.0,
    }

    def _round_price(self, coin: str, price: float) -> float:
        try:
            tick = float(self.TICK_SIZES.get(coin.upper(), 1e-8))
            # Use ROUND_DOWN to avoid exceeding allowed tick increments
            q = Decimal(str(tick))
            d = Decimal(str(float(price))).quantize(q, rounding=ROUND_DOWN)
            return float(d)
        except Exception:
            try:
                return float(price)
            except Exception:
                return price
    def _sanitize_float(self, x: float) -> float:
        try:
            # convert numpy types to native str then Decimal to avoid binary float issues
            d = Decimal(str(float(x))).quantize(Decimal('0.00000001'), rounding=ROUND_DOWN)
            return float(d)
        except Exception:
            try:
                return round(float(x), 8)
            except Exception:
                return x

    def _get_min_size(self, coin: str) -> float:
        return float(self.MIN_SIZES.get(coin.upper(), 0.0001))

    def _round_size(self, coin: str, size: float) -> float:
        try:
            d = Decimal(str(float(size))).quantize(Decimal('0.00000001'), rounding=ROUND_DOWN)
            return float(d)
        except Exception:
            try:
                return round(float(size), 8)
            except Exception:
                return size

    def can_execute_with_tpsl(self, coin: str, position_size: float, take_profits: List[Tuple[float, float]]) -> Tuple[bool, str]:
        """Check if a position size can be split into viable TPs."""
        min_size = self._get_min_size(coin)
        tp_sizes = []
        for tp_price, tp_pct in take_profits:
            tp_size = position_size * tp_pct
            tp_size = self._round_size(coin, tp_size)
            tp_sizes.append(tp_size)
        viable_tps = sum(1 for s in tp_sizes if s >= min_size)
        if viable_tps == 0:
            return False, f"All TP sizes below minimum {min_size} {coin}"
        if viable_tps < len(take_profits):
            return True, f"Only {viable_tps}/{len(take_profits)} TPs are viable"
        return True, f"{viable_tps} TPs viable"

    def adapt_take_profits(self, coin: str, position_size: float, take_profits: List[Tuple[float, float]]) -> List[Tuple[float, float]]:
        """Adapt TP levels to ensure each TP meets minimum size; combine or redistribute as needed."""
        min_size = self._get_min_size(coin)
        viable = []
        small = []
        for tp_price, tp_pct in take_profits:
            tp_size = position_size * tp_pct
            tp_size = self._round_size(coin, tp_size)
            if tp_size >= min_size:
                viable.append((tp_price, tp_pct))
            else:
                small.append((tp_price, tp_pct))
        if len(viable) == 0:
            # combine into single TP at furthest price
            furthest_price = take_profits[-1][0]
            return [(furthest_price, 1.0)]
        if small:
            small_pct = sum(p for _, p in small)
            # add to last viable TP
            last_price, last_pct = viable[-1]
            viable[-1] = (last_price, last_pct + small_pct)
        return viable

    async def execute_trade_with_tpsl(
        self,
        coin: str,
        direction: str,
        entry_price: float,
        position_size: float,
        stop_loss: float,
        take_profits: List[Tuple[float, float]],
        use_market_order: bool = False,
    ) -> Dict:
        """Execute trade with adaptive TP/SL (auto-adapt and proceed).

        Returns a dict with status and result details.
        """
        import logging
        logger = logging.getLogger("OrderManager")
        is_buy = (direction == "LONG")
        logger.info(f"\n{'='*60}")
        logger.info(f"🚀 EXECUTING {direction} TRADE - {coin}")
        logger.info(f"{'='*60}")

        try:
            # Validate and round
            entry_price = float(entry_price)
            position_size = float(position_size)
            stop_loss = float(stop_loss)

            entry_price = self._round_price(coin, entry_price)
            position_size = self._round_size(coin, position_size)
            stop_loss = self._round_price(coin, stop_loss)

            # Check minimum position size — if below min, adapt to minimum and proceed
            min_size = self._get_min_size(coin)
            if position_size < min_size:
                logger.warning(
                    f"⚠️ Position size {position_size} below minimum {min_size} {coin}; "
                    "adapting to minimum and proceeding (this may increase actual risk)."
                )
                position_size = min_size

            logger.info(f"Entry: ${entry_price:,.2f}")
            logger.info(f"Size: {position_size} {coin}")
            logger.info(f"Stop Loss: ${stop_loss:,.2f}")

            # Adapt TPs
            logger.info("\n[VALIDATION] Checking TP viability...")
            adapted_tps = self.adapt_take_profits(coin=coin, position_size=position_size, take_profits=take_profits)
            if not adapted_tps:
                error_msg = f"Cannot create viable TPs for {position_size} {coin}"
                logger.error(f"❌ {error_msg}")
                return {'status': 'error', 'error': error_msg}

            # Place entry
            logger.info(f"\n[1/{len(adapted_tps)+2}] Placing entry...")
            if use_market_order:
                entry_res = await self._maybe_call(self.exchange.market_open, coin, is_buy=is_buy, sz=position_size)
            else:
                entry_res = await self._maybe_call(
                    self.exchange.order,
                    coin,
                    is_buy,
                    position_size,
                    entry_price,
                    {"limit": {"tif": "Gtc"}},
                    False,
                    None,
                )

            # Normalize entry result
            if hasattr(entry_res, 'is_ok'):
                if not entry_res.is_ok():
                    raise Exception(f"Entry failed: {entry_res}")
                entry_result = entry_res.unwrap()
            elif isinstance(entry_res, dict):
                entry_result = entry_res
            else:
                entry_result = {'raw': str(entry_res)}

            tp_results = []
            for i, (tp_price, tp_pct) in enumerate(adapted_tps, 1):
                logger.info(f"\n[{i+1}/{len(adapted_tps)+2}] Placing TP{i}...")
                tp_price = float(tp_price)
                tp_price = self._round_price(coin, tp_price)
                tp_size = position_size * tp_pct
                tp_size = self._round_size(coin, tp_size)
                logger.info(f"  Price: ${tp_price:,.2f}")
                logger.info(f"  Size: {tp_size} {coin} ({tp_pct*100:.1f}%)")
                if tp_size < min_size:
                    logger.error(f"❌ TP{i} still too small after adaptation!")
                    continue
                tp_order_type = {"trigger": {"triggerPx": tp_price, "isMarket": True, "tpsl": "tp"}}
                tp_res = await self._maybe_call(self.exchange.order, coin, not is_buy, tp_size, tp_price, tp_order_type, True, None)
                if hasattr(tp_res, 'is_ok'):
                    if tp_res.is_ok():
                        tp_results.append(tp_res.unwrap())
                elif isinstance(tp_res, dict):
                    tp_results.append(tp_res)

            # Place stop loss
            logger.info(f"\n[{len(adapted_tps)+2}/{len(adapted_tps)+2}] Placing Stop Loss...")
            sl_order_type = {"trigger": {"triggerPx": stop_loss, "isMarket": True, "tpsl": "sl"}}
            sl_res = await self._maybe_call(self.exchange.order, coin, not is_buy, position_size, stop_loss, sl_order_type, True, None)
            if hasattr(sl_res, 'is_ok'):
                sl_result = sl_res.unwrap() if sl_res.is_ok() else {'error': 'sl_failed'}
            elif isinstance(sl_res, dict):
                sl_result = sl_res
            else:
                sl_result = {'raw': str(sl_res)}

            logger.info(f"\n{'='*60}")
            logger.info("✅ TRADE EXECUTED")
            return {
                'status': 'success',
                'coin': coin,
                'direction': direction,
                'entry': entry_result,
                'take_profits': tp_results,
                'stop_loss': sl_result,
            }
        except Exception as e:
            logger.error(f"❌ Error: {e}", exc_info=True)
            return {'status': 'error', 'error': str(e)}

    async def _maybe_call(self, fn, *args, **kwargs):
        # If fn is an async function, await it directly.
        if inspect.iscoroutinefunction(fn):
            return await fn(*args, **kwargs)
        # Otherwise run in thread executor to avoid blocking the event loop
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, functools.partial(fn, *args, **kwargs))
    async def place_trade_with_tpsl(
        self,
        coin: str,
        direction: str,  # "LONG" or "SHORT"
        size: float,
        entry_price: float,
        stop_loss: float,
        take_profits: list,  # [(price, size_pct), ...]
        confidence: float,
        order_type: str = "limit"
    ):
        """
        Place entry, multiple take profits, and stop loss using Hyperliquid SDK trigger orders.
        """
        import logging
        logger = logging.getLogger("OrderManager")
        is_buy = (direction == "LONG")
        logger.info(f"[ORDER] Placing {direction} {coin}")
        logger.info(f"  Entry: {entry_price}, Size: {size}")
        logger.info(f"  Stop Loss: {stop_loss}")
        logger.info(f"  Take Profits: {take_profits}")
        try:
            # 1. Place Entry Order
            # sanitize sizes to 8 decimal places to satisfy SDK float_to_wire
            size = self._sanitize_float(size)

            # round & sanitize entry price to coin tick
            entry_price = self._round_price(coin, entry_price)
            entry_price = self._sanitize_float(entry_price)

            if order_type == "market":
                entry_result = await self._maybe_call(
                    self.exchange.market_open,
                    coin,
                    is_buy=is_buy,
                    sz=size
                )
            else:
                entry_order_type = self._get_entry_order_type(confidence) if hasattr(self, '_get_entry_order_type') else {"limit": {"tif": "Gtc"}}
                entry_result = await self._maybe_call(
                    self.exchange.order,
                    coin,
                    is_buy=is_buy,
                    sz=size,
                    limit_px=entry_price,
                    order_type=entry_order_type,
                    reduce_only=False
                )
            logger.info(f"[ORDER] Entry placed: {entry_result}")

            # 2. Place Take Profit Orders
            tp_results = []
            for i, (tp_price, tp_pct) in enumerate(take_profits):
                tp_size = size * tp_pct
                tp_size = self._round_size(coin, tp_size) if hasattr(self, '_round_size') else tp_size
                tp_size = self._sanitize_float(tp_size)
                if tp_size < self._get_min_size(coin) if hasattr(self, '_get_min_size') else 0.0001:
                    logger.warning(f"[ORDER] TP{i+1} size too small: {tp_size}, skipping")
                    continue
                # round & sanitize TP price
                tp_price = self._round_price(coin, tp_price)
                tp_order_type = {
                    "trigger": {
                        "triggerPx": self._sanitize_float(tp_price),
                        "isMarket": True,
                        "tpsl": "tp"
                    }
                }
                tp_result = await self._maybe_call(
                    self.exchange.order,
                    coin,
                    is_buy=not is_buy,
                    sz=tp_size,
                    limit_px=self._sanitize_float(tp_price),
                    order_type=tp_order_type,
                    reduce_only=True
                )
                logger.info(f"[ORDER] TP{i+1} placed at {tp_price} ({tp_pct*100}%): {tp_result}")
                tp_results.append(tp_result)

            # 3. Place Stop Loss Order
            sl_order_type = {
                "trigger": {
                    "triggerPx": stop_loss,
                    "isMarket": True,
                    "tpsl": "sl"
                }
            }
            # round & sanitize stop loss
            stop_loss = self._round_price(coin, stop_loss)
            sl_size = self._sanitize_float(size)
            sl_result = await self._maybe_call(
                self.exchange.order,
                coin,
                is_buy=not is_buy,
                sz=sl_size,
                limit_px=self._sanitize_float(stop_loss),
                order_type={
                    "trigger": {
                        "triggerPx": self._sanitize_float(stop_loss),
                        "isMarket": True,
                        "tpsl": "sl"
                    }
                },
                reduce_only=True
            )
            logger.info(f"[ORDER] Stop Loss placed at {stop_loss}: {sl_result}")

            return {
                'status': 'success',
                'entry': entry_result,
                'take_profits': tp_results,
                'stop_loss': sl_result,
                'coin': coin,
                'direction': direction,
                'size': size,
                'entry_price': entry_price
            }
        except Exception as e:
            logger.error(f"[ORDER] Error placing trade: {e}")
            return {
                'status': 'error',
                'error': str(e)
            }

    def __init__(self, exchange_client: Exchange, info_client, wallet_address: str):
        self.exchange = exchange_client
        self.info = info_client
        self.wallet = wallet_address
        self.open_trades = {}

    async def place_entry_order(self, coin: str, direction: str, size: float, entry_price: float,
                               stop_loss: float, take_profits: Dict, confidence: float) -> Optional[str]:
        try:
            trade_id = str(uuid.uuid4())
            is_buy = direction == 'LONG'
            order_type = 'limit' if confidence > 0.85 else 'limit'
            order_sz = self._sanitize_float(size)
            entry_price = self._sanitize_float(entry_price)
            result = await self._maybe_call(
                self.exchange.order,
                coin,
                is_buy=is_buy,
                sz=order_sz,
                limit_px=entry_price,
                order_type=order_type,
                reduce_only=False
            )
            if hasattr(result, 'is_ok'):
                if not result.is_ok():
                    print(f"[ERROR] Order failed for {coin}")
                    return None
                order_data = result.unwrap()
            elif isinstance(result, dict):
                order_data = result
            else:
                print(f"[ERROR] Unexpected order result type: {type(result)}")
                return None
            timestamp = int(datetime.utcnow().timestamp() * 1000)
            self.open_trades[trade_id] = {
                'trade_id': trade_id,
                'timestamp': timestamp,
                'coin': coin,
                'direction': direction,
                'entry_price': entry_price,
                'size': size,
                'stop_loss': stop_loss,
                'take_profits': take_profits,
                'confidence': confidence,
                'status': 'OPEN',
                'entry_time': timestamp,
                'order_data': order_data
            }
            print(f"[OK] Trade placed: {coin} {direction} {size} @ {entry_price}")
            return trade_id
        except Exception as e:
            print(f"[ERROR] Order placement: {e}")
            return None

    async def monitor_position(self, trade_id: str) -> Optional[Dict]:
        try:
            if trade_id not in self.open_trades:
                return None
            trade = self.open_trades[trade_id]
            coin = trade['coin']
            # Info client methods are synchronous
            if hasattr(self.info, 'all_mids'):
                prices = self.info.all_mids()
            elif hasattr(self.info, 'mids'):
                prices = self.info.mids()
            else:
                prices = {}
            current_price = float(prices.get(coin, 0))
            if current_price <= 0:
                return None
            if hasattr(self.info, 'user_state'):
                state = self.info.user_state(self.wallet)
            else:
                state = {}
            for pos in state.get('assetPositions', []):
                if pos['position']['coin'] == coin:
                    size = float(pos['position']['szi'])
                    unrealized_pnl = float(pos['position']['unrealizedPnl'])
                    trade['current_price'] = current_price
                    trade['current_size'] = size
                    trade['unrealized_pnl'] = unrealized_pnl
                    tp_data = trade['take_profits']
                    if trade['direction'] == 'LONG':
                        if current_price >= tp_data['tp1']['price'] and not trade.get('tp1_hit'):
                            await self._close_partial(coin, size * 0.4)
                            trade['tp1_hit'] = True
                        if current_price >= tp_data['tp2']['price'] and not trade.get('tp2_hit'):
                            await self._close_partial(coin, size * 0.4)
                            trade['tp2_hit'] = True
                    else:  # SHORT
                        if current_price <= tp_data['tp1']['price'] and not trade.get('tp1_hit'):
                            await self._close_partial(coin, abs(size) * 0.4)
                            trade['tp1_hit'] = True
                        if current_price <= tp_data['tp2']['price'] and not trade.get('tp2_hit'):
                            await self._close_partial(coin, abs(size) * 0.4)
                            trade['tp2_hit'] = True
                    return trade
            return None
        except Exception as e:
            print(f"[ERROR] Monitor position: {e}")
            return None

    async def _close_partial(self, coin: str, size: float):
        try:
            close_sz = self._sanitize_float(size)
            result = await self._maybe_call(
                self.exchange.order,
                coin,
                is_buy=False,
                sz=close_sz,
                limit_px=None,
                order_type='market',
                reduce_only=True
            )
            if hasattr(result, 'is_ok'):
                if result.is_ok():
                    print(f"[OK] Closed {size} {coin}")
            elif isinstance(result, dict):
                print(f"[OK] Closed {size} {coin}")
        except Exception as e:
            print(f"[ERROR] Close partial: {e}")

    def close_trade(self, trade_id: str):
        if trade_id in self.open_trades:
            self.open_trades[trade_id]['status'] = 'CLOSED'
            return True
        return False
