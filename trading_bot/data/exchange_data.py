"""
Exchange Data Manager - Tracks funding rates and account state
"""
from datetime import datetime
from typing import Dict, Optional, List
from hyperliquid.info import Info

class ExchangeDataManager:
    def __init__(self, info_client: Info, wallet_address: str):
        self.info = info_client
        self.wallet = wallet_address
        self.funding_rates: Dict[str, Dict] = {}
        self.account_state: Optional[Dict] = None
        self.prices: Dict[str, float] = {}

    async def fetch_funding_rates(self) -> Optional[Dict]:
        try:
            # Skip - API signature mismatch
            return {}
        except Exception as e:
            print(f"[ERROR] Funding rates fetch error: {e}")
            return None

    async def fetch_account_state(self) -> Optional[Dict]:
        try:
            # Info client methods are synchronous in this SDK
            if hasattr(self.info, 'user_state'):
                result = self.info.user_state(self.wallet)
            else:
                raise AttributeError('Info client missing user_state')

            if hasattr(result, 'is_ok') and not result.is_ok():
                return None
            data = result.unwrap() if hasattr(result, 'unwrap') else result
            margin_summary = data.get('marginSummary', {})
            self.account_state = {
                'account_value': float(margin_summary.get('accountValue', 0)),
                'margin_used': float(margin_summary.get('totalMarginUsed', 0)),
                'withdrawable': float(data.get('withdrawable', 0)),
                'total_ntl_pos': float(margin_summary.get('totalNtlPos', 0)),
                'positions': [],
                'timestamp': int(datetime.utcnow().timestamp() * 1000)
            }
            for pos in data.get('assetPositions', []):
                pos_data = pos.get('position', {})
                if float(pos_data.get('szi', 0)) != 0:
                    self.account_state['positions'].append({
                        'coin': pos_data.get('coin'),
                        'size': float(pos_data.get('szi', 0)),
                        'entry_price': float(pos_data.get('entryPx', 0)),
                        'unrealized_pnl': float(pos_data.get('unrealizedPnl', 0)),
                        'leverage': float(pos_data.get('leverage', {}).get('value', 1))
                    })
            return self.account_state
        except Exception as e:
            print(f"[ERROR] Account state fetch error: {e}")
            return None

    async def fetch_prices(self) -> Optional[Dict[str, float]]:
        try:
            try:
                if hasattr(self.info, 'all_mids'):
                    result = self.info.all_mids()
                elif hasattr(self.info, 'mids'):
                    result = self.info.mids()
                else:
                    raise AttributeError('Info client missing all_mids/mids')

                if hasattr(result, 'is_ok') and not result.is_ok():
                    return None
                data = result.unwrap() if hasattr(result, 'unwrap') else result
                self.prices = {k: float(v) for k, v in data.items()}
            except Exception as e:
                print(f"[ERROR] Info client missing all_mids/mids: {e}")
                return None
            return self.prices
        except Exception as e:
            print(f"[ERROR] Prices fetch error: {e}")
            return None

    def get_price(self, coin: str) -> Optional[float]:
        return self.prices.get(coin)

    def get_latest_funding_rate(self, coin: str) -> Optional[Dict]:
        return self.funding_rates.get(coin)

    def get_account_value(self) -> Optional[float]:
        return self.account_state.get('account_value') if self.account_state else None
