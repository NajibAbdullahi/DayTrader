#!/usr/bin/env python3
"""Test bot startup without timeout."""

import asyncio
import sys
from trading_bot.main import TradingBot
from trading_bot.utils.logger import setup_logging

async def test_bot():
    """Test bot startup."""
    print("=" * 60)
    print("TESTING BOT STARTUP")
    print("=" * 60)
    
    try:
        # Setup logging
        setup_logging()
        
        # Create bot
        bot = TradingBot()
        print("\n✓ Bot created successfully")
        
        # Try to initialize components
        await bot.initialize()
        print("✓ Bot initialized successfully")
        print("\nBot is ready to trade!")
        print("=" * 60)
        
        # Shutdown cleanly
        await bot.shutdown()
        print("✓ Bot shutdown cleanly")
        
        return True
        
    except Exception as e:
        print(f"\n✗ Error during initialization: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    result = asyncio.run(test_bot())
    sys.exit(0 if result else 1)
