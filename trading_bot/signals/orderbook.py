"""
Order Book Analyzer - Analyzes order book imbalance
"""
from typing import Optional


class OrderBookAnalyzer:
    def __init__(self, orderbook_manager):
        self.orderbook = orderbook_manager

    def get_orderbook_imbalance(self, coin: str) -> float:
        """
        Return depth-weighted orderbook imbalance for voting.
        """
        ob_data = self.orderbook.get_latest_orderbook(coin)
        if not ob_data:
            return 0.0
        return float(ob_data.get('depth_imbalance', 0.0))

    def calculate_orderbook_score(self, coin: str) -> Optional[float]:
        try:
            ob_data = self.orderbook.get_latest_orderbook(coin)
            if not ob_data:
                return 3
            score = 0
            imbalance = ob_data.get('depth_imbalance', 0)
            # Relaxed thresholds
            if abs(imbalance) > 0.3:
                score += 10
            elif abs(imbalance) > 0.15:
                score += 5
            elif abs(imbalance) > 0.05:
                score += 2
            spread = ob_data.get('spread_bps', 0)
            if spread < 100:
                score += 5
            if score == 0:
                score = 3
            return min(20, score)
        except Exception as e:
            print(f"[ERROR] Orderbook score: {e}")
            return 3
