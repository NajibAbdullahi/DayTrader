"""
Web Dashboard Server - Flask API for bot monitoring (Fixed)
"""
from flask import Flask, render_template, jsonify
from flask_cors import CORS
import sqlite3
import json
from datetime import datetime
import threading

app = Flask(__name__)
CORS(app)

# Global bot state
bot_state = {
    'connected': False,
    'wallet': '',
    'account_value': 0,
    'last_update': None,
    'prices': {},
    'signals': [],
    'trades': [],
    'positions': []
}

def get_db_data():
    """Fetch data from trading_bot.db"""
    try:
        conn = sqlite3.connect('trading_bot.db')
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # Get latest account state
        account = None
        try:
            cursor.execute("SELECT * FROM account_state ORDER BY timestamp DESC LIMIT 1")
            account = cursor.fetchone()
        except:
            pass
        
        # Get trades - handle gracefully if table doesn't exist
        trades = []
        try:
            cursor.execute("SELECT * FROM trades ORDER BY timestamp DESC LIMIT 20")
            trades = [dict(row) for row in cursor.fetchall()]
        except:
            pass
        
        # Get signals
        signals = []
        try:
            cursor.execute("SELECT * FROM signals ORDER BY timestamp DESC LIMIT 10")
            signals = [dict(row) for row in cursor.fetchall()]
        except:
            pass
        
        # Get positions
        positions = []
        if account:
            try:
                cursor.execute("SELECT * FROM positions WHERE timestamp = ? ORDER BY coin", (account['timestamp'],))
                positions = [dict(row) for row in cursor.fetchall()]
            except:
                pass
        
        conn.close()
        return account, trades, signals, positions
    except:
        return None, [], [], []

@app.route('/')
def dashboard():
    return render_template('dashboard.html')

@app.route('/api/status')
def get_status():
    """Get bot connection and account status"""
    account, _, _, _ = get_db_data()
    
    if account:
        bot_state['connected'] = True
        bot_state['account_value'] = account['account_value']
        bot_state['last_update'] = datetime.now().isoformat()
    
    return jsonify(bot_state)

@app.route('/api/account')
def get_account():
    """Get account details"""
    account, _, _, positions = get_db_data()
    
    if not account:
        return jsonify({'error': 'No account data', 'account_value': 0, 'margin_used': 0, 'withdrawable': 0, 'total_ntl_pos': 0, 'num_positions': 0, 'positions': []}), 200
    
    return jsonify({
        'account_value': account['account_value'],
        'margin_used': account['margin_used'],
        'withdrawable': account['withdrawable'],
        'total_ntl_pos': account['total_ntl_pos'],
        'num_positions': account['num_positions'],
        'positions': positions
    })

@app.route('/api/trades')
def get_trades():
    """Get active trades"""
    _, trades, _, _ = get_db_data()
    return jsonify(trades)

@app.route('/api/signals')
def get_signals():
    """Get recent signals"""
    _, _, signals, _ = get_db_data()
    return jsonify(signals)

@app.route('/api/stats')
def get_stats():
    """Get trading stats"""
    try:
        conn = sqlite3.connect('trading_bot.db')
        cursor = conn.cursor()
        
        total_trades = 0
        winning_trades = 0
        total_pnl = 0
        
        try:
            cursor.execute("SELECT COUNT(*) FROM trades")
            total_trades = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM trades WHERE pnl > 0")
            winning_trades = cursor.fetchone()[0]
            
            cursor.execute("SELECT SUM(pnl) FROM trades WHERE pnl IS NOT NULL")
            result = cursor.fetchone()[0]
            total_pnl = result if result else 0
        except:
            pass
        
        win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0
        
        conn.close()
        
        return jsonify({
            'total_trades': total_trades,
            'winning_trades': winning_trades,
            'win_rate': f"{win_rate:.1f}%",
            'total_pnl': float(total_pnl)
        })
    except:
        return jsonify({
            'total_trades': 0,
            'winning_trades': 0,
            'win_rate': '0%',
            'total_pnl': 0
        })

@app.route('/api/health')
def health():
    """Health check with data collection status"""
    try:
        conn = sqlite3.connect('trading_bot.db')
        cursor = conn.cursor()
        
        # Check what data we have
        data_status = {}
        
        # Check prices (from account_state)
        try:
            cursor.execute("SELECT COUNT(*) FROM account_state")
            data_status['account_data'] = cursor.fetchone()[0] > 0
        except:
            data_status['account_data'] = False
        
        # Check orderbook
        try:
            cursor.execute("SELECT COUNT(*) FROM orderbook_snapshots")
            data_status['orderbook_data'] = cursor.fetchone()[0] > 0
        except:
            data_status['orderbook_data'] = False
        
        # Check candles
        try:
            cursor.execute("SELECT COUNT(*) FROM ohlcv_data")
            data_status['candle_data'] = cursor.fetchone()[0] > 0
        except:
            data_status['candle_data'] = False
        
        # Check signals
        try:
            cursor.execute("SELECT COUNT(*) FROM signals")
            data_status['signal_data'] = cursor.fetchone()[0] > 0
        except:
            data_status['signal_data'] = False
        
        # Check trades
        try:
            cursor.execute("SELECT COUNT(*) FROM trades")
            data_status['trade_data'] = cursor.fetchone()[0] > 0
        except:
            data_status['trade_data'] = False
        
        conn.close()
        
        return jsonify({
            'status': 'running',
            'timestamp': datetime.now().isoformat(),
            'data_collection': data_status
        })
    except:
        return jsonify({'status': 'error', 'timestamp': datetime.now().isoformat()})

if __name__ == '__main__':
    print("[OK] Dashboard running on http://localhost:5000")
    app.run(debug=False, port=5000, host='0.0.0.0')
