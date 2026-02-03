"""
Order Book Manager - Collects and analyzes order book data
"""
from datetime import datetime
from typing import Dict, Any, Optional
from math import exp


class OrderBookManager:

    def __init__(self, info_client: Any):
        self.info = info_client
        self.latest_books: Dict[str, Dict] = {}

    def get_latest_orderbook(self, coin: str) -> Optional[Dict]:
        """
        Get the latest orderbook data for a given coin from the cache.
        """
        return self.latest_books.get(coin)
    
    def get_orderbook(self, coin: str) -> Optional[Dict]:
        """
        Alias for get_latest_orderbook for compatibility.
        Returns the cached orderbook data with proper structure.
        """
        ob = self.latest_books.get(coin)
        if ob:
            # Ensure structure has 'bids' and 'asks' keys
            if 'bids' not in ob and 'bid' in ob:
                ob['bids'] = [[ob['best_bid'], ob.get('bid_volume_10', 0)]]
            if 'asks' not in ob and 'ask' in ob:
                ob['asks'] = [[ob['best_ask'], ob.get('ask_volume_10', 0)]]
        return ob

    async def fetch_orderbook(
        self, coin: str
    ) -> Optional[Dict[str, Any]]:
        """
        Fetch orderbook for a given coin using the Hyperliquid SDK and
        cache the result. Returns a processed orderbook dict or None.
        """
        try:
            # Info client methods are synchronous and may return a dict
            # Call native orderbook snapshot methods
            try:
                if hasattr(self.info, 'l2_snapshot'):
                    res = None
                    try:
                        # prefer named param
                        res = self.info.l2_snapshot(coin=coin)
                    except TypeError:
                        res = self.info.l2_snapshot(coin)
                elif hasattr(self.info, 'l2_book'):
                    res = None
                    try:
                        res = self.info.l2_book(coin=coin)
                    except TypeError:
                        res = self.info.l2_book(coin)
                elif hasattr(self.info, 'orderbook'):
                    res = None
                    try:
                        res = self.info.orderbook(coin=coin)
                    except TypeError:
                        res = self.info.orderbook(coin)
                else:
                    raise AttributeError('Info client missing l2_snapshot/l2_book/orderbook')

                if hasattr(res, 'is_ok') and res.is_ok():
                    book = res.unwrap()
                elif isinstance(res, dict):
                    book = res
                else:
                    raise ValueError('Unexpected orderbook response')

                # book may contain 'levels' (snapshot) or 'bids'/'asks'
                if 'levels' in book:
                    levels = book['levels']
                    bids_raw = levels[0]
                    asks_raw = levels[1]
                    # entries may be dicts with px/sz or lists
                    def to_pairs(arr):
                        pairs = []
                        for it in arr:
                            if isinstance(it, dict):
                                px = float(it.get('px') or it.get('price') or it.get('p'))
                                sz = float(it.get('sz') or it.get('size') or it.get('s'))
                                pairs.append([px, sz])
                            elif isinstance(it, (list, tuple)) and len(it) >= 2:
                                pairs.append([float(it[0]), float(it[1])])
                        return pairs

                    bids = to_pairs(bids_raw)
                    asks = to_pairs(asks_raw)
                else:
                    bids = [[float(x[0]), float(x[1])] for x in book.get('bids', [])]
                    asks = [[float(x[0]), float(x[1])] for x in book.get('asks', [])]

                if not bids or not asks:
                    return None

                best_bid, best_ask = bids[0][0], asks[0][0]
                mid_price = (best_bid + best_ask) / 2
                spread = best_ask - best_bid
                spread_bps = (spread / mid_price) * 10000
                bids_20, asks_20 = bids[:20], asks[:20]
                bid_volume_10 = sum([size for _, size in bids_20[:10]])
                ask_volume_10 = sum([size for _, size in asks_20[:10]])
                simple_imbalance = (
                    (bid_volume_10 - ask_volume_10)
                    / (bid_volume_10 + ask_volume_10 + 1e-8)
                )
                weighted_bid = sum(
                    [
                        size / (1 + abs(price - mid_price))
                        for price, size in bids_20
                    ]
                )
                weighted_ask = sum(
                    [
                        size / (1 + abs(price - mid_price))
                        for price, size in asks_20
                    ]
                )
                depth_imbalance = (
                    (weighted_bid - weighted_ask)
                    / (weighted_bid + weighted_ask + 1e-8)
                )
                lambda_val = 0.005
                decayed_bid = sum(
                    [
                        size * exp(-lambda_val * abs(price - mid_price))
                        for price, size in bids_20
                    ]
                )
                decayed_ask = sum(
                    [
                        size * exp(-lambda_val * abs(price - mid_price))
                        for price, size in asks_20
                    ]
                )
                exp_imbalance = (
                    (decayed_bid - decayed_ask)
                    / (decayed_bid + decayed_ask + 1e-8)
                )
                timestamp = int(datetime.utcnow().timestamp() * 1000)
                ob_data = {
                    'timestamp': timestamp,
                    'coin': coin,
                    'mid_price': mid_price,
                    'spread': spread,
                    'spread_bps': spread_bps,
                    'simple_imbalance': simple_imbalance,
                    'depth_imbalance': depth_imbalance,
                    'exp_imbalance': exp_imbalance,
                    'bid_depth_20': bid_volume_10,
                    'ask_depth_20': ask_volume_10,
                    'best_bid': best_bid,
                    'best_ask': best_ask,
                    'bids': bids_20,
                    'asks': asks_20
                }
                self.latest_books[coin] = ob_data
                return ob_data
            except Exception as e:
                print(f"[ERROR] fetch_orderbook({coin}): {e}")
                return None
        except Exception as e:
            print(f"[ERROR] fetch_orderbook({coin}): {e}")
            return None
