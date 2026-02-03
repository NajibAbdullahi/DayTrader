#!/usr/bin/env python3
"""
Multi-sig Revert - Requires both main account and signer approval
This creates a multi-sig transaction that needs to be approved by the authorized signer
"""

import eth_account
from hyperliquid.exchange import Exchange
from hyperliquid.utils import constants

print("=" * 70)
print("MULTI-SIG REVERT - TWO-ACCOUNT APPROVAL REQUIRED")
print("=" * 70)
print()

# Main account (needs to initiate)
main_account_key = "86f55b0de75d1f9afe7c73546ef0d25ac1c474867a285eacdc6796ed0dfba95e"
main_account = eth_account.Account.from_key(main_account_key)

# Authorized signer (needs to approve)
signer_key = "86f55b0de75d1f9afe7c73546ef0d25ac1c474867a285eacdc6796ed0dfba95e"  # Same as main for this account
signer_account = eth_account.Account.from_key(signer_key)

print(f"Main Account:      {main_account.address}")
print(f"Current Signer:    0x5f9ed4abf10b6bb5cd7b2de920392883f87fe79e")
print()
print("⚠️  ISSUE: Your account has multi-sig protection")
print("   Both the main account AND the authorized signer must approve the revert")
print()
print("Current Setup:")
print("  - Main account controls the account")
print("  - Authorized signer (0x5f9e...) can execute transactions")
print("  - To revert: Need approval from BOTH parties")
print()
print("=" * 70)
print()

print("Solution Options:")
print()
print("Option 1: Contact the authorized signer (0x5f9e...)")
print("         Ask them to approve a multi-sig revert transaction")
print()
print("Option 2: Use multi_sig() method to create a proposal")
print("         This would create a transaction needing their signature")
print()
print("Option 3: Keep the current multi-sig setup (secure)")
print("         The signer key still allows full trading capability")
print()

# Attempt to create a multi-sig transaction proposal
try:
    print("[*] Attempting to create multi-sig revert proposal...")
    print()
    
    exchange = Exchange(main_account, constants.MAINNET_API_URL)
    
    # Try to submit as a multi-sig action (proposal that needs approval)
    result = exchange.multi_sig(
        actions=[{
            "type": "convertToMultiSigUser",
            "user": main_account.address,
            "authorizedUsers": [],
            "threshold": 0
        }]
    )
    
    print(f"✅ Multi-sig Proposal Created:")
    print(f"   {result}")
    print()
    print("Next Steps:")
    print("  1. Share this transaction ID with the authorized signer")
    print("  2. They must approve it using their signer key")
    print("  3. Once approved, multi-sig will be reverted")
    
except Exception as e:
    print(f"⚠️  Could not create proposal: {str(e)}")
    print()
    print("Alternative: Direct contact with authorized signer")
    print("  Contact 0x5f9ed4abf10b6bb5cd7b2de920392883f87fe79e")
    print("  Ask them to sign a multi-sig revert transaction")
