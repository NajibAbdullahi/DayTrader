"""
Technical indicators and utility calculations.
"""

import numpy as np
from typing import List, Tuple


def calculate_ema(prices: List[float], period: int) -> List[float]:
    """Calculate Exponential Moving Average."""
    if len(prices) < period:
        return []

    ema = []
    multiplier = 2.0 / (period + 1)

    # Calculate SMA for first value
    sma = sum(prices[:period]) / period
    ema.append(sma)

    # Calculate EMA for remaining values
    for price in prices[period:]:
        ema_value = price * multiplier + sma * (1 - multiplier)
        ema.append(ema_value)
        sma = ema_value

    return ema


def calculate_rsi(prices: List[float], period: int = 14) -> List[float]:
    """Calculate Relative Strength Index."""
    if len(prices) < period + 1:
        return []

    deltas = np.diff(prices)
    gains = np.where(deltas > 0, deltas, 0)
    losses = np.where(deltas < 0, -deltas, 0)

    avg_gains = np.convolve(gains, np.ones(period) / period, mode='valid')
    avg_losses = np.convolve(losses, np.ones(period) / period, mode='valid')

    rs = avg_gains / np.where(avg_losses == 0, 1, avg_losses)
    rsi = 100 - (100 / (1 + rs))

    return rsi.tolist()


def calculate_atr(highs: List[float], lows: List[float], closes: List[float], period: int = 14) -> List[float]:
    """Calculate Average True Range."""
    if len(highs) < period + 1:
        return []

    high_low = np.array(highs) - np.array(lows)
    high_close = np.abs(np.array(highs) - np.array(closes[:-1] + [closes[-1]]))
    low_close = np.abs(np.array(lows) - np.array(closes[:-1] + [closes[-1]]))

    true_range = np.maximum(high_low, np.maximum(high_close, low_close))
    atr = np.convolve(true_range, np.ones(period) / period, mode='valid')

    return atr.tolist()


def calculate_bollinger_bands(prices: List[float], period: int = 20, std_dev: float = 2) -> Tuple[List[float], List[float], List[float]]:
    """Calculate Bollinger Bands."""
    if len(prices) < period:
        return [], [], []

    prices_array = np.array(prices)
    sma = np.convolve(prices_array, np.ones(period) / period, mode='valid')

    std = np.array([np.std(prices[i:i+period]) for i in range(len(prices) - period + 1)])

    upper = sma + (std * std_dev)
    lower = sma - (std * std_dev)

    return upper.tolist(), sma.tolist(), lower.tolist()


def calculate_macd(prices: List[float], fast: int = 12, slow: int = 26, signal: int = 9) -> Tuple[List[float], List[float]]:
    """Calculate MACD (Moving Average Convergence Divergence)."""
    if len(prices) < slow:
        return [], []

    ema_fast = calculate_ema(prices, fast)
    ema_slow = calculate_ema(prices, slow)

    # Make arrays same length
    min_len = min(len(ema_fast), len(ema_slow))
    macd_line = [ema_fast[i] - ema_slow[i] for i in range(min_len)]

    signal_line = calculate_ema(macd_line, signal)

    return macd_line, signal_line