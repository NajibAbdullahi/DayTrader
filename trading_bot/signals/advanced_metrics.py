"""
Advanced Trading Metrics for Signal Generation
Implements 5 sophisticated metrics for market analysis:
1. Micro-Price (Fair Price Prediction)
2. Order Flow Toxicity (VPIN)
3. Leaky Bucket (Momentum Saturation)
4. Liquidity Gaps & Sweeps Detection
5. 3-Day Cumulative Funding Rate
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, Optional, List, Tuple
from decimal import Decimal
import numpy as np

logger = logging.getLogger("AdvancedMetrics")
logger.setLevel(logging.INFO)
if not logger.hasHandlers():
    handler = logging.StreamHandler()
    formatter = logging.Formatter('[%(asctime)s] %(levelname)s %(message)s')
    handler.setFormatter(formatter)
    logger.addHandler(handler)


class AdvancedMetricsAnalyzer:
    """Analyzer for sophisticated market microstructure metrics"""
    
    def __init__(self, ohlcv_manager, orderbook_manager, exchange_data_manager):
        self.ohlcv = ohlcv_manager
        self.orderbook = orderbook_manager
        self.exchange_data = exchange_data_manager
        
        # Leaky bucket state tracking
        self.leaky_buckets = {}  # {coin: {'value': float, 'last_update': datetime}}
        
        # VPIN tracking
        self.vpin_state = {}  # {coin: {'volume_buckets': [], 'buy_volume': [], 'last_update': datetime}}
        
        # Funding rate history (for 3-day cumulative)
        self.funding_rate_history = {}  # {coin: [(timestamp, rate), ...]}

    # ============================================================
    # 1. MICRO-PRICE (Fair Price Prediction)
    # ============================================================
    def calculate_micro_price(self, coin: str, bid: float = None, ask: float = None, 
                             bid_volume: float = None, ask_volume: float = None) -> Dict:
        """
        Calculate the Micro-Price (weighted mid-price based on order book imbalance).
        
        Formula: P_micro = (Price_ask * Volume_bid + Price_bid * Volume_ask) / (Volume_bid + Volume_ask)
        
        Returns:
            {
                'micro_price': float,
                'mid_price': float,
                'spread_bias': float,  # positive = asks heavier, negative = bids heavier
                'imbalance_ratio': float  # volume ratio
            }
        """
        try:
            # Get orderbook if not provided
            if bid is None or ask is None:
                ob = self.orderbook.get_latest_orderbook(coin)
                if not ob:
                    return None
                
                bids = ob.get('bids', [])
                asks = ob.get('asks', [])
                
                if not bids or not asks:
                    return None
                
                bid = float(bids[0][0]) if bids else None
                ask = float(asks[0][0]) if asks else None
                bid_volume = float(bids[0][1]) if bids else 0
                ask_volume = float(asks[0][1]) if asks else 0
            
            if not (bid and ask and bid_volume and ask_volume):
                return None
            
            # Calculate micro-price
            total_volume = bid_volume + ask_volume
            if total_volume == 0:
                return None
            
            micro_price = (ask * bid_volume + bid * ask_volume) / total_volume
            mid_price = (bid + ask) / 2
            
            # Spread bias (positive means asks are heavier - downward pressure)
            spread_bias = (ask_volume - bid_volume) / total_volume
            
            # Imbalance ratio
            imbalance_ratio = bid_volume / ask_volume if ask_volume > 0 else float('inf')
            
            logger.debug(
                f"[MICRO-PRICE] {coin}: micro=${micro_price:.2f}, mid=${mid_price:.2f}, "
                f"bias={spread_bias:.3f}, imbalance={imbalance_ratio:.2f}"
            )
            
            return {
                'micro_price': micro_price,
                'mid_price': mid_price,
                'spread_bias': spread_bias,
                'imbalance_ratio': imbalance_ratio,
                'bid': bid,
                'ask': ask,
                'bid_volume': bid_volume,
                'ask_volume': ask_volume
            }
        except Exception as e:
            logger.warning(f"Error calculating micro-price for {coin}: {e}")
            return None

    # ============================================================
    # 2. ORDER FLOW TOXICITY (VPIN - Volume-Synchronized Probability of Informed Trading)
    # ============================================================
    def calculate_vpin(self, coin: str, num_buckets: int = 10) -> Dict:
        """
        Calculate VPIN (Volume-Synchronized Probability of Informed Trading).
        
        High VPIN = "toxic" order flow (informed traders are hitting the book)
        Low VPIN = "healthy" order flow (market makers are providing liquidity)
        
        Formula: VPIN = E[|OrderFlow|] / E[Volume]
        
        Returns:
            {
                'vpin': float (0-1 scale),
                'toxicity_level': str ('Low' | 'Medium' | 'High'),
                'trend': str ('improving' | 'deteriorating' | 'stable')
            }
        """
        try:
            # Get recent trades
            ob = self.orderbook.get_latest_orderbook(coin)
            if not ob:
                return None
            
            # Initialize state if needed
            if coin not in self.vpin_state:
                self.vpin_state[coin] = {
                    'volume_buckets': [],
                    'buy_volume': [],
                    'sell_volume': [],
                    'last_update': datetime.utcnow()
                }
            
            state = self.vpin_state[coin]
            
            # Get bids and asks
            bids = ob.get('bids', [])
            asks = ob.get('asks', [])
            
            if not bids or not asks:
                return None
            
            # Estimate buy/sell pressure from order book structure
            bid_vol = sum(float(b[1]) for b in bids[:5])  # Top 5 bids
            ask_vol = sum(float(a[1]) for a in asks[:5])  # Top 5 asks
            
            total_vol = bid_vol + ask_vol
            if total_vol == 0:
                return None
            
            # Order flow imbalance
            order_flow = abs(bid_vol - ask_vol)
            vpin = order_flow / total_vol if total_vol > 0 else 0
            
            # Track history for trend
            state['volume_buckets'].append(total_vol)
            state['buy_volume'].append(bid_vol)
            state['sell_volume'].append(ask_vol)
            
            # Keep only last 100 buckets
            if len(state['volume_buckets']) > 100:
                state['volume_buckets'].pop(0)
                state['buy_volume'].pop(0)
                state['sell_volume'].pop(0)
            
            # Determine toxicity level
            if vpin > 0.7:
                toxicity = 'High'
            elif vpin > 0.4:
                toxicity = 'Medium'
            else:
                toxicity = 'Low'
            
            # Trend analysis
            if len(state['volume_buckets']) >= 10:
                recent_vpin = sum(abs(state['buy_volume'][-i] - state['sell_volume'][-i]) 
                                 for i in range(1, 6)) / sum(state['volume_buckets'][-5:])
                older_vpin = sum(abs(state['buy_volume'][-i] - state['sell_volume'][-i]) 
                                for i in range(6, 11)) / sum(state['volume_buckets'][-10:-5])
                
                if recent_vpin < older_vpin * 0.95:
                    trend = 'improving'
                elif recent_vpin > older_vpin * 1.05:
                    trend = 'deteriorating'
                else:
                    trend = 'stable'
            else:
                trend = 'unknown'
            
            logger.debug(
                f"[VPIN] {coin}: VPIN={vpin:.3f}, toxicity={toxicity}, trend={trend}"
            )
            
            return {
                'vpin': vpin,
                'toxicity_level': toxicity,
                'trend': trend,
                'bid_volume': bid_vol,
                'ask_volume': ask_vol,
                'order_flow_imbalance': order_flow
            }
        except Exception as e:
            logger.warning(f"Error calculating VPIN for {coin}: {e}")
            return None

    # ============================================================
    # 3. LEAKY BUCKET (Momentum Saturation Detection)
    # ============================================================
    def update_leaky_bucket(self, coin: str, buy_pressure: float, leak_rate: float = 0.05) -> Dict:
        """
        Update the Leaky Bucket momentum detector.
        
        The bucket "fills" with every trade (buy pressure) and "leaks" (decays) over time.
        When full, momentum is exhausted and a reversal is likely.
        
        Args:
            coin: Trading pair
            buy_pressure: Incoming pressure (positive for buys, negative for sells)
            leak_rate: Rate at which momentum decays (0-1, default 0.05 = 5% per update)
        
        Returns:
            {
                'bucket_level': float (0-100%),
                'saturation': str ('Low' | 'Medium' | 'High' | 'Critical'),
                'momentum_signal': str ('Neutral' | 'Bullish' | 'Bearish' | 'Exhaustion')
            }
        """
        try:
            # Initialize bucket if needed
            if coin not in self.leaky_buckets:
                self.leaky_buckets[coin] = {
                    'value': 0.0,
                    'last_update': datetime.utcnow(),
                    'history': []
                }
            
            bucket = self.leaky_buckets[coin]
            now = datetime.utcnow()
            
            # Apply leak decay based on time elapsed
            time_delta = (now - bucket['last_update']).total_seconds()
            decay_factor = (1 - leak_rate) ** max(1, time_delta / 10)  # 10 second decay window
            bucket['value'] = bucket['value'] * decay_factor
            
            # Add new pressure (clamp to reasonable values)
            bucket['value'] += max(-1, min(1, buy_pressure / 100))
            bucket['value'] = max(-1, min(1, bucket['value']))  # Clamp to [-1, 1]
            
            bucket['last_update'] = now
            bucket['history'].append(bucket['value'])
            
            # Keep only last 100 values
            if len(bucket['history']) > 100:
                bucket['history'].pop(0)
            
            # Calculate saturation level
            bucket_level_pct = ((bucket['value'] + 1) / 2) * 100  # Convert from [-1, 1] to [0, 100]
            
            # Determine saturation
            if abs(bucket['value']) > 0.8:
                saturation = 'Critical'
                if bucket['value'] > 0:
                    momentum_signal = 'Exhaustion'  # Overbought
                else:
                    momentum_signal = 'Exhaustion'  # Oversold
            elif abs(bucket['value']) > 0.6:
                saturation = 'High'
                momentum_signal = 'Bullish' if bucket['value'] > 0 else 'Bearish'
            elif abs(bucket['value']) > 0.3:
                saturation = 'Medium'
                momentum_signal = 'Bullish' if bucket['value'] > 0 else 'Bearish'
            else:
                saturation = 'Low'
                momentum_signal = 'Neutral'
            
            logger.debug(
                f"[LEAKY-BUCKET] {coin}: level={bucket_level_pct:.1f}%, "
                f"saturation={saturation}, signal={momentum_signal}"
            )
            
            return {
                'bucket_level': bucket_level_pct,
                'bucket_raw_value': bucket['value'],
                'saturation': saturation,
                'momentum_signal': momentum_signal
            }
        except Exception as e:
            logger.warning(f"Error updating leaky bucket for {coin}: {e}")
            return None

    # ============================================================
    # 4. LIQUIDITY GAPS & SWEEPS Detection
    # ============================================================
    def detect_liquidity_gaps(self, coin: str, depth_levels: int = 10) -> Dict:
        """
        Detect liquidity voids and sweeps in the order book.
        
        A "sweep" is when multiple levels are cleared instantly.
        A "gap" is when there's a wide price range with minimal liquidity.
        
        Returns:
            {
                'largest_gap': float (price range),
                'gap_location': str ('above' | 'below' | 'mid'),
                'sweep_detected': bool,
                'liquidity_score': float (0-100, higher = better liquidity)
            }
        """
        try:
            ob = self.orderbook.get_latest_orderbook(coin)
            if not ob:
                return None
            
            bids = ob.get('bids', [])
            asks = ob.get('asks', [])
            
            if not bids or not asks:
                return None
            
            # Extract price levels
            bid_prices = [float(b[0]) for b in bids[:depth_levels]]
            ask_prices = [float(a[0]) for a in asks[:depth_levels]]
            
            # Detect gaps (large price jumps)
            largest_gap = 0
            gap_location = 'unknown'
            
            # Check bids for gaps
            for i in range(len(bid_prices) - 1):
                gap = bid_prices[i] - bid_prices[i + 1]
                if gap > largest_gap:
                    largest_gap = gap
                    gap_location = 'below'
            
            # Check asks for gaps
            for i in range(len(ask_prices) - 1):
                gap = ask_prices[i + 1] - ask_prices[i]
                if gap > largest_gap:
                    largest_gap = gap
                    gap_location = 'above'
            
            # Check mid (between bid and ask)
            mid_gap = ask_prices[0] - bid_prices[0]
            if mid_gap > largest_gap:
                largest_gap = mid_gap
                gap_location = 'mid'
            
            # Detect sweeps (rapid volume depletion at a level)
            sweep_detected = False
            total_bid_vol = sum(float(b[1]) for b in bids[:5])
            total_ask_vol = sum(float(a[1]) for a in asks[:5])
            
            # If any single level has >50% of top 5 volume, it's a sweep zone
            for bid in bids[:5]:
                if float(bid[1]) > total_bid_vol * 0.5:
                    sweep_detected = True
                    break
            
            for ask in asks[:5]:
                if float(ask[1]) > total_ask_vol * 0.5:
                    sweep_detected = True
                    break
            
            # Liquidity score (higher = more uniform, better liquidity)
            bid_volumes = [float(b[1]) for b in bids[:depth_levels]]
            ask_volumes = [float(a[1]) for a in asks[:depth_levels]]
            
            bid_vol_std = np.std(bid_volumes) if len(bid_volumes) > 1 else 0
            ask_vol_std = np.std(ask_volumes) if len(ask_volumes) > 1 else 0
            
            # Lower std = more uniform = better liquidity
            liquidity_score = max(0, 100 - (bid_vol_std + ask_vol_std) * 10)
            
            logger.debug(
                f"[LIQUIDITY] {coin}: largest_gap=${largest_gap:.4f} ({gap_location}), "
                f"sweep={sweep_detected}, score={liquidity_score:.1f}"
            )
            
            return {
                'largest_gap': largest_gap,
                'gap_location': gap_location,
                'sweep_detected': sweep_detected,
                'liquidity_score': liquidity_score,
                'bid_volumes': bid_volumes,
                'ask_volumes': ask_volumes
            }
        except Exception as e:
            logger.warning(f"Error detecting liquidity gaps for {coin}: {e}")
            return None

    # ============================================================
    # 5. 3-DAY CUMULATIVE FUNDING RATE
    # ============================================================
    def calculate_cumulative_funding_rate(self, coin: str, current_funding_rate: float = None) -> Dict:
        """
        Calculate 3-day cumulative funding rate for perpetuals.
        
        High positive funding = longs pay shorts (bearish sentiment)
        High negative funding = shorts pay longs (bullish sentiment)
        
        Returns:
            {
                'current_funding_rate': float,
                'cumulative_3day': float,
                'avg_hourly_rate': float,
                'trend': str ('rising' | 'falling' | 'stable'),
                'sentiment': str ('Extreme Long' | 'Long Bias' | 'Neutral' | 'Short Bias' | 'Extreme Short'),
                'squeeze_risk': str ('None' | 'Low' | 'Medium' | 'High')
            }
        """
        try:
            # Initialize history if needed
            if coin not in self.funding_rate_history:
                self.funding_rate_history[coin] = []
            
            history = self.funding_rate_history[coin]
            
            # Add current funding rate
            if current_funding_rate is not None:
                history.append({
                    'timestamp': datetime.utcnow(),
                    'rate': current_funding_rate
                })
            
            # Remove entries older than 3 days
            cutoff_time = datetime.utcnow() - timedelta(days=3)
            history = [h for h in history if h['timestamp'] > cutoff_time]
            self.funding_rate_history[coin] = history
            
            if not history:
                return None
            
            # Calculate metrics
            rates = [h['rate'] for h in history]
            cumulative_3day = sum(rates)
            avg_hourly_rate = np.mean(rates) if rates else 0
            
            # Trend analysis
            if len(history) >= 2:
                recent_avg = np.mean(rates[-len(rates)//2:]) if len(rates) > 1 else rates[-1]
                older_avg = np.mean(rates[:len(rates)//2]) if len(rates) > 1 else rates[0]
                
                if recent_avg > older_avg * 1.1:
                    trend = 'rising'
                elif recent_avg < older_avg * 0.9:
                    trend = 'falling'
                else:
                    trend = 'stable'
            else:
                trend = 'unknown'
            
            # Sentiment analysis based on cumulative rate
            if cumulative_3day > 0.015:  # 1.5%
                sentiment = 'Extreme Long'
                squeeze_risk = 'High'
            elif cumulative_3day > 0.005:
                sentiment = 'Long Bias'
                squeeze_risk = 'Medium'
            elif cumulative_3day < -0.015:
                sentiment = 'Extreme Short'
                squeeze_risk = 'High'
            elif cumulative_3day < -0.005:
                sentiment = 'Short Bias'
                squeeze_risk = 'Medium'
            else:
                sentiment = 'Neutral'
                squeeze_risk = 'None'
            
            logger.debug(
                f"[FUNDING] {coin}: cumul_3d={cumulative_3day:.4f}, "
                f"sentiment={sentiment}, squeeze_risk={squeeze_risk}"
            )
            
            return {
                'current_funding_rate': rates[-1] if rates else 0,
                'cumulative_3day': cumulative_3day,
                'avg_hourly_rate': avg_hourly_rate,
                'trend': trend,
                'sentiment': sentiment,
                'squeeze_risk': squeeze_risk,
                'num_data_points': len(history)
            }
        except Exception as e:
            logger.warning(f"Error calculating funding rate for {coin}: {e}")
            return None

    # ============================================================
    # Integrated Score
    # ============================================================
    def calculate_advanced_score(self, coin: str, current_price: float = None, 
                                 current_funding_rate: float = None) -> Dict:
        """
        Calculate an integrated score combining all 5 metrics.
        
        Returns a composite score (0-100) and trading recommendation.
        """
        try:
            scores = {}
            
            # 1. Micro-Price
            micro = self.calculate_micro_price(coin)
            if micro:
                # If price is above micro-price, it's overvalued (bearish)
                if current_price and current_price > micro['micro_price']:
                    micro_score = 30  # Bearish
                elif current_price and current_price < micro['micro_price']:
                    micro_score = 70  # Bullish
                else:
                    micro_score = 50  # Neutral
                scores['micro_price'] = micro_score
            
            # 2. VPIN (Toxicity)
            vpin = self.calculate_vpin(coin)
            if vpin:
                # High toxicity is bad for trading
                if vpin['toxicity_level'] == 'High':
                    vpin_score = 35  # Reduce trading confidence
                elif vpin['toxicity_level'] == 'Medium':
                    vpin_score = 60
                else:
                    vpin_score = 75  # Low toxicity is good
                scores['vpin'] = vpin_score
            
            # 3. Leaky Bucket
            bucket = self.update_leaky_bucket(coin, buy_pressure=0)  # Will be called with actual pressure
            if bucket:
                if bucket['saturation'] == 'Critical':
                    bucket_score = 25  # Exhaustion warning
                elif bucket['saturation'] == 'High':
                    bucket_score = 50
                elif bucket['saturation'] == 'Medium':
                    bucket_score = 70
                else:
                    bucket_score = 85  # Low saturation is good
                scores['leaky_bucket'] = bucket_score
            
            # 4. Liquidity
            liquidity = self.detect_liquidity_gaps(coin)
            if liquidity:
                # Use liquidity score directly
                scores['liquidity'] = liquidity['liquidity_score']
            
            # 5. Funding Rate
            funding = self.calculate_cumulative_funding_rate(coin, current_funding_rate)
            if funding:
                # Adjust for squeeze risk
                if funding['squeeze_risk'] == 'High':
                    funding_score = 40
                elif funding['squeeze_risk'] == 'Medium':
                    funding_score = 55
                else:
                    funding_score = 75
                scores['funding'] = funding_score
            
            # Weighted average
            if scores:
                weights = {
                    'micro_price': 0.15,
                    'vpin': 0.20,
                    'leaky_bucket': 0.25,
                    'liquidity': 0.20,
                    'funding': 0.20
                }
                
                weighted_score = sum(
                    scores.get(key, 50) * weights[key] 
                    for key in weights
                )
                
                # Recommendation
                if weighted_score > 70:
                    recommendation = 'Strong Buy'
                elif weighted_score > 60:
                    recommendation = 'Buy'
                elif weighted_score > 40:
                    recommendation = 'Neutral'
                elif weighted_score > 30:
                    recommendation = 'Sell'
                else:
                    recommendation = 'Strong Sell'
                
                return {
                    'advanced_score': weighted_score,
                    'recommendation': recommendation,
                    'component_scores': scores,
                    'micro_price': micro,
                    'vpin': vpin,
                    'leaky_bucket': bucket,
                    'liquidity': liquidity,
                    'funding_rate': funding
                }
            
            return None
        except Exception as e:
            logger.warning(f"Error calculating advanced score for {coin}: {e}")
            return None
