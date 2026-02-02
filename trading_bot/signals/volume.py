"""
Volume Analyzer - Analyzes volume profile and CVD
"""
import numpy as np
from typing import Optional, Dict


class VolumeAnalyzer:
    def __init__(self, ohlcv_manager, trade_flow_manager):
        self.ohlcv = ohlcv_manager
        self.trade_flow = trade_flow_manager

    def _calculate_cvd_from_candles(self, candles):
        """
        Estimate CVD from OHLCV candles.
        When close > open = bullish volume, close < open = bearish volume.
        """
        cvd = 0.0
        for candle in candles or []:
            close = float(candle.get('c', 0))
            open_price = float(candle.get('o', 0))
            volume = float(candle.get('v', 0))
            if close > open_price:
                cvd += volume * 0.6
            elif close < open_price:
                cvd -= volume * 0.6
        return cvd

    def get_cvd(self, coin: str, interval: str = '15m') -> float:
        """
        Calculate and return CVD for the given coin and interval (15m or 1h).
        """
        candles = self.ohlcv.get_candles(coin, interval)
        if not candles or len(candles) < 10:
            return 0.0
        return self._calculate_cvd_from_candles(candles[-50:])

    def calculate_volume_profile(
        self, coin: str, interval: str = '1d', lookback_periods: int = 30
    ) -> Optional[Dict]:
        try:
            candles = self.ohlcv.get_candles(coin, interval)
            if not candles or len(candles) < lookback_periods:
                return None
            price_volume_map = {}
            for candle in candles[-lookback_periods:]:
                low = float(candle.get('l', 0))
                high = float(candle.get('h', 0))
                volume = float(candle.get('v', 0))
                price_range = np.linspace(low, high, 10)
                volume_per_level = volume / 10
                for price in price_range:
                    price_bucket = round(price, 2)
                    price_volume_map[price_bucket] = (
                        price_volume_map.get(price_bucket, 0)
                        + volume_per_level
                    )
            sorted_prices = sorted(
                price_volume_map.items(), key=lambda x: x[1], reverse=True
            )
            poc_price = sorted_prices[0][0] if sorted_prices else 0
            total_volume = sum(price_volume_map.values())
            target_volume = total_volume * 0.7
            cumulative_volume = 0
            value_area_prices = []
            for price, volume in sorted_prices:
                cumulative_volume += volume
                value_area_prices.append(price)
                if cumulative_volume >= target_volume:
                    break
            vah = max(value_area_prices) if value_area_prices else 0
            val = min(value_area_prices) if value_area_prices else 0
            return {'poc': poc_price, 'vah': vah, 'val': val}
        except Exception as e:
            print(f"[ERROR] Volume profile: {e}")
            return None

    def calculate_volume_score(
        self, coin: str, exchange_manager
    ) -> Optional[float]:
        try:
            vp = self.calculate_volume_profile(coin)
            current_price = exchange_manager.get_price(coin)
            score = 0
            if not vp:
                # Fallback: use simple volume spike logic
                h15_candles = self.ohlcv.get_candles(coin, '15m')
                if h15_candles and len(h15_candles) >= 20:
                    current_volume = float(h15_candles[-1].get('v', 0))
                    avg_volume = np.mean(
                        [float(c.get('v', 0)) for c in h15_candles[-20:]]
                    )
                    if current_volume > avg_volume * 1.5:
                        return 15
                    else:
                        return 5
                return 3
            if not current_price:
                return 3
            cvd_data = self.trade_flow.get_latest_cvd(coin)
            if current_price > vp['vah']:
                score += 15
            elif vp['val'] < current_price < vp['vah']:
                score += 10
            if (
                cvd_data
                and cvd_data.get('cvd_15m', 0) > 0
                and cvd_data.get('cvd_1h', 0) > 0
            ):
                score += 10
            elif (
                cvd_data
                and (
                    cvd_data.get('cvd_15m', 0) > 0
                    or cvd_data.get('cvd_1h', 0) > 0
                )
            ):
                score += 5
            h15_candles = self.ohlcv.get_candles(coin, '15m')
            if h15_candles:
                current_volume = (
                    float(h15_candles[-1].get('v', 0)) if h15_candles else 0
                )
                avg_volume = (
                    np.mean([float(c.get('v', 0)) for c in h15_candles[-20:]])
                    if len(h15_candles) >= 20
                    else current_volume
                )
                if current_volume > avg_volume * 1.3:
                    score += 5
            if score == 0:
                score = 3
            return min(30, score)
        except Exception as e:
            print(f"[ERROR] Volume score: {e}")
            return 3
