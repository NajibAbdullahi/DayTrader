"""
TP/SL Calculator - Calculates take profits and stop losses
"""
from typing import Optional, Dict

class TPSLCalculator:
    def __init__(self, ohlcv_manager, config: Dict):
        self.ohlcv = ohlcv_manager
        self.config = config

    def calculate_stop_loss(self, coin: str, entry_price: float, direction: str, confidence: float) -> Optional[float]:
        try:
            h1_candles = self.ohlcv.get_candles(coin, '1h')
            if not h1_candles or len(h1_candles) < 20:
                return None
            closes_h1 = [float(c.get('c', 0)) for c in h1_candles[-200:]]
            highs = [float(c.get('h', 0)) for c in h1_candles[-200:]]
            lows = [float(c.get('l', 0)) for c in h1_candles[-200:]]
            atr = self.ohlcv.calculate_atr(highs, lows, closes_h1, 14)
            recent_candles = h1_candles[-20:]
            if direction == 'LONG':
                swing_low = min([float(c.get('l', 0)) for c in recent_candles])
                atr_stop = entry_price - (1.5 * atr) if atr else entry_price * 0.98
                stop = max(swing_low, atr_stop)
                min_stop_distance = entry_price * 0.003
                if entry_price - stop < min_stop_distance:
                    stop = entry_price - min_stop_distance
                if confidence < 0.8:
                    stop = entry_price - (entry_price - stop) * 0.8
            else:  # SHORT
                swing_high = max([float(c.get('h', 0)) for c in recent_candles])
                atr_stop = entry_price + (1.5 * atr) if atr else entry_price * 1.02
                stop = min(swing_high, atr_stop)
                min_stop_distance = entry_price * 0.003
                if stop - entry_price < min_stop_distance:
                    stop = entry_price + min_stop_distance
                if confidence < 0.8:
                    stop = entry_price + (stop - entry_price) * 0.8
            return stop
        except Exception as e:
            print(f"[ERROR] Stop loss calc: {e}")
            return None

    def calculate_take_profits(self, entry_price: float, stop_loss: float, direction: str, confidence: float) -> Optional[Dict]:
        try:
            risk = abs(entry_price - stop_loss)
            tp_config = self.config.get('tp_levels', {})
            tp1_r = tp_config.get('tp1', {}).get('r_multiple', 1.5)
            tp2_r = tp_config.get('tp2', {}).get('r_multiple', 3.0)
            tp3_r = tp_config.get('tp3', {}).get('r_multiple', 5.0)
            confidence_multiplier = 0.8 + (confidence * 0.4)
            if direction == 'LONG':
                tp1 = entry_price + (risk * tp1_r * confidence_multiplier)
                tp2 = entry_price + (risk * tp2_r * confidence_multiplier)
                tp3 = entry_price + (risk * tp3_r * confidence_multiplier)
            else:  # SHORT
                tp1 = entry_price - (risk * tp1_r * confidence_multiplier)
                tp2 = entry_price - (risk * tp2_r * confidence_multiplier)
                tp3 = entry_price - (risk * tp3_r * confidence_multiplier)
            return {
                'tp1': {'price': tp1, 'size_pct': 0.40},
                'tp2': {'price': tp2, 'size_pct': 0.40},
                'tp3': {'price': tp3, 'size_pct': 0.20}
            }
        except Exception as e:
            print(f"[ERROR] TP calc: {e}")
            return None
