import logging

logger = logging.getLogger(__name__)

class PositionSizer:
    """
    Calculate position size based on risk per trade
    """
    
    def __init__(self, config):
        self.config = config
        self.risk_per_trade = config['trading']['risk_per_trade']  # 0.01 = 1%

        if self.risk_per_trade <= 0:
            raise ValueError(
                "CONFIG ERROR: risk_per_trade must be > 0. "
                "Use decimal format (0.01 = 1%, 0.10 = 10%)."
            )
        if self.risk_per_trade > 1.0:
            raise ValueError(
                f"CONFIG ERROR: risk_per_trade = {self.risk_per_trade}. "
                f"This means {self.risk_per_trade * 100:.2f}% risk. "
                "Use decimal format (0.01 = 1%, 0.10 = 10%)."
            )
        if self.risk_per_trade > 0.20:
            logger.warning(
                "HIGH RISK: %.2f%% per trade. Consider 1-5%% instead.",
                self.risk_per_trade * 100,
            )
        
        logger.info(f"Position Sizer initialized: {self.risk_per_trade*100}% risk per trade")
    
    def calculate_size(
        self,
        account_balance: float,
        entry_price: float,
        stop_loss: float,
        confidence: float
    ) -> float:
        """
        Calculate position size based on account risk
        
        Formula:
        Position Size = (Account Balance × Risk%) / Stop Loss Distance
        
        Example:
        - Account: $40.25
        - Risk: 1% = $0.4025
        - Entry: $77,800
        - Stop: $76,000
        - SL Distance: $1,800
        - Position Size = $0.4025 / $1,800 × $77,800 = 0.0174 BTC
        """
        
        # Risk amount in dollars
        risk_amount_usd = account_balance * self.risk_per_trade
        
        # Stop loss distance in dollars
        sl_distance = abs(entry_price - stop_loss)
        
        # Position size in coin units
        position_size_usd = (risk_amount_usd / sl_distance) * entry_price
        position_size_coin = position_size_usd / entry_price
        
        # Adjust for confidence (optional)
        # High confidence = larger size (up to 1.2x)
        confidence_multiplier = 0.8 + (confidence * 0.4)
        position_size_coin *= confidence_multiplier
        
        logger.info(f"\n{'='*50}")
        logger.info(f"POSITION SIZING")
        logger.info(f"{'='*50}")
        logger.info(f"Account Balance: ${account_balance:,.2f}")
        logger.info(f"Risk Per Trade: {self.risk_per_trade*100}% = ${risk_amount_usd:,.2f}")
        logger.info(f"Entry Price: ${entry_price:,.2f}")
        logger.info(f"Stop Loss: ${stop_loss:,.2f}")
        logger.info(f"SL Distance: ${sl_distance:,.2f}")
        logger.info(f"Confidence: {confidence:.2%}")
        logger.info(f"Confidence Multiplier: {confidence_multiplier:.2f}x")
        logger.info(f"\n💰 POSITION SIZE:")
        logger.info(f"  Coin Units: {position_size_coin:.6f}")
        logger.info(f"  USD Value: ${position_size_coin * entry_price:,.2f}")
        logger.info(f"{'='*50}\n")
        
        return position_size_coin
