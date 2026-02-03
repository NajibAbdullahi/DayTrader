"""
Unified Alpha Scoring Model
Master signal filter combining all trading metrics into a single coherent framework.

Structure:
- Trend Context (100 pts): Sets market bias
  * HTF Structure (40 pts): Daily/4H/1H alignment
  * Volume CVD (30 pts): Buy/Sell volume confirmation
  * Funding Gravity (30 pts): 72h cumulative funding rate
  
- Micro-Execution (100 pts): Times optimal entry
  * Micro-Price (40 pts): Volume-weighted price prediction
  * VPIN Toxicity (30 pts): Order flow safety filter
  * Leaky Bucket (30 pts): Momentum exhaustion detector

Workflow: Filter (Structure+Funding) → Confirm (CVD+VPIN) → Execute (Micro-Price+Bucket)
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, Optional, List, Tuple
from decimal import Decimal
import numpy as np

logger = logging.getLogger("UnifiedAlpha")
logger.setLevel(logging.INFO)
if not logger.hasHandlers():
    handler = logging.StreamHandler()
    formatter = logging.Formatter('[%(asctime)s] %(levelname)s [ALPHA] %(message)s')
    handler.setFormatter(formatter)
    logger.addHandler(handler)


class UnifiedAlphaScorer:
    """Master signal scorer combining all 6 metrics into unified framework"""
    
    def __init__(self, ohlcv_manager, orderbook_manager, exchange_data_manager, trades_manager=None):
        self.ohlcv = ohlcv_manager
        self.orderbook = orderbook_manager
        self.exchange_data = exchange_data_manager
        self.trades = trades_manager  # Optional: TradeFlowManager or similar
        
        # State tracking
        self.leaky_buckets = {}  # {coin: {'value': float, 'last_update': datetime}}
        self.vpin_state = {}  # {coin: {'volume_buckets': [], 'buy_volume': []}}
        self.cvd_history = {}  # {coin: [(timestamp, cvd), ...]}
        self.funding_rate_history = {}  # {coin: [(timestamp, rate), ...]}
        
    # ================================================================
    # UNIFIED ALPHA SCORE (0-200 pts total)
    # ================================================================
    def calculate_unified_alpha_score(self, coin: str, direction: str = 'LONG') -> Dict:
        """
        Calculate the master unified alpha score (0-200 points total).
        
        Args:
            coin: Trading pair (e.g., 'BTC')
            direction: 'LONG' or 'SHORT'
        
        Returns: {
            'total_score': 0-200,
            'trend_context': 0-100,  # HTF + CVD + Funding
            'micro_execution': 0-100,  # Micro-Price + VPIN + Bucket
            'direction_bias': 'LONG' | 'SHORT' | 'NEUTRAL',
            'conviction': 'STRONG' | 'MODERATE' | 'WEAK',
            'recommendation': 'TAKE_TRADE' | 'WAIT' | 'AVOID',
            'components': {...},  # Detailed breakdown
            'timestamp': datetime
        }
        """
        
        logger.info(f"\n{'='*70}")
        logger.info(f"[UNIFIED ALPHA] Calculating master score for {coin} ({direction})")
        logger.info(f"{'='*70}")
        
        components = {}
        
        # ================================================================
        # TREND CONTEXT (100 pts) - Sets the Market Bias
        # ================================================================
        logger.info("\n[TREND CONTEXT] Phase 1: Setting Market Bias...")
        
        # 1. HTF STRUCTURE (40 pts): Daily, 4H, 1H alignment
        htf_score = self._score_htf_structure(coin, direction)
        components['htf_structure'] = htf_score
        logger.info(f"  [1/6] HTF Structure: {htf_score['score']}/40 ({htf_score['status']})")
        logger.info(f"        Daily: {htf_score['daily']}, 4H: {htf_score['4h']}, 1H: {htf_score['1h']}")
        
        # 2. VOLUME CVD (30 pts): Cumulative buy/sell confirmation
        cvd_score = self._score_cvd_volume(coin, direction)
        components['cvd_volume'] = cvd_score
        logger.info(f"  [2/6] Volume CVD: {cvd_score['score']}/30 ({cvd_score['status']})")
        logger.info(f"        15m slope: {cvd_score['slope_15m']:.4f}, 1h slope: {cvd_score['slope_1h']:.4f}")
        if cvd_score['divergence']:
            logger.warning(f"        ⚠️ DIVERGENCE DETECTED: Price and CVD trend mismatch!")
        
        # 3. FUNDING GRAVITY (30 pts): 72h cumulative funding
        funding_score = self._score_funding_gravity(coin, direction)
        components['funding_gravity'] = funding_score
        logger.info(f"  [3/6] Funding Gravity: {funding_score['score']}/30 ({funding_score['sentiment']})")
        logger.info(f"        72h cumulative: {funding_score['cumulative_72h']:.6f}")
        logger.info(f"        Direction alignment: {funding_score['alignment']}")
        
        trend_context_score = htf_score['score'] + cvd_score['score'] + funding_score['score']
        
        # ================================================================
        # MICRO-EXECUTION (100 pts) - Times the Entry
        # ================================================================
        logger.info("\n[MICRO-EXECUTION] Phase 2: Timing the Entry...")
        
        # 4. MICRO-PRICE (40 pts): Volume-weighted fair price
        micro_price_score = self._score_micro_price(coin, direction)
        components['micro_price'] = micro_price_score
        logger.info(f"  [4/6] Micro-Price: {micro_price_score['score']}/40 ({micro_price_score['prediction']})")
        logger.info(f"        Fair value: ${micro_price_score['micro_price']:.2f} vs mark: ${micro_price_score['mark_price']:.2f}")
        logger.info(f"        Imbalance: {micro_price_score['bid_ask_imbalance']:.2f}x")
        
        # 5. VPIN TOXICITY (30 pts): Order flow safety filter
        vpin_score = self._score_vpin_toxicity(coin, direction)
        components['vpin_toxicity'] = vpin_score
        logger.info(f"  [5/6] VPIN Toxicity: {vpin_score['score']}/30 ({vpin_score['toxicity_level']})")
        logger.info(f"        VPIN value: {vpin_score['vpin']:.3f}, Trend: {vpin_score['trend']}")
        if vpin_score['should_reduce_conviction']:
            logger.warning(f"        ⚠️ HIGH TOXICITY: Reduce other scores by 50%")
        
        # 6. LEAKY BUCKET (30 pts): Momentum exhaustion
        bucket_score = self._score_leaky_bucket(coin, direction)
        components['leaky_bucket'] = bucket_score
        logger.info(f"  [6/6] Leaky Bucket: {bucket_score['score']}/30 ({bucket_score['saturation']})")
        logger.info(f"        Saturation level: {bucket_score['bucket_level']:.1f}%")
        logger.info(f"        Momentum signal: {bucket_score['momentum_signal']}")
        
        micro_execution_score = micro_price_score['score'] + vpin_score['score'] + bucket_score['score']
        
        # ================================================================
        # APPLY VPIN TOXICITY MULTIPLIER (Safety Filter)
        # ================================================================
        vpin_multiplier = 1.0
        if vpin_score['should_reduce_conviction']:
            vpin_multiplier = 0.5
            logger.warning(f"\n🛑 [TOXICITY MULTIPLIER] High VPIN detected ({vpin_score['vpin']:.3f}). Halving conviction scores.")
            # Reduce ALL scores by 50% (not just micro-execution)
            # This applies to both trend context and micro-execution
            trend_context_score = trend_context_score * 0.5
            micro_execution_score = vpin_score['score'] + (micro_price_score['score'] * 0.5) + (bucket_score['score'] * 0.5)
        
        # ================================================================
        # TOTAL SCORE & CONVICTION
        # ================================================================
        total_score = trend_context_score + micro_execution_score
        
        # Determine direction bias from HTF + Funding
        htf_supports_direction = htf_score['score'] >= 20
        funding_supports_direction = funding_score['score'] >= 18
        
        if htf_supports_direction and funding_supports_direction:
            direction_bias = direction
        elif not htf_supports_direction:
            direction_bias = 'OPPOSITE' if direction == 'LONG' else 'LONG'
        else:
            direction_bias = 'NEUTRAL'
        
        # Determine conviction and recommendation
        # Be more permissive when mega-trend is confirmed (HTF + Funding + Micro-Price aligned)
        mega_trend_confirmed = htf_score.get('mega_trend', False)
        
        if total_score >= 160:
            conviction = 'STRONG'
            recommendation = 'TAKE_TRADE'
        elif total_score >= 130:
            conviction = 'MODERATE'
            recommendation = 'TAKE_TRADE'
        elif total_score >= 100:
            conviction = 'MODERATE'
            recommendation = 'TAKE_TRADE'
        elif total_score >= 75 and mega_trend_confirmed:
            # In mega-trends, allow WEAK conviction if trend is confirmed
            conviction = 'WEAK'
            recommendation = 'TAKE_TRADE'
        elif total_score >= 75:
            conviction = 'WEAK'
            recommendation = 'WAIT'
        else:
            conviction = 'VERY_WEAK'
            recommendation = 'AVOID'
        
        # Additional kill switches
        if vpin_score['toxicity_level'] == 'Critical':
            recommendation = 'AVOID'
            logger.error(f"🛑 CRITICAL TOXICITY: Trade rejected.")
        
        if bucket_score['saturation'] == 'Critical':
            recommendation = 'AVOID'
            logger.error(f"🛑 EXHAUSTION: Momentum exhausted. Trade rejected.")
        
        if cvd_score['divergence'] and cvd_score['score'] < 10:
            recommendation = 'WAIT'
            logger.warning(f"⚠️ CVD DIVERGENCE: Waiting for confirmation.")
        
        result = {
            'total_score': min(200, total_score),  # Cap at 200
            'trend_context': trend_context_score,
            'micro_execution': micro_execution_score,
            'direction_bias': direction_bias,
            'conviction': conviction,
            'recommendation': recommendation,
            'components': components,
            'timestamp': datetime.now()
        }
        
        # Log final decision
        logger.info(f"\n{'='*70}")
        logger.info(f"[FINAL DECISION]")
        logger.info(f"  Total Score: {result['total_score']:.1f}/200")
        logger.info(f"  Trend Context: {trend_context_score:.1f}/100")
        logger.info(f"  Micro-Execution: {micro_execution_score:.1f}/100")
        logger.info(f"  Conviction: {conviction}")
        logger.info(f"  Recommendation: {recommendation}")
        logger.info(f"  Direction Bias: {direction_bias}")
        logger.info(f"{'='*70}\n")
        
        return result
    
    # ================================================================
    # SCORING COMPONENTS (Individual Metrics)
    # ================================================================
    
    def _score_htf_structure(self, coin: str, direction: str) -> Dict:
        """
        Score HTF Structure (40 pts): Binary alignment across Daily (20), 4H (10), 1H (10).
        
        Differentiates between Trend vs Deep Retracement:
        - If daily/4H are strong, allow 1H counter-trend (score 10, not 0)
        - This prevents "fighting the tide" while allowing retracements
        
        Returns binary scores for each timeframe based on price relative to EMAs or pivots.
        """
        try:
            # Get OHLCV data for different timeframes
            daily_data = self.ohlcv.get_latest(coin, timeframe='1d', limit=50) if hasattr(self.ohlcv, 'get_latest') else None
            h4_data = self.ohlcv.get_latest(coin, timeframe='4h', limit=50) if hasattr(self.ohlcv, 'get_latest') else None
            h1_data = self.ohlcv.get_latest(coin, timeframe='1h', limit=50) if hasattr(self.ohlcv, 'get_latest') else None
            
            # Score each timeframe (Bullish = 1, Bearish = 0)
            daily_bullish = daily_data and self._is_bullish_structure(daily_data, direction)
            h4_bullish = h4_data and self._is_bullish_structure(h4_data, direction)
            h1_bullish = h1_data and self._is_bullish_structure(h1_data, direction)
            
            daily_score = 20 if daily_bullish else 0
            h4_score = 10 if h4_bullish else 0
            
            # For 1H: Score 10 if aligned, but also score 10 if Daily+4H are aligned (retracement)
            # This allows counter-trend 1H when higher timeframes confirm direction
            if h1_bullish:
                h1_score = 10  # Aligned = full score
            elif daily_bullish and h4_bullish:
                h1_score = 10  # Deep retracement in mega-trend = still 10
            else:
                h1_score = 0   # Truly opposed
            
            total = daily_score + h4_score + h1_score
            
            return {
                'score': total,
                'daily': '✓' if daily_bullish else '✗',
                '4h': '✓' if h4_bullish else '✗',
                '1h': '✓' if h1_bullish else '✗',
                'status': 'STRONG BIAS' if total >= 35 else 'MODERATE BIAS' if total >= 20 else 'OPPOSED',
                'mega_trend': (daily_bullish and h4_bullish)
            }
        except Exception as e:
            logger.debug(f"HTF structure error: {e}")
            return {'score': 0, 'daily': '?', '4h': '?', '1h': '?', 'status': 'DATA_MISSING', 'mega_trend': False}
    
    def _score_cvd_volume(self, coin: str, direction: str) -> Dict:
        """
        Score CVD Volume (30 pts): Confirmation that price move is "real".
        
        Compares price slope to volume bias. If they align: +30.
        If divergence: 0 (Bull/Bear trap).
        
        Falls back to orderbook imbalance if trade data unavailable.
        """
        try:
            # Try to get actual CVD from trades
            trades = self.trades.get_recent_trades(coin, limit=500) if self.trades and hasattr(self.trades, 'get_recent_trades') else []
            
            if trades:
                # Calculate CVD from trades
                cvd_values = []
                for trade in trades:
                    is_buy = trade.get('is_buy', False)
                    volume = float(trade.get('amount', 0))
                    cvd_values.append(volume if is_buy else -volume)
                
                cumulative_cvd = sum(cvd_values)
                price_moving_up = direction == 'LONG'
                cvd_moving_up = cumulative_cvd > 0
                divergence = price_moving_up != cvd_moving_up
                
                score = 0 if divergence else 30
                slope_15m = cumulative_cvd / max(len(cvd_values), 1)
                slope_1h = slope_15m
                
                return {
                    'score': score,
                    'slope_15m': slope_15m,
                    'slope_1h': slope_1h,
                    'cvd': cumulative_cvd,
                    'divergence': divergence,
                    'status': 'HIGH_CONVICTION' if not divergence and score == 30 else 'DIVERGENCE_WARNING' if divergence else 'NEUTRAL',
                    'source': 'TRADES'
                }
            else:
                # Fallback: Use orderbook bid/ask imbalance as CVD proxy
                orderbook = None
                if hasattr(self.orderbook, 'get_orderbook'):
                    orderbook = self.orderbook.get_orderbook(coin)
                elif hasattr(self.orderbook, 'get_latest_orderbook'):
                    orderbook = self.orderbook.get_latest_orderbook(coin)
                
                if orderbook and 'bids' in orderbook and 'asks' in orderbook:
                    bids = orderbook.get('bids', [])
                    asks = orderbook.get('asks', [])
                    
                    bid_vol = sum(float(v) for _, v in bids[:5]) if bids else 0
                    ask_vol = sum(float(v) for _, v in asks[:5]) if asks else 0
                    
                    # Bid/Ask imbalance indicates sentiment
                    net_volume = bid_vol - ask_vol
                    price_moving_up = direction == 'LONG'
                    volume_supporting = net_volume > 0
                    divergence = price_moving_up != volume_supporting
                    
                    score = 0 if divergence else 30
                    
                    return {
                        'score': score,
                        'slope_15m': net_volume / max(bid_vol + ask_vol, 1),
                        'slope_1h': net_volume / max(bid_vol + ask_vol, 1),
                        'cvd': net_volume,
                        'divergence': divergence,
                        'status': 'HIGH_CONVICTION' if not divergence and score == 30 else 'DIVERGENCE_WARNING' if divergence else 'NEUTRAL',
                        'source': 'ORDERBOOK_FALLBACK'
                    }
                else:
                    return {
                        'score': 15,  # Neutral if no data
                        'slope_15m': 0,
                        'slope_1h': 0,
                        'divergence': False,
                        'status': 'NO_DATA',
                        'source': 'NONE'
                    }
        except Exception as e:
            logger.debug(f"CVD volume error: {e}")
            return {
                'score': 15, 'slope_15m': 0, 'slope_1h': 0, 'divergence': False,
                'status': 'ERROR', 'source': 'ERROR'
            }
    
    def _score_funding_gravity(self, coin: str, direction: str) -> Dict:
        """
        Score Funding Gravity (30 pts): 72h cumulative funding rate.
        
        If direction matches funding sentiment, get paid by other side.
        +30 if favorable, 0 if unfavorable, 15 if neutral.
        """
        try:
            # Get funding rate history (would come from exchange data)
            funding_history = self.exchange_data.get_funding_history(coin, hours=72) if hasattr(self.exchange_data, 'get_funding_history') else []
            
            if not funding_history:
                return {
                    'score': 15,
                    'cumulative_72h': 0,
                    'sentiment': 'NEUTRAL',
                    'alignment': 'UNKNOWN',
                    'individual_rates': []
                }
            
            cumulative = sum(float(rate) for rate in funding_history)
            avg_rate = cumulative / len(funding_history) if funding_history else 0
            
            # Scoring logic
            if direction == 'LONG' and avg_rate < -0.001:  # Negative funding = getting paid for longs
                score = 30
                sentiment = 'FAVORABLE'
                alignment = 'DIRECTIONAL ADVANTAGE'
            elif direction == 'SHORT' and avg_rate > 0.001:  # Positive funding = getting paid for shorts
                score = 30
                sentiment = 'FAVORABLE'
                alignment = 'DIRECTIONAL ADVANTAGE'
            elif abs(avg_rate) < 0.0001:
                score = 15
                sentiment = 'NEUTRAL'
                alignment = 'NEUTRAL'
            else:
                score = 0
                sentiment = 'UNFAVORABLE'
                alignment = 'DIRECTIONAL DISADVANTAGE'
            
            return {
                'score': score,
                'cumulative_72h': cumulative,
                'average_rate': avg_rate,
                'sentiment': sentiment,
                'alignment': alignment,
                'individual_rates': funding_history[-5:] if funding_history else []  # Last 5 rates
            }
        except Exception as e:
            logger.debug(f"Funding gravity error: {e}")
            return {'score': 15, 'cumulative_72h': 0, 'sentiment': 'NEUTRAL', 'alignment': 'ERROR', 'individual_rates': []}
    
    def _score_micro_price(self, coin: str, direction: str) -> Dict:
        """
        Score Micro-Price (40 pts): Volume-weighted fair price prediction.
        
        P_micro = (ask*bid_vol + bid*ask_vol) / (bid_vol + ask_vol)
        
        If P_micro indicates direction is favorable: +40, else: 0-20.
        
        Handles empty orderbooks gracefully.
        """
        try:
            # Get order book - try both method names
            orderbook = None
            if hasattr(self.orderbook, 'get_orderbook'):
                orderbook = self.orderbook.get_orderbook(coin)
            elif hasattr(self.orderbook, 'get_latest_orderbook'):
                orderbook = self.orderbook.get_latest_orderbook(coin)
            
            if not orderbook or 'bids' not in orderbook or 'asks' not in orderbook:
                logger.debug(f"[MICRO-PRICE] No orderbook data for {coin}")
                return {
                    'score': 20,  # Neutral if no data
                    'micro_price': 0,
                    'mark_price': 0,
                    'bid_ask_imbalance': 1.0,
                    'prediction': 'NO_DATA',
                    'spread_bias': 0,
                    'price_diff_pct': 0
                }
            
            # Parse order book - take top 10 levels for better signal
            bids = [(float(p), float(v)) for p, v in orderbook['bids'][:10]]
            asks = [(float(p), float(v)) for p, v in orderbook['asks'][:10]]
            
            if not bids or not asks:
                logger.debug(f"[MICRO-PRICE] Empty bids/asks for {coin}")
                return {
                    'score': 20,
                    'micro_price': 0,
                    'mark_price': 0,
                    'bid_ask_imbalance': 1.0,
                    'prediction': 'EMPTY_BOOK',
                    'spread_bias': 0,
                    'price_diff_pct': 0
                }
            
            bid_price = bids[0][0]
            ask_price = asks[0][0]
            bid_vol = sum(v for _, v in bids)
            ask_vol = sum(v for _, v in asks)
            
            # Calculate micro price
            if bid_vol + ask_vol > 0:
                micro_price = (ask_price * bid_vol + bid_price * ask_vol) / (bid_vol + ask_vol)
            else:
                micro_price = (bid_price + ask_price) / 2
            
            mark_price = (bid_price + ask_price) / 2
            imbalance = bid_vol / max(ask_vol, 0.001)
            
            # Score based on direction
            price_diff_pct = (micro_price - mark_price) / mark_price * 100 if mark_price > 0 else 0
            
            logger.debug(f"[MICRO-PRICE] {coin}: micro=${micro_price:.2f} vs mark=${mark_price:.2f} (delta={price_diff_pct:.3f}%)")
            
            if direction == 'LONG' and price_diff_pct > 0.05:  # Micro-price above mark = bullish
                score = 40
                prediction = 'BULLISH'
            elif direction == 'SHORT' and price_diff_pct < -0.05:  # Micro-price below mark = bearish
                score = 40
                prediction = 'BEARISH'
            elif abs(price_diff_pct) < 0.05:
                score = 20
                prediction = 'NEUTRAL'
            else:
                score = 10
                prediction = 'OPPOSED'
            
            return {
                'score': score,
                'micro_price': micro_price,
                'mark_price': mark_price,
                'bid_ask_imbalance': imbalance,
                'spread_bias': 1 if bid_vol > ask_vol else (-1 if ask_vol > bid_vol else 0),
                'prediction': prediction,
                'price_diff_pct': price_diff_pct
            }
        except Exception as e:
            logger.debug(f"Micro-price error: {e}")
            return {
                'score': 20, 'micro_price': 0, 'mark_price': 0, 'bid_ask_imbalance': 1.0,
                'prediction': 'ERROR', 'spread_bias': 0, 'price_diff_pct': 0
            }
    
    def _score_vpin_toxicity(self, coin: str, direction: str) -> Dict:
        """
        Score VPIN Toxicity (30 pts): Order flow toxicity as safety multiplier.
        
        VPIN measures bid/ask imbalance. High imbalance can mean:
        1. Strong directional interest (good for our direction)
        2. Toxic orderflow (bad - manipulation or information leakage)
        
        Scoring:
        - If VPIN aligns with our direction: HIGH score (30)
        - If VPIN opposes our direction: LOW score (0)  
        - If VPIN neutral: MODERATE score (15)
        
        Only reduce conviction if VPIN is EXTREME (>0.95) AND opposed to direction.
        """
        try:
            # Calculate VPIN from recent orderbook data
            vpin = self._calculate_vpin(coin)
            
            # Get bid/ask imbalance direction
            orderbook = None
            if hasattr(self.orderbook, 'get_orderbook'):
                orderbook = self.orderbook.get_orderbook(coin)
            elif hasattr(self.orderbook, 'get_latest_orderbook'):
                orderbook = self.orderbook.get_latest_orderbook(coin)
            
            bid_vol = 0
            ask_vol = 0
            imbalance_direction = 'neutral'
            
            if orderbook:
                bids = orderbook.get('bids', [])
                asks = orderbook.get('asks', [])
                bid_vol = sum(float(v) for _, v in bids[:5])
                ask_vol = sum(float(v) for _, v in asks[:5])
                
                if bid_vol > ask_vol * 1.1:
                    imbalance_direction = 'bullish'
                elif ask_vol > bid_vol * 1.1:
                    imbalance_direction = 'bearish'
                else:
                    imbalance_direction = 'neutral'
            
            # Score based on alignment with direction
            if imbalance_direction == direction.lower():
                # VPIN aligns with our direction = strong interest = good
                toxicity_level = 'Favorable' if vpin > 0.7 else 'Aligned'
                score = 30
                should_reduce = False
                trend = 'supporting'
            elif imbalance_direction == 'neutral':
                # VPIN is balanced
                toxicity_level = 'Balanced'
                score = 20
                should_reduce = False
                trend = 'neutral'
            else:
                # VPIN opposes our direction
                if vpin > 0.95:
                    # EXTREME and opposed = potential manipulation
                    toxicity_level = 'Extreme'
                    score = 0
                    should_reduce = True
                    trend = 'deteriorating'
                elif vpin > 0.75:
                    # Strong opposition but not extreme
                    toxicity_level = 'Opposed'
                    score = 5
                    should_reduce = False
                    trend = 'resistance'
                else:
                    # Mild opposition
                    toxicity_level = 'Slight_Opposition'
                    score = 15
                    should_reduce = False
                    trend = 'challenging'
            
            return {
                'score': score,
                'vpin': vpin,
                'imbalance_direction': imbalance_direction,
                'toxicity_level': toxicity_level,
                'trend': trend,
                'should_reduce_conviction': should_reduce,
                'status': 'TOXIC' if should_reduce else 'HEALTHY'
            }
        except Exception as e:
            logger.debug(f"VPIN toxicity error: {e}")
            return {
                'score': 15, 'vpin': 0.5, 'imbalance_direction': 'neutral',
                'toxicity_level': 'Error', 'trend': 'unknown',
                'should_reduce_conviction': False, 'status': 'ERROR'
            }
    
    def _score_leaky_bucket(self, coin: str, direction: str) -> Dict:
        """
        Score Leaky Bucket (30 pts): Momentum exhaustion detection.
        
        Accumulates trade intensity with exponential decay. Critical saturation = exhaustion.
        """
        try:
            bucket = self.leaky_buckets.get(coin, {'value': 0, 'last_update': datetime.now()})
            
            # Get recent trades to measure intensity
            trades = self.trades.get_recent_trades(coin, limit=100) if self.trades and hasattr(self.trades, 'get_recent_trades') else []
            
            if not trades:
                bucket_level = bucket['value']
                saturation = 'Low'
                momentum_signal = 'NEUTRAL'
                score = 15
            else:
                # Calculate trade intensity
                total_volume = sum(float(t.get('amount', 0)) for t in trades)
                intensity = min(total_volume / 1000, 1.0)  # Normalize to 0-1
                
                # Update bucket with decay
                now = datetime.now()
                time_delta = (now - bucket.get('last_update', now)).total_seconds()
                decay_rate = 0.05  # 5% per second
                bucket['value'] = bucket['value'] * (1 - decay_rate) ** time_delta + intensity * 100
                bucket['last_update'] = now
                
                bucket_level = min(bucket['value'], 100)
                
                # Saturation levels
                if bucket_level > 80:
                    saturation = 'Critical'
                    momentum_signal = 'EXHAUSTION'
                    score = 0
                elif bucket_level > 60:
                    saturation = 'High'
                    momentum_signal = 'EXTENDED'
                    score = 10
                elif bucket_level > 40:
                    saturation = 'Moderate'
                    momentum_signal = 'BUILDING'
                    score = 20
                else:
                    saturation = 'Low'
                    momentum_signal = 'FRESH'
                    score = 30
            
            self.leaky_buckets[coin] = bucket
            
            return {
                'score': score,
                'bucket_level': bucket_level,
                'saturation': saturation,
                'momentum_signal': momentum_signal,
                'status': 'EXHAUSTED' if saturation == 'Critical' else saturation
            }
        except Exception as e:
            logger.debug(f"Leaky bucket error: {e}")
            return {
                'score': 15, 'bucket_level': 50, 'saturation': 'Moderate',
                'momentum_signal': 'UNKNOWN', 'status': 'ERROR'
            }
    
    # ================================================================
    # HELPER FUNCTIONS
    # ================================================================
    
    def _is_bullish_structure(self, ohlcv_data: List, direction: str) -> bool:
        """Determine if structure is bullish (for LONG) or bearish (for SHORT)."""
        if not ohlcv_data or len(ohlcv_data) < 20:
            return True
        
        # Simple check: recent close > 20-period EMA
        closes = [float(candle[4]) for candle in ohlcv_data[-20:]]
        ema_20 = sum(closes) / len(closes)
        recent_close = closes[-1]
        
        is_bullish = recent_close > ema_20
        return is_bullish if direction == 'LONG' else not is_bullish
    
    def _calculate_vpin(self, coin: str) -> float:
        """Calculate VPIN from orderbook volume imbalance."""
        try:
            orderbook = None
            if hasattr(self.orderbook, 'get_orderbook'):
                orderbook = self.orderbook.get_orderbook(coin)
            elif hasattr(self.orderbook, 'get_latest_orderbook'):
                orderbook = self.orderbook.get_latest_orderbook(coin)
            
            if not orderbook:
                return 0.5
            
            bids = orderbook.get('bids', [])
            asks = orderbook.get('asks', [])
            
            bid_vol = sum(float(v) for _, v in bids[:5])
            ask_vol = sum(float(v) for _, v in asks[:5])
            
            total_vol = bid_vol + ask_vol
            if total_vol == 0:
                return 0.5
            
            # VPIN = |Volume Imbalance| / Total Volume
            vpin = abs(bid_vol - ask_vol) / total_vol
            return min(vpin, 1.0)
        except Exception:
            return 0.5
