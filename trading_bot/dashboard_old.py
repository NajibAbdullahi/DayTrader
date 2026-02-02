"""
Web Dashboard Server - Flask API for bot monitoring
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
        cursor.execute("SELECT * FROM account_state ORDER BY timestamp DESC LIMIT 1")
        account = cursor.fetchone()
        
        # Get active trades (handle both with and without status column)
        try:
            cursor.execute("SELECT * FROM trades WHERE status = 'OPEN'")
            trades = [dict(row) for row in cursor.fetchall()]
        except sqlite3.OperationalError:
            # Fallback if status column doesn't exist
            cursor.execute("SELECT * FROM trades ORDER BY entry_time DESC LIMIT 20")
            trades = [dict(row) for row in cursor.fetchall()]
        
        # Get latest signals
        try:
            cursor.execute("SELECT * FROM signals ORDER BY timestamp DESC LIMIT 10")
            signals = [dict(row) for row in cursor.fetchall()]
        except sqlite3.OperationalError:
            signals = []
        
        # Get positions
        positions = []
        if account:
            try:
                cursor.execute("SELECT * FROM positions WHERE timestamp = ? ORDER BY coin", (account['timestamp'],))
                positions = [dict(row) for row in cursor.fetchall()]
            except sqlite3.OperationalError:
                pass
        
        conn.close()
        return account, trades, signals, positions
    except Exception as e:
        print(f"[ERROR] DB fetch: {e}")
        import traceback
        traceback.print_exc()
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
        return jsonify({'error': 'No account data'}), 404
    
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
        
        # Total trades
        try:
            cursor.execute("SELECT COUNT(*) FROM trades")
            total_trades = cursor.fetchone()[0]
        except:
            total_trades = 0
        
        # Win rate
        try:
            cursor.execute("SELECT COUNT(*) FROM trades WHERE pnl > 0")
            winning_trades = cursor.fetchone()[0]
        except:
            winning_trades = 0
        
        # Total P&L
        try:
            cursor.execute("SELECT SUM(pnl) FROM trades WHERE pnl IS NOT NULL")
            total_pnl = cursor.fetchone()[0] or 0
        except:
            total_pnl = 0
        
        # Win rate
        win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0
        
        conn.close()
        
        return jsonify({
            'total_trades': total_trades,
            'winning_trades': winning_trades,
            'win_rate': f"{win_rate:.1f}%",
            'total_pnl': total_pnl
        })
    except Exception as e:
        print(f"[ERROR] Stats fetch: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'total_trades': 0,
            'winning_trades': 0,
            'win_rate': '0%',
            'total_pnl': 0,
            'error': str(e)
        }), 500

@app.route('/api/health')
def health():
    """Health check"""
    return jsonify({'status': 'running', 'timestamp': datetime.now().isoformat()})

if __name__ == '__main__':
    print("[OK] Dashboard running on http://localhost:5000")
    app.run(debug=False, port=5000, host='0.0.0.0')
