"""
Dashboard launcher - Run alongside orchestrator.py
"""
import subprocess
import sys
import os
from pathlib import Path

def install_dashboard_deps():
    """Install Flask dependencies"""
    print("[INFO] Installing Flask dependencies...")
    subprocess.check_call([
        sys.executable, '-m', 'pip', 'install',
        'flask', 'flask-cors'
    ])

if __name__ == '__main__':
    # Check if Flask is installed
    try:
        import flask
        import flask_cors
    except ImportError:
        print("[WARNING] Flask not found, installing...")
        install_dashboard_deps()

    # Import and run dashboard
    from dashboard import app
    
    print("[OK] Starting DayTrader Dashboard...")
    print("[OK] Open browser: http://localhost:5000")
    print("[OK] Dashboard will show live bot data")
    print("[OK] Press CTRL+C to stop")
    
    app.run(debug=False, port=5000, host='0.0.0.0', threaded=True)
