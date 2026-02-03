#!/usr/bin/env python3
"""Verify which account the api_secret key belongs to"""

import eth_account

# Check if both keys are the same
api_secret = "86f55b0de75d1f9afe7c73546ef0d25ac1c474867a285eacdc6796ed0dfba95e"
account = eth_account.Account.from_key(api_secret)

print(f"Account from config.yaml api_secret:")
print(f"  Address: {account.address}")
print()
print(f"Expected main account:     0x3478a2B34c8207a85FCf8B9C0ECC8BB0E1df06e0")
print(f"Expected signer account:   0x5f9ed4abf10b6bb5cd7b2de920392883f87fe79e")
print()

if account.address.lower() == "0x3478a2b34c8207a85fcf8b9c0ecc8bb0e1df06e0".lower():
    print("✓ This key IS the main account (0x3478...)")
elif account.address.lower() == "0x5f9ed4abf10b6bb5cd7b2de920392883f87fe79e".lower():
    print("✓ This key IS the signer account (0x5f9e...)")
else:
    print("✗ This key is neither account!")
    print(f"   Actual address: {account.address}")
