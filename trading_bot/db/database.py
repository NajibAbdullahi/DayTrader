"""
Database schema and management for trading bot
Handles all persistent data storage
"""

import sqlite3
import os
from datetime import datetime
from typing import Optional, List, Dict, Any


class TradingDatabase:
    """SQLite database for trading bot data"""

    def __init__(self, db_path: str = "trading_bot.db"):
        self.db_path = db_path
        self.conn: Optional[sqlite3.Connection] = None
        self.init_db()

    def init_db(self):
        """Initialize database and create tables"""
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        cursor = self.conn.cursor()

        # ORDERBOOK SNAPSHOTS TABLE
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS orderbook_snapshots (
                timestamp INTEGER,
                coin TEXT,
                mid_price REAL,
                spread REAL,
                spread_bps REAL,
                simple_imbalance REAL,
                depth_imbalance REAL,
                exp_imbalance REAL,
                bid_depth_20 REAL,
                ask_depth_20 REAL,
                best_bid REAL,
                best_ask REAL,
                PRIMARY KEY (timestamp, coin)
            )
        """)

        # CVD DATA TABLE
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS cvd_data (
                timestamp INTEGER,
                coin TEXT,
                cvd_1m REAL,
                cvd_5m REAL,
                cvd_15m REAL,
                cvd_1h REAL,
                PRIMARY KEY (timestamp, coin)
            )
        """)

        # OHLCV DATA TABLE
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ohlcv_data (
                timestamp INTEGER,
                coin TEXT,
                interval TEXT,
                open REAL,
                high REAL,
                low REAL,
                close REAL,
                volume REAL,
                ema_8 REAL,
                ema_21 REAL,
                ema_55 REAL,
                ema_200 REAL,
                rsi REAL,
                atr REAL,
                PRIMARY KEY (timestamp, coin, interval)
            )
        """)

        # FUNDING RATES TABLE
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS funding_rates (
                timestamp INTEGER,
                coin TEXT,
                funding_rate REAL,
                annualized_rate REAL,
                PRIMARY KEY (timestamp, coin)
            )
        """)

        # ACCOUNT STATE TABLE
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS account_state (
                timestamp INTEGER PRIMARY KEY,
                account_value REAL,
                margin_used REAL,
                withdrawable REAL,
                total_ntl_pos REAL,
                num_positions INTEGER
            )
        """)

        # POSITIONS TABLE
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS positions (
                timestamp INTEGER,
                coin TEXT,
                size REAL,
                entry_price REAL,
                unrealized_pnl REAL,
                leverage REAL,
                PRIMARY KEY (timestamp, coin)
            )
        """)

        # TRADES TABLE (executed trades)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS trades (
                trade_id TEXT PRIMARY KEY,
                timestamp INTEGER,
                coin TEXT,
                direction TEXT,
                entry_price REAL,
                size REAL,
                stop_loss REAL,
                take_profit_1 REAL,
                take_profit_2 REAL,
                take_profit_3 REAL,
                entry_time INTEGER,
                exit_time INTEGER,
                exit_price REAL,
                pnl REAL,
                pnl_pct REAL,
                status TEXT,
                confidence REAL,
                signal_type TEXT
            )
        """)

        # VOLUME PROFILE TABLE
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS volume_profile (
                timestamp INTEGER,
                coin TEXT,
                interval TEXT,
                poc REAL,
                vah REAL,
                val REAL,
                PRIMARY KEY (timestamp, coin, interval)
            )
        """)

        # SIGNALS TABLE
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS signals (
                signal_id TEXT PRIMARY KEY,
                timestamp INTEGER,
                coin TEXT,
                direction TEXT,
                confidence REAL,
                structure_score REAL,
                volume_score REAL,
                orderbook_score REAL,
                risk_score REAL,
                total_score REAL,
                entry_price REAL,
                stop_loss REAL,
                take_profits TEXT,
                reason TEXT
            )
        """)

        self.conn.commit()

    # ===== ORDERBOOK OPERATIONS =====
    def save_orderbook(self, data: Dict[str, Any]):
        """Save orderbook snapshot"""
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO orderbook_snapshots 
            (timestamp, coin, mid_price, spread, spread_bps, simple_imbalance, 
             depth_imbalance, exp_imbalance, bid_depth_20, ask_depth_20, best_bid, best_ask)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data['timestamp'], data['coin'], data['mid_price'], data['spread'],
            data['spread_bps'], data['simple_imbalance'], data['depth_imbalance'],
            data['exp_imbalance'], data['bid_depth_20'], data['ask_depth_20'],
            data['best_bid'], data['best_ask']
        ))
        self.conn.commit()

    def get_latest_orderbook(self, coin: str) -> Optional[Dict]:
        """Get latest orderbook data for coin"""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT * FROM orderbook_snapshots 
            WHERE coin = ? 
            ORDER BY timestamp DESC LIMIT 1
        """, (coin,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def get_orderbook_history(self, coin: str, limit: int = 60) -> List[Dict]:
        """Get orderbook history"""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT * FROM orderbook_snapshots 
            WHERE coin = ? 
            ORDER BY timestamp DESC LIMIT ?
        """, (coin, limit))
        return [dict(row) for row in cursor.fetchall()]

    # ===== CVD OPERATIONS =====
    def save_cvd(self, data: Dict[str, Any]):
        """Save CVD data"""
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO cvd_data 
            (timestamp, coin, cvd_1m, cvd_5m, cvd_15m, cvd_1h)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (data['timestamp'], data['coin'], data['cvd_1m'], data['cvd_5m'],
              data['cvd_15m'], data['cvd_1h']))
        self.conn.commit()

    def get_latest_cvd(self, coin: str) -> Optional[Dict]:
        """Get latest CVD data"""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT * FROM cvd_data 
            WHERE coin = ? 
            ORDER BY timestamp DESC LIMIT 1
        """, (coin,))
        row = cursor.fetchone()
        return dict(row) if row else None

    # ===== OHLCV OPERATIONS =====
    def save_ohlcv(self, data: Dict[str, Any]):
        """Save OHLCV candle data"""
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO ohlcv_data 
            (timestamp, coin, interval, open, high, low, close, volume,
             ema_8, ema_21, ema_55, ema_200, rsi, atr)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (data['timestamp'], data['coin'], data['interval'],
              data['open'], data['high'], data['low'], data['close'], data['volume'],
              data.get('ema_8'), data.get('ema_21'), data.get('ema_55'), data.get('ema_200'),
              data.get('rsi'), data.get('atr')))
        self.conn.commit()

    def get_ohlcv(self, coin: str, interval: str, limit: int = 200) -> List[Dict]:
        """Get OHLCV data"""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT * FROM ohlcv_data 
            WHERE coin = ? AND interval = ? 
            ORDER BY timestamp DESC LIMIT ?
        """, (coin, interval, limit))
        return [dict(row) for row in reversed(cursor.fetchall())]

    def get_latest_ohlcv(self, coin: str, interval: str) -> Optional[Dict]:
        """Get latest OHLCV candle"""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT * FROM ohlcv_data 
            WHERE coin = ? AND interval = ? 
            ORDER BY timestamp DESC LIMIT 1
        """, (coin, interval))
        row = cursor.fetchone()
        return dict(row) if row else None

    # ===== FUNDING RATES OPERATIONS =====
    def save_funding_rate(self, data: Dict[str, Any]):
        """Save funding rate"""
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO funding_rates 
            (timestamp, coin, funding_rate, annualized_rate)
            VALUES (?, ?, ?, ?)
        """, (data['timestamp'], data['coin'], data['funding_rate'], data['annualized_rate']))
        self.conn.commit()

    def get_latest_funding_rate(self, coin: str) -> Optional[Dict]:
        """Get latest funding rate"""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT * FROM funding_rates 
            WHERE coin = ? 
            ORDER BY timestamp DESC LIMIT 1
        """, (coin,))
        row = cursor.fetchone()
        return dict(row) if row else None

    # ===== ACCOUNT STATE OPERATIONS =====
    def save_account_state(self, data: Dict[str, Any]):
        """Save account state"""
        cursor = self.conn.cursor()
        timestamp = int(datetime.utcnow().timestamp() * 1000)
        cursor.execute("""
            INSERT INTO account_state 
            (timestamp, account_value, margin_used, withdrawable, total_ntl_pos, num_positions)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (timestamp, data['account_value'], data['margin_used'], data['withdrawable'],
              data['total_ntl_pos'], len(data.get('positions', []))))
        self.conn.commit()

    def get_latest_account_state(self) -> Optional[Dict]:
        """Get latest account state"""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT * FROM account_state 
            ORDER BY timestamp DESC LIMIT 1
        """)
        row = cursor.fetchone()
        return dict(row) if row else None

    # ===== POSITIONS OPERATIONS =====
    def save_position(self, timestamp: int, coin: str, data: Dict[str, Any]):
        """Save position data"""
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO positions 
            (timestamp, coin, size, entry_price, unrealized_pnl, leverage)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (timestamp, coin, data['size'], data['entry_price'],
              data['unrealized_pnl'], data['leverage']))
        self.conn.commit()

    def get_positions(self, timestamp: int) -> List[Dict]:
        """Get all positions at timestamp"""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT * FROM positions WHERE timestamp = ?
        """, (timestamp,))
        return [dict(row) for row in cursor.fetchall()]

    # ===== SIGNAL OPERATIONS =====
    def save_signal(self, signal: Dict[str, Any]):
        """Save trading signal"""
        cursor = self.conn.cursor()
        import uuid
        signal_id = str(uuid.uuid4())
        
        cursor.execute("""
            INSERT INTO signals 
            (signal_id, timestamp, coin, direction, confidence, structure_score,
             volume_score, orderbook_score, risk_score, total_score, entry_price,
             stop_loss, take_profits, reason)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (signal_id, signal['timestamp'], signal['coin'], signal['direction'],
              signal['confidence'], signal.get('structure_score'),
              signal.get('volume_score'), signal.get('orderbook_score'),
              signal.get('risk_score'), signal.get('total_score'),
              signal.get('entry_price'), signal.get('stop_loss'),
              str(signal.get('take_profits')), signal.get('reason')))
        self.conn.commit()
        return signal_id

    # ===== TRADE OPERATIONS =====
    def save_trade(self, trade: Dict[str, Any]):
        """Save trade execution"""
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO trades 
            (trade_id, timestamp, coin, direction, entry_price, size, stop_loss,
             take_profit_1, take_profit_2, take_profit_3, entry_time, exit_time,
             exit_price, pnl, pnl_pct, status, confidence, signal_type)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (trade['trade_id'], trade['timestamp'], trade['coin'], trade['direction'],
              trade['entry_price'], trade['size'], trade['stop_loss'],
              trade.get('take_profit_1'), trade.get('take_profit_2'), trade.get('take_profit_3'),
              trade['entry_time'], trade.get('exit_time'), trade.get('exit_price'),
              trade.get('pnl'), trade.get('pnl_pct'), trade['status'],
              trade['confidence'], trade.get('signal_type')))
        self.conn.commit()

    def get_active_trades(self) -> List[Dict]:
        """Get all active trades"""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT * FROM trades WHERE status = 'OPEN'
        """)
        return [dict(row) for row in cursor.fetchall()]

    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()
