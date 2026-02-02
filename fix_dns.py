#!/usr/bin/env python3
"""Fix DNS resolution by configuring alternative DNS servers."""

import asyncio
import sys

async def fix_dns():
    """Test and configure DNS resolution."""
    
    print("=" * 70)
    print("DNS RESOLUTION FIX")
    print("=" * 70)
    
    # Check current DNS resolution
    print("\n1. Testing current DNS resolution...")
    import socket
    try:
        ip = socket.gethostbyname('api.hyperliquid.xyz')
        print(f"   ✓ api.hyperliquid.xyz resolves to: {ip}")
        print("   DNS is working! The issue may be elsewhere.")
        return True
    except socket.gaierror as e:
        print(f"   ✗ DNS resolution failed: {e}")
    
    # Try using aiohttp with a custom resolver
    print("\n2. Testing async DNS resolution with alternative settings...")
    try:
        import aiohttp
        import socket
        
        # Create a custom connector with different settings
        connector = aiohttp.TCPConnector(
            ttl_dns_cache=300,
            use_dns_cache=True,
            resolver=aiohttp.AsyncResolver(),  # Use system resolver instead of aiodns
        )
        
        async with aiohttp.ClientSession(connector=connector) as session:
            try:
                async with session.get('https://api.hyperliquid.xyz/info', timeout=aiohttp.ClientTimeout(total=10)) as resp:
                    print(f"   ✓ Successfully connected to Hyperliquid API!")
                    print(f"   Status: {resp.status}")
                    return True
            except aiohttp.ClientConnectorError as e:
                print(f"   ✗ Connection error: {e}")
            except asyncio.TimeoutError:
                print(f"   ✗ Connection timeout")
            except Exception as e:
                print(f"   ✗ Error: {type(e).__name__}: {e}")
    except Exception as e:
        print(f"   ✗ Could not test: {e}")
    
    print("\n3. RECOMMENDED FIXES:")
    print("-" * 70)
    print("""
If DNS resolution is failing:

1. Check your system DNS servers:
   - Go to Settings > Network & Internet > WiFi > Advanced options
   - Look for DNS server settings
   
2. Try manually setting DNS servers:
   - Use Google DNS: 8.8.8.8, 8.8.4.4
   - Or Cloudflare DNS: 1.1.1.1, 1.0.0.1
   
3. Test with command line:
   - ping api.hyperliquid.xyz
   - nslookup api.hyperliquid.xyz
   
4. Check firewall/antivirus:
   - Some firewalls block crypto exchange domains
   - Try temporarily disabling firewall to test
   
5. Try a VPN:
   - Some ISPs or networks may block crypto exchanges
   - Using a VPN can bypass these restrictions
    """)
    
    return False

if __name__ == "__main__":
    import logging
    logging.disable(logging.CRITICAL)
    
    success = asyncio.run(fix_dns())
    sys.exit(0 if success else 1)
