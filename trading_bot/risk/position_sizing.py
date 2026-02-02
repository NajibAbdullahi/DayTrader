"""
Position Sizer - Calculates position sizes based on risk
"""
from typing import Optional, Dict

class PositionSizer:
    def __init__(self, exchange_data_manager, config: Dict):
        self.exchange = exchange_data_manager
        self.config = config

    def calculate_position_size(self, coin: str, entry_price: float, stop_loss: float, confidence: float) -> Optional[float]:
        try:
            account_equity = self.exchange.get_account_value()
            if not account_equity or account_equity <= 0:
                return None
            risk_per_trade = self.config.get('trading', {}).get('risk_per_trade', 0.01)
            if risk_per_trade <= 0:
                print("[ERROR] risk_per_trade must be > 0. Use decimal format (0.01 = 1%).")
                return None
            if risk_per_trade > 1.0:
                print(
                    f"[ERROR] risk_per_trade = {risk_per_trade} implies {risk_per_trade*100:.2f}% risk. "
                    "Use decimal format (0.01 = 1%, 0.10 = 10%)."
                )
                return None
            risk_amount = account_equity * risk_per_trade
            price_risk = abs(entry_price - stop_loss) / entry_price
            if price_risk <= 0:
                return None
            base_position_value = risk_amount / price_risk
            adjusted_position_value = base_position_value * confidence
            position_size_coins = adjusted_position_value / entry_price
            # Get min size for coin (could be from config or hardcoded)
            min_size = 0.001 if coin.upper() == 'BTC' else 0.01
            if position_size_coins < min_size:
                # Option 1: Use min size, but warn if risk is too high
                actual_risk = (min_size * entry_price * price_risk) / account_equity
                if actual_risk > 0.05:
                    print(f"[WARNING] Trade skipped: min size {min_size} for {coin} would risk {actual_risk*100:.2f}% of equity")
                    return 0
                print(f"[INFO] Using min size {min_size} for {coin}, actual risk: {actual_risk*100:.2f}%")
                position_size_coins = min_size
            max_position_value = account_equity * 0.5
            if position_size_coins * entry_price > max_position_value:
                position_size_coins = max_position_value / entry_price
            return round(position_size_coins, 8)
        except Exception as e:
            print(f"[ERROR] Position sizing: {e}")
            return None
