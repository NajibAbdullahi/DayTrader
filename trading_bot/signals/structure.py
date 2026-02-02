"""
Structure Analyzer - Analyzes multi-timeframe EMA structure
"""
from typing import Optional


class StructureAnalyzer:
    def __init__(self, ohlcv_manager, exchange_data_manager):
        self.ohlcv = ohlcv_manager
        self.exchange = exchange_data_manager

    def calculate_structure_score(self, coin: str) -> Optional[float]:
        import logging
        logger = logging.getLogger("SignalGenerator")
        try:
            current_price = self.exchange.get_price(coin)
            if not current_price:
                logger.warning(f"  ⚠️  No current price for {coin}")
                self.structure_bias = {
                    'daily': 'UNKNOWN',
                    '4h': 'UNKNOWN',
                    '1h': 'UNKNOWN'
                }
                return 0
            score = 0
            breakdown = {}
            # --- Daily trend (20 points, bidirectional) ---
            daily_candles = self.ohlcv.get_candles(coin, '1d')
            if daily_candles and len(daily_candles) >= 200:
                closes_daily = [
                    float(c.get('c', 0)) for c in daily_candles[-200:]
                ]
                ema_200 = self.ohlcv.calculate_ema(closes_daily, 200)
                if ema_200 is None:
                    logger.warning(f"  ⚠️  No daily EMA-200 for {coin}")
                    breakdown['daily'] = 0
                    breakdown['daily_bias'] = 'UNKNOWN'
                else:
                    distance_pct = abs(current_price - ema_200) / ema_200
                    if current_price > ema_200:
                        if distance_pct > 0.05:
                            score += 20
                            breakdown['daily'] = 20
                        else:
                            score += 15
                            breakdown['daily'] = 15
                        breakdown['daily_bias'] = 'BULLISH'
                        logger.info(
                            f"  ✅ Daily bullish: {current_price} > {ema_200} "
                            f"(+{distance_pct*100:.1f}%)"
                        )
                    elif current_price < ema_200:
                        if distance_pct > 0.05:
                            score += 20
                            breakdown['daily'] = 20
                        else:
                            score += 15
                            breakdown['daily'] = 15
                        breakdown['daily_bias'] = 'BEARISH'
                        logger.info(
                            f"  ✅ Daily bearish: {current_price} < {ema_200} "
                            f"(-{distance_pct*100:.1f}%)"
                        )
                    else:
                        score += 10
                        breakdown['daily'] = 10
                        breakdown['daily_bias'] = 'NEUTRAL'
            else:
                logger.warning(f"  ⚠️  Not enough daily candles for {coin}")
                breakdown['daily'] = 0
                breakdown['daily_bias'] = 'UNKNOWN'

            # --- 4H trend (10 points, bidirectional) ---
            h4_candles = self.ohlcv.get_candles(coin, '4h')
            if h4_candles and len(h4_candles) >= 55:
                closes_h4 = [float(c.get('c', 0)) for c in h4_candles[-55:]]
                ema_55 = self.ohlcv.calculate_ema(closes_h4, 55)
                ema_21 = self.ohlcv.calculate_ema(closes_h4, 21)
                if ema_55 is None or ema_21 is None:
                    logger.warning(f"  ⚠️  Missing 4H EMAs for {coin}")
                    breakdown['4h'] = 0
                    breakdown['4h_bias'] = 'UNKNOWN'
                else:
                    if current_price > ema_55 and ema_21 > ema_55:
                        score += 10
                        breakdown['4h'] = 10
                        breakdown['4h_bias'] = 'BULLISH'
                        logger.info("  ✅ 4H bullish aligned")
                    elif current_price < ema_55 and ema_21 < ema_55:
                        score += 10
                        breakdown['4h'] = 10
                        breakdown['4h_bias'] = 'BEARISH'
                        logger.info("  ✅ 4H bearish aligned")
                    elif current_price > ema_55:
                        score += 5
                        breakdown['4h'] = 5
                        breakdown['4h_bias'] = 'BULLISH_PARTIAL'
                        logger.info("  ⚠️  4H partial bullish")
                    elif current_price < ema_55:
                        score += 5
                        breakdown['4h'] = 5
                        breakdown['4h_bias'] = 'BEARISH_PARTIAL'
                        logger.info("  ⚠️  4H partial bearish")
                    else:
                        breakdown['4h'] = 0
                        breakdown['4h_bias'] = 'NEUTRAL'
            else:
                logger.warning(f"  ⚠️  Not enough 4H candles for {coin}")
                breakdown['4h'] = 0
                breakdown['4h_bias'] = 'UNKNOWN'

            # --- 1H trend (10 points, bidirectional) ---
            h1_candles = self.ohlcv.get_candles(coin, '1h')
            if h1_candles and len(h1_candles) >= 21:
                closes_h1 = [float(c.get('c', 0)) for c in h1_candles[-21:]]
                ema_21 = self.ohlcv.calculate_ema(closes_h1, 21)
                ema_8 = self.ohlcv.calculate_ema(closes_h1, 8)
                if ema_21 is None or ema_8 is None:
                    logger.warning(f"  ⚠️  Missing 1H EMAs for {coin}")
                    breakdown['1h'] = 0
                    breakdown['1h_bias'] = 'UNKNOWN'
                else:
                    if current_price > ema_21 and ema_8 > ema_21:
                        score += 10
                        breakdown['1h'] = 10
                        breakdown['1h_bias'] = 'BULLISH'
                        logger.info("  ✅ 1H bullish aligned")
                    elif current_price < ema_21 and ema_8 < ema_21:
                        score += 10
                        breakdown['1h'] = 10
                        breakdown['1h_bias'] = 'BEARISH'
                        logger.info("  ✅ 1H bearish aligned")
                    elif current_price > ema_21:
                        score += 5
                        breakdown['1h'] = 5
                        breakdown['1h_bias'] = 'BULLISH_PARTIAL'
                        logger.info("  ⚠️  1H partial bullish")
                    elif current_price < ema_21:
                        score += 5
                        breakdown['1h'] = 5
                        breakdown['1h_bias'] = 'BEARISH_PARTIAL'
                        logger.info("  ⚠️  1H partial bearish")
                    else:
                        breakdown['1h'] = 0
                        breakdown['1h_bias'] = 'NEUTRAL'
            else:
                logger.warning(f"  ⚠️  Not enough 1H candles for {coin}")
                breakdown['1h'] = 0
                breakdown['1h_bias'] = 'UNKNOWN'

            logger.info(f"Structure breakdown: {breakdown} = {score}/40")
            # Store for direction logic
            self.structure_bias = {
                'daily': breakdown.get('daily_bias', 'UNKNOWN'),
                '4h': breakdown.get('4h_bias', 'UNKNOWN'),
                '1h': breakdown.get('1h_bias', 'UNKNOWN')
            }
            return min(40, score)
        except Exception as e:
            logger.error(f"[ERROR] Structure score: {e}")
            self.structure_bias = {
                'daily': 'UNKNOWN',
                '4h': 'UNKNOWN',
                '1h': 'UNKNOWN'
            }
            return 3
