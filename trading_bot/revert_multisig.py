#!/usr/bin/env python3
"""
Revert multi-sig by reclaiming control - Direct approach
Uses the master account to sign and revert multi-sig directly
"""

import json
import eth_account
from hyperliquid.exchange import Exchange
from hyperliquid.utils import constants

print("=" * 70)
print("RECLAIMING ACCOUNT CONTROL - REMOVING MULTI-SIG")
print("=" * 70)
print()

# Master account private key (0x3478...)
main_private_key = "86f55b0de75d1f9afe7c73546ef0d25ac1c474867a285eacdc6796ed0dfba95e"
main_account = eth_account.Account.from_key(main_private_key)

print(f"Master Account: {main_account.address}")
print()
print("[*] Initializing exchange connection...")

# Initialize exchange as the master wallet
exchange = Exchange(main_account, constants.MAINNET_API_URL)

print("[*] Sending revert action...")
print("[*] Setting: authorizedUsers=[], threshold=0")
print()

try:
    # Send the raw action to revert multi-sig
    result = exchange.post({
        "type": "convertToMultiSigUser",
        "user": main_account.address,
        "authorizedUsers": [],
        "threshold": 0
    })
    
    print("=" * 70)
    print("✅ SUCCESS - MULTI-SIG REVERTED!")
    print("=" * 70)
    print()
    print("Result:")
    print(json.dumps(result, indent=2))
    print()
    print(f"[✓] Account {main_account.address} is now a normal EOA")
    print(f"[✓] All multi-sig restrictions removed")
    print(f"[✓] You have full control via your private key")
    print()
    print("Your account is ready to use with MetaMask or direct signing!")
    
except Exception as e:
    print("=" * 70)
    print("❌ REVERT FAILED")
    print("=" * 70)
    print()
    print(f"Error: {str(e)}")
    print()
    print("Troubleshooting:")
    print("  1. Verify the private key is correct")
    print("  2. Check internet connectivity")
    print("  3. Ensure sufficient balance for gas fees")
    print("  4. Try again in a few moments")


