"""
Signal Generator - Combines all signals
"""

import logging
from datetime import datetime
from typing import Optional, Dict

logger = logging.getLogger("SignalGenerator")
logger.setLevel(logging.INFO)
if not logger.hasHandlers():
    handler = logging.StreamHandler()
    formatter = logging.Formatter('[%(asctime)s] %(levelname)s %(message)s')
    handler.setFormatter(formatter)
    logger.addHandler(handler)
  

class SignalGenerator:
    def get_cvd_vote(self, coin):
        """
        Get CVD vote with multi-timeframe confirmation and
        significance threshold.
        """
        # Get CVD for both timeframes
        cvd_15m = self.volume.get_cvd(coin, '15m')
        cvd_1h = self.volume.get_cvd(coin, '1h')

        # Moderate thresholds (adjust as needed)
        CVD_THRESHOLD_15M = 1000
        CVD_THRESHOLD_1H = 5000

        logger.debug(
            f"CVD voting - {coin}: 15m={cvd_15m:.2f}, 1h={cvd_1h:.2f}"
        )

        if cvd_15m > CVD_THRESHOLD_15M and cvd_1h > CVD_THRESHOLD_1H:
            logger.info(
                f"  ✅ CVD: BULLISH (15m={cvd_15m:.2f}, 1h={cvd_1h:.2f})"
            )
            return "BULLISH", cvd_15m, cvd_1h
        elif cvd_15m < -CVD_THRESHOLD_15M and cvd_1h < -CVD_THRESHOLD_1H:
            logger.info(
                f"  ✅ CVD: BEARISH (15m={cvd_15m:.2f}, 1h={cvd_1h:.2f})"
            )
            return "BEARISH", cvd_15m, cvd_1h
        else:
            logger.info(
                f"  ➖ CVD: NEUTRAL (15m={cvd_15m:.2f}, 1h={cvd_1h:.2f})"
            )
            return "NEUTRAL", cvd_15m, cvd_1h

    def __init__(
        self,
        structure_analyzer,
        volume_analyzer,
        orderbook_analyzer,
        risk_scorer,
    ):
        self.structure = structure_analyzer
        self.volume = volume_analyzer
        self.orderbook = orderbook_analyzer
        self.risk = risk_scorer

    async def generate_signal(
        self, coin: str, exchange_manager
    ) -> Optional[Dict]:
        try:
            logger.info("\n" + "=" * 50)
            logger.info(f"GENERATING SIGNAL FOR {coin}")
            logger.info("=" * 50)

            structure_score = (
                self.structure.calculate_structure_score(coin) or 0
            )
            logger.info(f"Structure Score: {structure_score}/40")
            volume_score = (
                self.volume.calculate_volume_score(coin, exchange_manager) or 0
            )
            logger.info(f"Volume Score: {volume_score}/30")
            orderbook_score = (
                self.orderbook.calculate_orderbook_score(coin) or 0
            )
            logger.info(f"OrderBook Score: {orderbook_score}/20")
            risk_score = self.risk.calculate_risk_score(coin) or 0
            logger.info(f"Risk Score: {risk_score}/10")
            total_score = (
                structure_score + volume_score + orderbook_score + risk_score
            )
            logger.info(f"TOTAL SCORE: {total_score}/100")
            max_possible = 40 + 30 + 20 + 10
            confidence = total_score / max_possible if max_possible > 0 else 0
            current_price = exchange_manager.get_price(coin)
            if not current_price:
                logger.warning("No current price, aborting signal.")
                return None

            # --- Flexible, multi-vote direction logic ---
            bullish_votes = 0
            bearish_votes = 0

            # Orderbook (example: use imbalance if available)
            imbalance = getattr(
                self.orderbook, 'get_orderbook_imbalance', lambda c: 0
            )(coin)
            if imbalance > 0.15:
                bullish_votes += 1
                logger.info(
                    f"  📊 Orderbook: BULLISH (imbalance={imbalance:.3f})"
                )
            elif imbalance < -0.15:
                bearish_votes += 1
                logger.info(
                    f"  📊 Orderbook: BEARISH (imbalance={imbalance:.3f})"
                )
            else:
                logger.info(
                    f"  📊 Orderbook: NEUTRAL (imbalance={imbalance:.3f})"
                )

            # Multi-timeframe CVD voting with significance threshold
            cvd_direction, cvd_15m, cvd_1h = self.get_cvd_vote(coin)
            if cvd_direction == "BULLISH":
                bullish_votes += 1
            elif cvd_direction == "BEARISH":
                bearish_votes += 1

            # Structure bias (from analyzer)
            structure_bias = getattr(
                self.structure,
                'structure_bias',
                {'daily': 'UNKNOWN', '4h': 'UNKNOWN', '1h': 'UNKNOWN'}
            )
            # Daily trend (2 votes)
            if 'BULLISH' in structure_bias.get('daily', ''):
                bullish_votes += 2
                logger.info("  🏗️  Daily Structure: BULLISH (2 votes)")
            elif 'BEARISH' in structure_bias.get('daily', ''):
                bearish_votes += 2
                logger.info("  🏗️  Daily Structure: BEARISH (2 votes)")
            # 4H trend (1 vote)
            if 'BULLISH' in structure_bias.get('4h', ''):
                bullish_votes += 1
                logger.info("  🏗️  4H Structure: BULLISH (1 vote)")
            elif 'BEARISH' in structure_bias.get('4h', ''):
                bearish_votes += 1
                logger.info("  🏗️  4H Structure: BEARISH (1 vote)")
            # 1H trend (1 vote)
            if 'BULLISH' in structure_bias.get('1h', ''):
                bullish_votes += 1
                logger.info("  🏗️  1H Structure: BULLISH (1 vote)")
            elif 'BEARISH' in structure_bias.get('1h', ''):
                bearish_votes += 1
                logger.info("  🏗️  1H Structure: BEARISH (1 vote)")

            total_votes = bullish_votes + bearish_votes
            logger.info(
                f"\n  🗳️  VOTE TALLY: Bullish={bullish_votes}, "
                f"Bearish={bearish_votes}, Total={total_votes}"
            )

            direction = None
            if bullish_votes >= 3:
                direction = "LONG"
                logger.info("  ✅ DIRECTION: LONG (bullish consensus)")
            elif bearish_votes >= 3:
                direction = "SHORT"
                logger.info("  ✅ DIRECTION: SHORT (bearish consensus)")
            else:
                logger.warning(
                    f"  ❌ DIRECTION: None (no consensus - "
                    f"{bullish_votes}B vs {bearish_votes}B)"
                )

            if not direction or confidence < 0.5:
                logger.warning(
                    "❌ Signal rejected: direction={}, "
                    "confidence={:.2f}".format(
                        direction, confidence
                    )
                )
                return None
            logger.info(
                "✅ SIGNAL GENERATED: {} with confidence {:.2f}".format(
                    direction, confidence
                )
            )
            return {
                'timestamp': int(datetime.utcnow().timestamp() * 1000),
                'coin': coin,
                'direction': direction,
                'confidence': confidence,
                'structure_score': structure_score,
                'volume_score': volume_score,
                'orderbook_score': orderbook_score,
                'risk_score': risk_score,
                'total_score': total_score,
                'entry_price': current_price,
                'reason': (
                    f"Structure: {structure_score:.1f}, "
                    f"Volume: {volume_score:.1f}, "
                    f"OB: {orderbook_score:.1f}"
                ),
            }
        except Exception as e:
            logger.error(f"[ERROR] Signal generation: {e}")
            return None
