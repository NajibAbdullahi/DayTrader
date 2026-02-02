"""
TP/SL Calculator - Computes Take Profit and Stop Loss levels for LONG and SHORT positions
"""
from typing import List, Tuple, Dict

class TPSLCalculator:
    """
    Calculate Take Profit and Stop Loss levels for both LONG and SHORT
    """
    def __init__(self, data_manager):
        self.data_manager = data_manager

    def calculate_tp_sl(
        self,
        coin: str,
        direction: str,  # "LONG" or "SHORT"
        entry_price: float,
        confidence: float,
        atr: float
    ) -> Dict:
        """
        Calculate TP/SL levels based on position direction
        Returns dict with stop_loss, take_profits, risk_amount, reward_ratios
        """
        if direction == "LONG":
            return TPSLCalculator._calculate_long_tp_sl(
                self, coin, entry_price, confidence, atr
            )
        elif direction == "SHORT":
            return TPSLCalculator._calculate_short_tp_sl(
                self, coin, entry_price, confidence, atr
            )
        else:
            raise ValueError(f"Invalid direction: {direction}")

    # ================= LONG POSITION =================
    def _calculate_long_tp_sl(self, coin, entry_price, confidence, atr):
        # Step 1: Stop Loss
        atr_stop = entry_price - (1.5 * atr)
        swing_low = self._get_swing_low(coin, lookback=20)
        initial_stop = min(atr_stop, swing_low) if swing_low is not None else atr_stop
        min_stop_distance = entry_price * 0.003
        min_stop = entry_price - min_stop_distance
        stop_loss = min(initial_stop, min_stop)
        confidence_adjustment = 0.8 + (confidence * 0.4)
        stop_distance = entry_price - stop_loss
        adjusted_stop_distance = stop_distance * confidence_adjustment
        stop_loss = entry_price - adjusted_stop_distance
        # Step 2: Take Profits
        risk = entry_price - stop_loss
        tp1_price = entry_price + (risk * 1.5)
        tp2_price = entry_price + (risk * 3.0)
        tp3_price = entry_price + (risk * 5.0)
        resistance = self._get_resistance(coin, timeframe='4h', levels=3)
        buffer = entry_price * 0.001
        if resistance:
            tp1_price = min(tp1_price, resistance[0] - buffer)
            tp2_price = min(tp2_price, resistance[1] - buffer)
            tp3_price = min(tp3_price, resistance[2] - buffer)
        take_profits = [
            (tp1_price, 0.40),
            (tp2_price, 0.40),
            (tp3_price, 0.20)
        ]
        return {
            'stop_loss': stop_loss,
            'take_profits': take_profits,
            'risk_amount': risk,
            'reward_ratios': [1.5, 3.0, 5.0],
            'confidence_multiplier': confidence_adjustment
        }

    # ================= SHORT POSITION =================
    def _calculate_short_tp_sl(self, coin, entry_price, confidence, atr):
        # Step 1: Stop Loss
        atr_stop = entry_price + (1.5 * atr)
        swing_high = self._get_swing_high(coin, lookback=20)
        initial_stop = max(atr_stop, swing_high) if swing_high is not None else atr_stop
        min_stop_distance = entry_price * 0.003
        min_stop = entry_price + min_stop_distance
        stop_loss = max(initial_stop, min_stop)
        confidence_adjustment = 0.8 + (confidence * 0.4)
        stop_distance = stop_loss - entry_price
        adjusted_stop_distance = stop_distance * confidence_adjustment
        stop_loss = entry_price + adjusted_stop_distance
        # Step 2: Take Profits
        risk = stop_loss - entry_price
        tp1_price = entry_price - (risk * 1.5)
        tp2_price = entry_price - (risk * 3.0)
        tp3_price = entry_price - (risk * 5.0)
        support = self._get_support(coin, timeframe='4h', levels=3)
        buffer = entry_price * 0.001
        if support:
            tp1_price = max(tp1_price, support[0] + buffer)
            tp2_price = max(tp2_price, support[1] + buffer)
            tp3_price = max(tp3_price, support[2] + buffer)
        take_profits = [
            (tp1_price, 0.40),
            (tp2_price, 0.40),
            (tp3_price, 0.20)
        ]
        return {
            'stop_loss': stop_loss,
            'take_profits': take_profits,
            'risk_amount': risk,
            'reward_ratios': [1.5, 3.0, 5.0],
            'confidence_multiplier': confidence_adjustment
        }

    # ================= HELPER METHODS =================
    def _get_swing_low(self, coin, lookback=20):
        candles = self.data_manager.get_candles(coin, '1h')
        if not candles:
            return None
        lows = [float(c['l']) for c in candles[-lookback:]]
        return min(lows)

    def _get_swing_high(self, coin, lookback=20):
        candles = self.data_manager.get_candles(coin, '1h')
        if not candles:
            return None
        highs = [float(c['h']) for c in candles[-lookback:]]
        return max(highs)

    def _get_resistance(self, coin, timeframe='4h', levels=3):
        candles = self.data_manager.get_candles(coin, timeframe)
        if not candles:
            return None
        highs = [float(c['h']) for c in candles[-100:]]
        resistance_levels = sorted(set(highs), reverse=True)[:levels]
        return resistance_levels

    def _get_support(self, coin, timeframe='4h', levels=3):
        candles = self.data_manager.get_candles(coin, timeframe)
        if not candles:
            return None
        lows = [float(c['l']) for c in candles[-100:]]
        support_levels = sorted(set(lows))[:levels]
        return support_levels

