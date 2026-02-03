#!/usr/bin/env python3
"""
Revert multi-sig using direct HTTP API call
Bypass the SDK and call Hyperliquid API directly
"""

import json
import requests
import eth_account
from eth_account.messages import encode_defunct
from hyperliquid.utils import constants

print("=" * 70)
print("RECLAIMING ACCOUNT - DIRECT API METHOD")
print("=" * 70)
print()

# Master account private key
main_private_key = "86f55b0de75d1f9afe7c73546ef0d25ac1c474867a285eacdc6796ed0dfba95e"
main_account = eth_account.Account.from_key(main_private_key)

print(f"Master Account: {main_account.address}")
print()

# Prepare the action
action = {
    "type": "convertToMultiSigUser",
    "user": main_account.address,
    "authorizedUsers": [],
    "threshold": 0
}

print("[*] Preparing revert action...")
print(f"    Type: {action['type']}")
print(f"    User: {action['user']}")
print(f"    Authorized Users: {action['authorizedUsers']}")
print(f"    Threshold: {action['threshold']}")
print()

# Sign the action
print("[*] Signing action with main account...")
action_json = json.dumps(action)
message = encode_defunct(text=action_json)
signed_msg = main_account.sign_message(message)

print(f"    Signature: {signed_msg.signature.hex()[:50]}...")
print()

# Prepare the payload for Hyperliquid API
payload = {
    "action": action,
    "signature": signed_msg.signature.hex(),
    "address": main_account.address
}

print("[*] Sending to Hyperliquid API...")
print()

try:
    # Send to Hyperliquid exchange action endpoint
    response = requests.post(
        "https://api.hyperliquid.xyz/exchange",
        json=payload,
        headers={"Content-Type": "application/json"},
        timeout=10
    )
    
    result = response.json()
    
    print("=" * 70)
    if response.status_code == 200 and result.get("status") == "ok":
        print("✅ SUCCESS - MULTI-SIG REVERTED!")
    else:
        print("⚠️  RESPONSE RECEIVED")
    print("=" * 70)
    print()
    print("Result:")
    print(json.dumps(result, indent=2))
    print()
    
    if result.get("status") == "ok":
        print(f"[✓] Account {main_account.address} is now a normal EOA")
        print(f"[✓] Multi-sig has been removed")
        print(f"[✓] You have full control!")
    else:
        print(f"Status: {result.get('status')}")
        if "err" in result:
            print(f"Error: {result.get('err')}")
        if "response" in result:
            print(f"Response: {result.get('response')}")
    
except Exception as e:
    print("=" * 70)
    print("❌ FAILED")
    print("=" * 70)
    print()
    print(f"Error: {str(e)}")
    print()
    print("Troubleshooting:")
    print("  1. Check internet connectivity")
    print("  2. Verify the private key")
    print("  3. Try again in a moment")
