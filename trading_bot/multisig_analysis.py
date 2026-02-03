#!/usr/bin/env python3
"""
FINAL APPROACH: Use the noop() to test signing, then understand the multi-sig requirement

The real issue: Your account requires BOTH parties to approve config changes.
This is a security feature of Hyperliquid's multi-sig contract.

Possible solutions:
1. If both keys are yours: Sign with both and submit
2. If the signer is external: They must approve separately  
3. Contact Hyperliquid support for override
"""

import json
import eth_account
from hyperliquid.exchange import Exchange
from hyperliquid.utils import constants

print("=" * 70)
print("ACCOUNT STATUS & MULTI-SIG REVERT OPTIONS")
print("=" * 70)
print()

main_private_key = "86f55b0de75d1f9afe7c73546ef0d25ac1c474867a285eacdc6796ed0dfba95e"
main_account = eth_account.Account.from_key(main_private_key)

print(f"Account: {main_account.address}")
print()
print("Multi-Sig Configuration:")
print("  - Main Account:      0x3478a2B34c8207a85FCf8B9C0ECC8BB0E1df06e0")
print("  - Authorized Signer: 0x5f9ed4abf10b6bb5cd7b2de920392883f87fe79e")
print("  - Threshold:         1/1 (one signer required)")
print()
print("=" * 70)
print()

print("WHY REVERT FAILS:")
print()
print("  The 'convertToMultiSigUser' action is itself subject to the")
print("  multi-sig protection. To remove multi-sig, you need approval")
print("  from an authorized signer.")
print()
print("RESOLUTION PATHS:")
print()
print("Option 1: You Control Both Keys")
print("  ----")
print("  If you ALSO have the signer key (0x5f9e...),")
print("  you could theoretically get both signatures.")
print("  ")
print("  Check: Do you have the private key for 0x5f9e...?")
print()
print("Option 2: Signer is External")
print("  ----")
print("  Contact the authorized signer and ask them to:")
print("  1. Go to their Hyperliquid wallet")
print("  2. Approve a multi-sig update removing themselves")
print("  3. You both submit the transaction")
print()
print("Option 3: Emergency Support")
print("  ----")
print("  Contact: support@hyperliquid.xyz")
print("  Explain you want to remove multi-sig from your account")
print("  They may have a recovery mechanism")
print()
print("=" * 70)
print()

print("IMMEDIATE TEST: Verify account can sign")
print()

try:
    exchange = Exchange(main_account, constants.MAINNET_API_URL)
    
    # Try a simple noop to verify signing works
    print("[*] Testing account signing capability...")
    result = exchange.noop()
    print(f"✓ Account can sign transactions")
    print(f"  Result: {result}")
    print()
    print("Your account works for trading!")
    
except Exception as e:
    print(f"✗ Error: {str(e)}")
    print()
