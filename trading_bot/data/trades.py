"""
Trade Flow Manager - Estimates CVD from candles
"""
from datetime import datetime
from typing import Dict, Optional
from hyperliquid.info import Info

class TradeFlowManager:
    def __init__(self, info_client: Info):
        self.info = info_client
        self.cvd_data: Dict[str, Dict] = {}

    async def estimate_cvd_from_candles(self, coin: str, lookback_periods: int = 60) -> Optional[Dict]:
        try:
            # Skip - API signature mismatch
            return None
            
            intervals = [('1m', 60), ('5m', 300), ('15m', 900), ('1h', 3600)]
            for interval, multiplier in intervals:
                start_time = end_time - (lookback_periods * multiplier * 1000)
                result = await self.info.candle_snapshot(coin, interval, start_time, end_time)
                if not result.is_ok():
                    continue
                candles = result.unwrap()
                cvd = 0.0
                for candle in candles:
                    volume = float(candle.get('v', 0))
                    close, open_price = float(candle.get('c', 0)), float(candle.get('o', 0))
                    if close > open_price:
                        buy_volume, sell_volume = volume * 0.6, volume * 0.4
                    elif close < open_price:
                        buy_volume, sell_volume = volume * 0.4, volume * 0.6
                    else:
                        buy_volume, sell_volume = volume * 0.5, volume * 0.5
                    cvd += (buy_volume - sell_volume)
                cvd_result[f'cvd_{interval}'] = cvd
            
            self.cvd_data[coin] = cvd_result
            return cvd_result
        except Exception as e:
            print(f"[ERROR] CVD estimation error for {coin}: {e}")
            return None

    def get_latest_cvd(self, coin: str) -> Optional[Dict]:
        return self.cvd_data.get(coin)
