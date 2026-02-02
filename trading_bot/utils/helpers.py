"""
Helper utilities.
"""

import time
from typing import Dict, Any, Optional
import hashlib
import hmac


def format_price(price: float, decimals: int = 2) -> str:
    """Format price for display."""
    return f"${price:,.{decimals}f}"


def calculate_percentage_change(start: float, end: float) -> float:
    """Calculate percentage change."""
    if start == 0:
        return 0
    return ((end - start) / start) * 100


def get_unix_timestamp() -> float:
    """Get current Unix timestamp."""
    return time.time()


def get_timestamp_ms() -> int:
    """Get current timestamp in milliseconds."""
    return int(time.time() * 1000)


def convert_timeframe_to_seconds(timeframe: str) -> int:
    """Convert timeframe string to seconds."""
    timeframe_map = {
        '1m': 60,
        '5m': 300,
        '15m': 900,
        '30m': 1800,
        '1h': 3600,
        '4h': 14400,
        '1d': 86400,
        '1w': 604800
    }
    return timeframe_map.get(timeframe, 0)


def sign_request(secret: str, message: str, timestamp: int = None) -> str:
    """
    Sign a request for exchange authentication.

    Generic implementation - exchange-specific signing may vary.
    """
    if timestamp is None:
        timestamp = get_timestamp_ms()

    message_to_sign = str(timestamp) + message
    signature = hmac.new(
        secret.encode(),
        message_to_sign.encode(),
        hashlib.sha256
    ).hexdigest()

    return signature


def validate_signal(signal: Dict[str, Any]) -> bool:
    """Validate signal structure."""
    required_fields = ['exchange', 'symbol', 'direction', 'confidence', 'score', 'timestamp']

    for field in required_fields:
        if field not in signal:
            return False

    # Validate ranges
    if not 0 <= signal['confidence'] <= 1:
        return False

    if signal['direction'] not in ['LONG', 'SHORT']:
        return False

    return True


def calculate_roi(entry_price: float, exit_price: float, direction: str) -> float:
    """
    Calculate return on investment.

    Args:
        entry_price: Entry price
        exit_price: Exit price
        direction: 'long' or 'short'

    Returns:
        ROI as percentage
    """
    if entry_price == 0:
        return 0

    if direction.lower() == 'long':
        return ((exit_price - entry_price) / entry_price) * 100
    else:  # short
        return ((entry_price - exit_price) / entry_price) * 100


def get_risk_reward_ratio(entry: float, stop_loss: float, take_profit: float, direction: str) -> float:
    """
    Calculate risk-reward ratio.

    Args:
        entry: Entry price
        stop_loss: Stop loss price
        take_profit: Take profit price
        direction: 'long' or 'short'

    Returns:
        Risk-reward ratio
    """
    if direction.lower() == 'long':
        risk = entry - stop_loss
        reward = take_profit - entry
    else:  # short
        risk = stop_loss - entry
        reward = entry - take_profit

    if risk == 0:
        return 0

    return reward / risk