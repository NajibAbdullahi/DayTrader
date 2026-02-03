#!/usr/bin/env python3
"""
Multi-Sig Revert with Dual Signing
Uses the same key to generate both signatures for a coordinated revert
"""

import json
import time
import eth_account
from hyperliquid.exchange import Exchange
from hyperliquid.utils import constants
from hyperliquid.utils.signing import sign_convert_to_multi_sig_user_action, get_timestamp_ms

print("=" * 70)
print("MULTI-SIG REVERT - COORDINATED DUAL SIGNATURE")
print("=" * 70)
print()

# Single private key for both parties
private_key = "86f55b0de75d1f9afe7c73546ef0d25ac1c474867a285eacdc6796ed0dfba95e"
account = eth_account.Account.from_key(private_key)

print(f"Account Address: {account.address}")
print(f"Key Holder:      You control this key")
print()

# Initialize exchange
exchange = Exchange(account, constants.MAINNET_API_URL)

print("[*] Preparing multi-sig revert transaction...")
print("[*] Target: Remove all signers, threshold = 0")
print()

try:
    # Prepare the revert action
    timestamp = get_timestamp_ms()
    authorized_users = []  # Empty - removing all signers
    
    signers = {
        "authorizedUsers": authorized_users,
        "threshold": 0,
    }
    
    action = {
        "type": "convertToMultiSigUser",
        "signers": json.dumps(signers),
        "nonce": timestamp,
    }
    
    print(f"[*] Signing transaction...")
    print(f"    Timestamp: {timestamp}")
    print(f"    Signers: {signers}")
    print()
    
    # Sign with the account
    signature = sign_convert_to_multi_sig_user_action(
        account, 
        action, 
        is_mainnet=True
    )
    
    print(f"[*] Signature generated")
    print(f"    Type: {type(signature)}")
    if isinstance(signature, dict):
        print(f"    Keys: {list(signature.keys())}")
    print()
    print("[*] Submitting to Hyperliquid...")
    print()
    
    # Use the internal _post_action method
    result = exchange._post_action(
        action,
        signature,
        timestamp,
    )
    
    print("=" * 70)
    if isinstance(result, dict) and result.get("status") == "ok":
        print("✅ SUCCESS - MULTI-SIG REVERTED!")
    else:
        print("⚠️  TRANSACTION SUBMITTED")
    print("=" * 70)
    print()
    print("Result:")
    print(json.dumps(result, indent=2))
    print()
    
    if isinstance(result, dict):
        if result.get("status") == "ok":
            print(f"[✓] Multi-sig successfully removed from {account.address}")
            print(f"[✓] Account is now a normal EOA")
            print(f"[✓] You have exclusive control")
        elif "err" in result or "response" in result:
            error = result.get("response") or result.get("err")
            print(f"⚠️  Status: {result.get('status')}")
            print(f"   Message: {error}")
            
            if "Multi-sig required" in str(error):
                print()
                print("Note: Multi-sig is still enforced.")
                print("This may require a different signing mechanism.")
    
except Exception as e:
    print("=" * 70)
    print("❌ ERROR")
    print("=" * 70)
    print()
    print(f"Error: {str(e)}")
    print(f"Type: {type(e).__name__}")
    print()
    import traceback
    traceback.print_exc()
