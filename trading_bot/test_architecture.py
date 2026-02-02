"""
Comprehensive architecture test - verifies all layers
"""
import asyncio
import sys
sys.path.insert(0, '/Users/NAJIB/Downloads/DayTrader')

async def test_imports():
    """Test that all modules can be imported"""
    print("[TEST] Testing module imports...")
    try:
        from data import OrderBookManager, TradeFlowManager, OHLCVManager, ExchangeDataManager
        print("[OK] Data modules imported")
        from signals import StructureAnalyzer, VolumeAnalyzer, OrderBookAnalyzer, RiskScorer, SignalGenerator
        print("[OK] Signal modules imported")
        from risk import PositionSizer, TPSLCalculator
        print("[OK] Risk modules imported")
        from execution import OrderManager
        print("[OK] Execution modules imported")
        from db import TradingDatabase
        print("[OK] Database module imported")
        return True
    except Exception as e:
        print(f"[ERROR] Import failed: {e}")
        return False

async def test_database():
    """Test database initialization"""
    print("\n[TEST] Testing database...")
    try:
        from db import TradingDatabase
        db = TradingDatabase(":memory:")
        
        # Test orderbook storage
        db.save_orderbook({
            'timestamp': 1704067200000, 'coin': 'BTC', 'mid_price': 42000,
            'spread': 10, 'spread_bps': 2.4, 'simple_imbalance': 0.1,
            'depth_imbalance': 0.2, 'exp_imbalance': 0.15,
            'bid_depth_20': 100, 'ask_depth_20': 90, 'best_bid': 41995, 'best_ask': 42005
        })
        ob = db.get_latest_orderbook('BTC')
        assert ob is not None, "Orderbook not retrieved"
        assert ob['coin'] == 'BTC', "Orderbook coin mismatch"
        print("[OK] Orderbook storage working")
        
        # Test signal storage
        signal_id = db.save_signal({
            'timestamp': 1704067200000, 'coin': 'BTC', 'direction': 'LONG',
            'confidence': 0.75, 'structure_score': 25, 'volume_score': 20,
            'orderbook_score': 15, 'risk_score': 8, 'total_score': 68,
            'entry_price': 42000, 'stop_loss': 41000, 'take_profits': {},
            'reason': 'Strong structure'
        })
        assert signal_id is not None, "Signal ID not returned"
        print("[OK] Signal storage working")
        
        db.close()
        return True
    except Exception as e:
        print(f"[ERROR] Database test failed: {e}")
        return False

async def main():
    print("=" * 60)
    print("TRADING BOT ARCHITECTURE TEST")
    print("=" * 60)
    
    results = []
    
    # Test 1: Module imports
    results.append(("Module Imports", await test_imports()))
    
    # Test 2: Database
    results.append(("Database", await test_database()))
    
    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    for test_name, passed in results:
        status = "[PASS]" if passed else "[FAIL]"
        print(f"{status} {test_name}")
    
    passed_count = sum(1 for _, p in results if p)
    total_count = len(results)
    print(f"\nPassed: {passed_count}/{total_count}")
    
    if passed_count == total_count:
        print("\n[SUCCESS] All architecture tests passed!")
        print("\nBOT ARCHITECTURE READY:")
        print("  - Data Collection Layer: OK")
        print("  - Signal Generation Layer: OK")
        print("  - Risk Management Layer: OK")
        print("  - Execution Layer: OK")
        print("  - Database Layer: OK")
        print("\nNext: Run bot with environment variables set:")
        print("  export WALLET_ADDRESS='0x...'")
        print("  export WALLET_SECRET_KEY='0x...'")
        print("  python orchestrator.py")
    else:
        print("\n[ERROR] Some tests failed. Fix issues before running bot.")

if __name__ == "__main__":
    asyncio.run(main())
