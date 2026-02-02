#!/usr/bin/env python3
"""
Environment Setup Assistant for Trading Bot

This script helps users set up their environment for running the trading bot.
"""

import os
import sys
import subprocess
import platform
from pathlib import Path


def print_header(text: str):
    """Print section header"""
    print("\n" + "="*60)
    print(f"  {text}")
    print("="*60)


def print_success(text: str):
    """Print success message"""
    print(f"✓ {text}")


def print_error(text: str):
    """Print error message"""
    print(f"✗ {text}")


def print_info(text: str):
    """Print info message"""
    print(f"ℹ {text}")


def print_warning(text: str):
    """Print warning message"""
    print(f"⚠ {text}")


def check_python_version() -> bool:
    """Check Python version is 3.8+"""
    print_header("Python Version Check")
    
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print_error(f"Python 3.8+ required (you have {version.major}.{version.minor})")
        return False
    
    print_success(f"Python {version.major}.{version.minor}.{version.micro}")
    return True


def check_virtual_environment() -> bool:
    """Check if in virtual environment"""
    print_header("Virtual Environment Check")
    
    in_venv = hasattr(sys, 'real_prefix') or (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix)
    
    if in_venv:
        print_success("Running in virtual environment")
        return True
    else:
        print_warning("Not in virtual environment")
        print_info("Recommended: Create one with 'python -m venv venv'")
        return False


def check_pip() -> bool:
    """Check pip is installed"""
    print_header("Pip Check")
    
    try:
        subprocess.run([sys.executable, "-m", "pip", "--version"], 
                      capture_output=True, check=True)
        print_success("pip is installed")
        return True
    except Exception as e:
        print_error(f"pip check failed: {e}")
        return False


def check_git() -> bool:
    """Check if git is available"""
    print_header("Git Check (Optional)")
    
    try:
        subprocess.run(["git", "--version"], 
                      capture_output=True, check=True)
        print_success("git is available")
        return True
    except:
        print_warning("git not found (optional for credentials management)")
        return False


def install_dependencies() -> bool:
    """Install Python dependencies"""
    print_header("Installing Dependencies")
    
    requirements_path = Path(__file__).parent / "requirements.txt"
    
    if not requirements_path.exists():
        print_error(f"requirements.txt not found at {requirements_path}")
        return False
    
    print_info("Installing packages from requirements.txt...")
    
    try:
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-r", str(requirements_path)],
            check=True
        )
        print_success("Dependencies installed")
        return True
    except subprocess.CalledProcessError as e:
        print_error(f"Installation failed: {e}")
        return False
    except Exception as e:
        print_error(f"Unexpected error: {e}")
        return False


def create_logs_directory() -> bool:
    """Create logs directory if needed"""
    print_header("Setting Up Directories")
    
    logs_dir = Path(__file__).parent / "logs"
    
    try:
        logs_dir.mkdir(exist_ok=True)
        print_success(f"Logs directory ready: {logs_dir}")
        return True
    except Exception as e:
        print_error(f"Failed to create logs directory: {e}")
        return False


def check_configuration() -> bool:
    """Check configuration file"""
    print_header("Configuration Check")
    
    config_path = Path(__file__).parent / "config.yaml"
    
    if not config_path.exists():
        print_error(f"config.yaml not found at {config_path}")
        return False
    
    print_success("config.yaml found")
    print_info("You still need to add your API credentials in config.yaml")
    print_info("Edit the file and set:")
    print_info("  exchanges.hyperliquid.api_key")
    print_info("  exchanges.hyperliquid.api_secret")
    
    return True


def verify_modules() -> bool:
    """Verify key modules can be imported"""
    print_header("Module Import Check")
    
    modules = [
        ('ccxt', 'CCXT'),
        ('numpy', 'NumPy'),
        ('pandas', 'Pandas'),
        ('yaml', 'PyYAML'),
        ('aiohttp', 'aiohttp'),
    ]
    
    all_ok = True
    for module_name, display_name in modules:
        try:
            __import__(module_name)
            print_success(f"{display_name} available")
        except ImportError:
            print_error(f"{display_name} not found - try running pip install again")
            all_ok = False
    
    return all_ok


def print_next_steps():
    """Print next steps for user"""
    print_header("Next Steps")
    
    print("""
1. CONFIGURE YOUR CREDENTIALS
   ├─ Edit config.yaml
   ├─ Set your Hyperliquid API key and secret
   └─ Or use environment variables (recommended)

2. VERIFY SETUP
   └─ Run: python setup.py

3. RUN TESTS
   └─ Run: python test.py

4. START WITH TESTNET
   ├─ Edit config.yaml
   ├─ Set: exchanges.hyperliquid.testnet = true
   └─ Run: python main.py

5. MONITOR LOGS
   └─ In another terminal: tail -f logs/trading_bot.log

6. MOVE TO MAINNET (AFTER 24-48 HOURS OF TESTING)
   ├─ Edit config.yaml
   ├─ Set: exchanges.hyperliquid.testnet = false
   ├─ Set: trading.position_sizing.risk_per_trade = 0.001 (0.1%)
   └─ Run: python main.py

DOCUMENTATION:
├─ QUICK_REFERENCE.md - Quick lookup guide
├─ QUICKSTART.md - 5-minute getting started
├─ DEPLOYMENT_GUIDE.md - Production deployment
└─ README.md - Full architecture overview

SUPPORT:
└─ Check logs/trading_bot.log for any errors
""")


def main():
    """Main setup flow"""
    print("\n" + "#"*60)
    print("# TRADING BOT ENVIRONMENT SETUP")
    print("#"*60)
    
    checks = [
        ("Python Version", check_python_version),
        ("Virtual Environment", check_virtual_environment),
        ("Pip Installation", check_pip),
        ("Git (Optional)", check_git),
        ("Install Dependencies", install_dependencies),
        ("Logs Directory", create_logs_directory),
        ("Configuration File", check_configuration),
        ("Module Imports", verify_modules),
    ]
    
    passed = 0
    failed = 0
    
    for check_name, check_func in checks:
        try:
            if check_func():
                passed += 1
            else:
                failed += 1
        except Exception as e:
            print_error(f"Unexpected error in {check_name}: {e}")
            failed += 1
    
    # Print summary
    print_header("Setup Summary")
    print(f"✓ Passed: {passed}/{len(checks)}")
    if failed > 0:
        print(f"✗ Failed: {failed}/{len(checks)}")
    
    if failed == 0:
        print_success("All checks passed!")
        print_next_steps()
        return 0
    else:
        print_error("Some checks failed. Please fix the issues above.")
        return 1


if __name__ == "__main__":
    try:
        exit_code = main()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n\nSetup cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ Unexpected error: {e}")
        sys.exit(1)
