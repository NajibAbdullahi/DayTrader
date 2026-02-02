"""
Risk Scorer - Calculates overall risk score
"""
from datetime import datetime
from typing import Optional


class RiskScorer:
    def __init__(self, exchange_data_manager, ohlcv_manager):
        self.exchange = exchange_data_manager
        self.ohlcv = ohlcv_manager

    def calculate_risk_score(self, coin: str) -> Optional[float]:
        try:
            score = 10
            funding_rate = self.exchange.get_latest_funding_rate(coin)
            if (
                funding_rate
                and abs(funding_rate.get('funding_rate', 0)) > 0.0008
            ):
                score -= 3
            current_price = self.exchange.get_price(coin)
            if not current_price:
                return max(0, score)
            h1_candles = self.ohlcv.get_candles(coin, '1h')
            if h1_candles and len(h1_candles) >= 10:
                closes_h1 = [
                    float(c.get('c', 0)) for c in h1_candles[-200:]
                ]
                atr = self.ohlcv.calculate_atr(
                    [float(c.get('h', 0)) for c in h1_candles[-200:]],
                    [float(c.get('l', 0)) for c in h1_candles[-200:]],
                    closes_h1, 14
                )
                recent_high = max(
                    [float(c.get('h', 0)) for c in h1_candles[-10:]]
                )
                # recent_low = min(
                #     [float(c.get('l', 0)) for c in h1_candles[-10:]]
                # )
                distance_to_resistance = recent_high - current_price
                if atr and distance_to_resistance < atr * 1.5:
                    score -= 3
            current_hour_utc = datetime.utcnow().hour
            if current_hour_utc >= 22 or current_hour_utc <= 4:
                score -= 2
            return max(0, score)
        except Exception as e:
            print(f"[ERROR] Risk score: {e}")
            return None
