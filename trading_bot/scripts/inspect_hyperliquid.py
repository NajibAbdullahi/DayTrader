"""
Inspect Hyperliquid SDK `Info` and `Exchange` objects and their available methods.
Run this script to see which native methods are present and to test a small set of safe calls.

Usage:
  python scripts\inspect_hyperliquid.py

It will use environment variables `WALLET_ADDRESS` and `WALLET_SECRET_KEY`.
"""
import os
import json
import inspect
import traceback

from eth_account import Account
from hyperliquid.exchange import Exchange
from hyperliquid.info import Info
from hyperliquid.utils import constants

WALLET_SECRET_KEY = os.getenv('WALLET_SECRET_KEY')
WALLET_ADDRESS = os.getenv('WALLET_ADDRESS')

print('\n--- Hyperliquid SDK Inspect ---\n')
print('WALLET_ADDRESS:', WALLET_ADDRESS)
print('WALLET_SECRET_KEY set:', bool(WALLET_SECRET_KEY))

# Initialize objects
wallet = None
try:
    if WALLET_SECRET_KEY:
        wallet = Account.from_key(WALLET_SECRET_KEY)
        print('Derived wallet.address:', wallet.address)
    else:
        print('No WALLET_SECRET_KEY; Exchange will be initialized with None wallet')
except Exception as e:
    print('Failed to create eth_account wallet:', e)

info = None
exchange = None
try:
    info = Info(constants.MAINNET_API_URL)
    print('\nInfo object created:', type(info))
except Exception as e:
    print('Failed to create Info:', e)

try:
    exchange = Exchange(wallet if wallet is not None else WALLET_ADDRESS, constants.MAINNET_API_URL)
    print('Exchange object created:', type(exchange))
except Exception as e:
    print('Failed to create Exchange:', e)

def list_callables(obj):
    names = [n for n in dir(obj) if not n.startswith('_')]
    callables = {}
    for n in names:
        try:
            attr = getattr(obj, n)
            callables[n] = callable(attr)
        except Exception:
            callables[n] = False
    return callables

if info:
    print('\n--- Info public callables ---')
    ic = list_callables(info)
    for name, iscall in sorted(ic.items()):
        if iscall:
            print('  -', name)

if exchange:
    print('\n--- Exchange public callables ---')
    ec = list_callables(exchange)
    for name, iscall in sorted(ec.items()):
        if iscall:
            print('  -', name)

# Try to call a few safe Info methods if they exist
def safe_call(obj, name, *args, **kwargs):
    if not obj:
        return None
    if not hasattr(obj, name):
        print(f"Info has no method {name}")
        return None
    fn = getattr(obj, name)
    if not callable(fn):
        print(f"{name} is not callable")
        return None
    try:
        print(f"\nCalling {name}(...)")
        res = fn(*args, **kwargs)
        # If res has unwrap/is_ok style, don't unwrap here; just show type and keys
        if hasattr(res, 'is_ok'):
            print(f"  -> returned Result-like object: is_ok={res.is_ok()}")
            try:
                data = res.unwrap()
                print('  -> unwrap() type:', type(data))
                if isinstance(data, dict):
                    print('  -> keys:', list(data.keys())[:10])
            except Exception as e:
                print('  -> unwrap() failed:', e)
        elif isinstance(res, dict):
            print('  -> returned dict keys:', list(res.keys())[:20])
        elif isinstance(res, list):
            print('  -> returned list length:', len(res))
        else:
            print('  -> returned type:', type(res))
        return res
    except Exception as e:
        print('  -> call failed:', e)
        traceback.print_exc()
        return None

# Safe test calls
if info:
    safe_call(info, 'meta')
    safe_call(info, 'user_state', WALLET_ADDRESS)
    safe_call(info, 'all_mids')
    safe_call(info, 'candles_snapshot', 'BTC', '1d')
    safe_call(info, 'candle_snapshot', 'BTC', '1d')
    safe_call(info, 'l2_snapshot', 'BTC')
    safe_call(info, 'l2_book', 'BTC')

print('\n--- Done ---\n')
