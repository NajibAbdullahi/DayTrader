#!/usr/bin/env python3
"""
Check multi-sig configuration status
"""

import requests

# Query the Hyperliquid API for the account's multi-sig status
user_address = "0x3478a2B34c8207a85FCf8B9C0ECC8BB0E1df06e0"

print(f"Checking multi-sig configuration for {user_address}...")
print()

# Check multi-sig signers
response = requests.post(
    "https://api.hyperliquid.xyz/info",
    json={"type": "userToMultiSigSigners", "user": user_address}
)

print(f"[1] Multi-sig Signers Status:")
print(f"    {response.json()}")
print()

# Check authorized users
response2 = requests.post(
    "https://api.hyperliquid.xyz/info",
    json={"type": "userToAuthorizedUsers", "user": user_address}
)

print(f"[2] Authorized Users Status:")
print(f"    {response2.json()}")
