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

    # Asset indices for Hyperliquid perps
    ASSET_INDICES = {
        'BTC': 0,
        'ETH': 1,
        'SOL': 9,
        'HYPE': 10,
        'DOGE': 7,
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

    def _calculate_maker_price(self, coin: str, is_buy: bool, current_bid: float, current_ask: float) -> float:
        """
        Calculate price 1 tick inside the spread for maker rebate optimization.
        
        For buy orders: place at (bid + 1 tick)
        For sell orders: place at (ask - 1 tick)
        
        This maximizes the chance of getting filled with maker rebate instead of taker fee.
        """
        tick = self.TICK_SIZES.get(coin.upper(), 1e-8)
        
        if is_buy:
            # Buy: place 1 tick above the bid
            price = current_bid + tick
            price = self._round_price(coin, price)
        else:
            # Sell: place 1 tick below the ask
            price = current_ask - tick
            price = self._round_price(coin, price)
        
        return self._sanitize_float(price)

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

    async def execute_trade_batch_order(
        self,
        coin: str,
        direction: str,
        entry_price: float,
        position_size: float,
        stop_loss: float,
        take_profits: List[Tuple[float, float]],
        use_market_order: bool = False,
        optimize_for_maker: bool = True,
    ) -> Dict:
        """Execute trade using batch order (entry + TPs + SL in single request).
        
        This uses exchange.order with grouping="normalTpsl" to place entry, take profits,
        and stop loss in a single atomic request.
        
        Args:
            coin: Trading coin (e.g., 'BTC', 'ETH')
            direction: "LONG" or "SHORT"
            entry_price: Entry price
            position_size: Position size
            stop_loss: Stop loss price
            take_profits: List of (price, percentage) tuples
            use_market_order: If True, use market entry order
            optimize_for_maker: If True, place limit orders 1 tick inside spread for maker rebate
            
        Returns:
            Dict with status and order details
        """
        import logging
        logger = logging.getLogger("OrderManager")
        
        is_buy = (direction == "LONG")
        logger.info(f"\n{'='*60}")
        logger.info(f"🚀 BATCH EXECUTING {direction} TRADE - {coin}")
        logger.info(f"{'='*60}")
        
        try:
            # Validate and round
            entry_price = float(entry_price)
            position_size = float(position_size)
            stop_loss = float(stop_loss)
            
            entry_price = self._round_price(coin, entry_price)
            position_size = self._round_size(coin, position_size)
            stop_loss = self._round_price(coin, stop_loss)
            
            # Check minimum position size
            min_size = self._get_min_size(coin)
            if position_size < min_size:
                logger.warning(
                    f"⚠️ Position size {position_size} below minimum {min_size} {coin}; "
                    "adapting to minimum and proceeding."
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
            
            # Get asset index
            asset_index = self.ASSET_INDICES.get(coin.upper())
            if asset_index is None:
                error_msg = f"Unknown asset: {coin}"
                logger.error(f"❌ {error_msg}")
                return {'status': 'error', 'error': error_msg}
            
            # Build batch order request
            orders = []
            
            # --- IMPROVEMENT 4: Optimize entry price for maker rebate ---
            final_entry_price = entry_price
            if optimize_for_maker and not use_market_order:
                # Try to get current orderbook spread
                try:
                    # This is a placeholder - in production, you'd fetch actual bid/ask
                    # For now, we'll use a conservative approach: place limit at (current_price - 1 tick) for buys
                    # and (current_price + 1 tick) for sells to improve maker fill likelihood
                    tick = self.TICK_SIZES.get(coin.upper(), 1e-8)
                    if is_buy:
                        # For buys, place 1 tick below to be more inside the spread
                        final_entry_price = entry_price - tick
                    else:
                        # For sells, place 1 tick above to be more inside the spread
                        final_entry_price = entry_price + tick
                    final_entry_price = self._round_price(coin, final_entry_price)
                    logger.info(f"[MAKER REBATE] Optimized entry from ${entry_price:,.2f} to ${final_entry_price:,.2f}")
                except Exception as e:
                    logger.warning(f"[MAKER REBATE] Could not optimize price: {e}")
                    final_entry_price = entry_price
            
            # 1. Entry order
            entry_order = {
                "a": asset_index,
                "b": is_buy,  # True for buy, False for sell
                "p": self._sanitize_float(final_entry_price),
                "s": self._sanitize_float(position_size),
                "r": False,  # Not reduce only
                "t": {"limit": {"tif": "Gtc"}} if not use_market_order else {"market": {}}
            }
            orders.append(entry_order)
            logger.info(f"\n[1/{len(adapted_tps)+2}] Entry order configured")
            
            # 2. Take profit orders
            for i, (tp_price, tp_pct) in enumerate(adapted_tps, 1):
                tp_price = float(tp_price)
                tp_price = self._round_price(coin, tp_price)
                tp_size = position_size * tp_pct
                tp_size = self._round_size(coin, tp_size)
                
                if tp_size < min_size:
                    logger.warning(f"Skipping TP{i}: size {tp_size} < {min_size}")
                    continue
                
                tp_order = {
                    "a": asset_index,
                    "b": not is_buy,  # Opposite of entry
                    "p": self._sanitize_float(tp_price),
                    "s": self._sanitize_float(tp_size),
                    "r": True,  # MUST be reduce only for trigger orders
                    "t": {
                        "trigger": {
                            "isMarket": True,
                            "triggerPx": self._sanitize_float(tp_price),
                            "tpsl": "tp"
                        }
                    }
                }
                orders.append(tp_order)
                logger.info(f"[{i+1}/{len(adapted_tps)+2}] TP{i} @ ${tp_price:,.2f} ({tp_pct*100:.1f}%) configured")
            
            # 3. Stop loss order
            sl_order = {
                "a": asset_index,
                "b": not is_buy,  # Opposite of entry
                "p": self._sanitize_float(stop_loss),
                "s": self._sanitize_float(position_size),
                "r": True,  # MUST be reduce only
                "t": {
                    "trigger": {
                        "isMarket": True,
                        "triggerPx": self._sanitize_float(stop_loss),
                        "tpsl": "sl"
                    }
                }
            }
            orders.append(sl_order)
            logger.info(f"[{len(adapted_tps)+2}/{len(adapted_tps)+2}] SL @ ${stop_loss:,.2f} configured")
            
            # Build batch order request
            batch_request = {
                "grouping": "normalTpsl",
                "orders": orders
            }
            
            logger.info(f"\n[EXECUTING] Submitting batch order with {len(orders)} orders...")
            result = await self._maybe_call(self.exchange.order, batch_request)
            
            # Normalize result
            if hasattr(result, 'is_ok'):
                if not result.is_ok():
                    error_msg = f"Batch order failed: {result}"
                    logger.error(f"❌ {error_msg}")
                    return {'status': 'error', 'error': error_msg}
                batch_result = result.unwrap()
            elif isinstance(result, dict):
                batch_result = result
            else:
                batch_result = {'raw': str(result)}
            
            logger.info(f"\n{'='*60}")
            logger.info("✅ BATCH ORDER EXECUTED")
            logger.info(f"{'='*60}")
            
            return {
                'status': 'success',
                'coin': coin,
                'direction': direction,
                'entry_price': entry_price,
                'position_size': position_size,
                'stop_loss': stop_loss,
                'take_profits': adapted_tps,
                'batch_result': batch_result,
                'num_orders': len(orders)
            }
            
        except Exception as e:
            logger.error(f"❌ Batch order error: {e}", exc_info=True)
            return {'status': 'error', 'error': str(e)}

    async def _maybe_call(self, fn, *args, **kwargs):
        # If fn is an async function, await it directly.
        if inspect.iscoroutinefunction(fn):
            return await fn(*args, **kwargs)
        # Otherwise run in thread executor to avoid blocking the event loop
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, functools.partial(fn, *args, **kwargs))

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
