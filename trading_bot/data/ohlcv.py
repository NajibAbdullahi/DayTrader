"""
OHLCV Manager - Handles candle data and technical indicators
"""
from datetime import datetime
from typing import Dict, List, Optional
from hyperliquid.info import Info
import numpy as np


class OHLCVManager:
    def __init__(self, info_client: Info):
        self.info = info_client
        self.candles_cache: Dict[str, Dict[str, List]] = {}
        # Credentials for ccxt fallback (wallet address as apiKey, private key as secret)
        import os
        self._wallet_addr = os.getenv('WALLET_ADDRESS')
        self._private_key = os.getenv('WALLET_SECRET_KEY')

    async def fetch_candles(
        self, coin: str, interval: str, limit: int = 200
    ) -> Optional[List[Dict]]:
        """
        Fetch candles for a given coin and interval using the Hyperliquid SDK.
        Caches the result and returns a list of candle dicts.
        """
        try:
            # Get current time and calculate start time for the limit
            now = int(datetime.utcnow().timestamp() * 1000)
            ms_per_candle = {
                '1m': 60_000,
                '3m': 180_000,
                '5m': 300_000,
                '15m': 900_000,
                '30m': 1_800_000,
                '1h': 3_600_000,
                '2h': 7_200_000,
                '4h': 14_400_000,
                '8h': 28_800_000,
                '12h': 43_200_000,
                '1d': 86_400_000,
                '3d': 259_200_000,
                '1w': 604_800_000,
                '1M': 2_592_000_000
            }
            if interval not in ms_per_candle:
                raise ValueError(f"Unsupported interval: {interval}")
            start = now - ms_per_candle[interval] * limit
            # Info client provides synchronous methods; try multiple possible names
            candles = None
            try:
                # Try native method names (observed in SDK)
                if hasattr(self.info, 'candles_snapshot'):
                    # candles_snapshot expects camelCase parameter names
                    candles_result = self.info.candles_snapshot(coin, interval, startTime=start, endTime=now)
                elif hasattr(self.info, 'candle_snapshot'):
                    # older snake_case signature
                    candles_result = self.info.candle_snapshot(coin, interval, start_time=start, end_time=now)
                elif hasattr(self.info, 'candles'):
                    candles_result = self.info.candles(asset=coin, interval=interval, limit=limit)
                elif hasattr(self.info, 'ohlcv'):
                    candles_result = self.info.ohlcv(asset=coin, interval=interval, limit=limit)
                else:
                    raise AttributeError('Info client missing candle snapshot API')

                if hasattr(candles_result, 'is_ok') and candles_result.is_ok():
                    candles = candles_result.unwrap()
                elif isinstance(candles_result, dict):
                    candles = candles_result.get('candles') or candles_result.get('data') or candles_result
                elif isinstance(candles_result, list):
                    candles = candles_result
                else:
                    candles = None
            except Exception as e:
                print(f"[ERROR] fetch_candles({coin}, {interval}) failed: {e}")
                return None

            # Cache the candles and return
            if candles:
                if coin not in self.candles_cache:
                    self.candles_cache[coin] = {}
                self.candles_cache[coin][interval] = candles
                return candles
            return None
        except Exception as e:
            print(f"[ERROR] fetch_candles({coin}, {interval}): {e}")
            return None

    def calculate_ema(
        self, prices: list[float], period: int
    ) -> Optional[float]:
        if len(prices) < period:
            return None
        multiplier = 2.0 / (period + 1)
        ema = np.mean(prices[-period:])
        for price in prices[-period+1:]:
            ema = price * multiplier + ema * (1 - multiplier)
        return ema

    def calculate_rsi(
        self, prices: list[float], period: int = 14
    ) -> Optional[float]:
        if len(prices) < period + 1:
            return None
        deltas = np.diff(prices)
        seed = deltas[:period+1]
        up = seed[seed >= 0].sum() / period
        down = -seed[seed < 0].sum() / period
        rs = up / down if down != 0 else 0
        rsi = 100 - 100 / (1 + rs)
        for delta in deltas[period+1:]:
            if delta > 0:
                up = (up * (period - 1) + delta) / period
                down = down * (period - 1) / period
            else:
                down = (down * (period - 1) - delta) / period
                up = up * (period - 1) / period
            rs = up / down if down != 0 else 0
            rsi = 100 - 100 / (1 + rs)
        return rsi

    def calculate_atr(
        self,
        highs: list[float],
        lows: list[float],
        closes: list[float],
        period: int = 14
    ) -> Optional[float]:
        if len(highs) < period:
            return None
        trs = [highs[0] - lows[0]]
        for i in range(1, len(highs)):
            tr = max(
                highs[i] - lows[i],
                abs(highs[i] - closes[i-1]),
                abs(lows[i] - closes[i-1])
            )
            trs.append(tr)
        atr = np.mean(trs[-period:])
        for tr in trs[-period+1:]:
            atr = (atr * (period - 1) + tr) / period
        return atr

    def get_candles(self, coin: str, interval: str) -> Optional[List[Dict]]:
        if coin not in self.candles_cache:
            return None
        return self.candles_cache[coin].get(interval)
