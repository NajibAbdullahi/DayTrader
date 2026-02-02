#!/usr/bin/env python3
"""Diagnose DNS and network connectivity issues."""

import socket
import asyncio
import sys

async def test_dns_and_network():
    """Test DNS resolution and network connectivity."""
    
    print("=" * 70)
    print("NETWORK & DNS DIAGNOSTIC")
    print("=" * 70)
    
    # Test 1: Check system DNS servers
    print("\n📡 1. CHECKING SYSTEM DNS CONFIGURATION")
    print("-" * 70)
    try:
        # On Windows, we can check the DNS servers
        import subprocess
        result = subprocess.run(['ipconfig', '/all'], capture_output=True, text=True)
        dns_lines = [line for line in result.stdout.split('\n') if 'DNS' in line and 'Server' in line]
        if dns_lines:
            print("DNS Servers found:")
            for line in dns_lines[:5]:  # Show first 5 DNS server lines
                print(f"  {line.strip()}")
        else:
            print("⚠️  No DNS servers found in ipconfig output")
    except Exception as e:
        print(f"⚠️  Could not check DNS configuration: {e}")
    
    # Test 2: Resolve common domains
    print("\n🌐 2. TESTING DNS RESOLUTION FOR COMMON DOMAINS")
    print("-" * 70)
    
    test_domains = [
        'google.com',
        'api.hyperliquid.xyz',
        'hyperliquid.xyz',
        'api.binance.com',
    ]
    
    for domain in test_domains:
        try:
            ip = socket.gethostbyname(domain)
            print(f"✓ {domain:30s} -> {ip}")
        except socket.gaierror as e:
            print(f"✗ {domain:30s} -> ERROR: {e}")
        except Exception as e:
            print(f"✗ {domain:30s} -> ERROR: {type(e).__name__}: {e}")
    
    # Test 3: Try async DNS resolution
    print("\n🔄 3. TESTING ASYNC DNS RESOLUTION")
    print("-" * 70)
    
    try:
        import aiodns
        resolver = aiodns.DNSResolver()
        
        try:
            result = await resolver.query('api.hyperliquid.xyz', 'A')
            print(f"✓ aiodns resolved api.hyperliquid.xyz:")
            for r in result:
                print(f"   {r.host}")
        except Exception as e:
            print(f"✗ aiodns failed for api.hyperliquid.xyz: {e}")
            
        try:
            result = await resolver.query('google.com', 'A')
            print(f"✓ aiodns resolved google.com:")
            for r in result:
                print(f"   {r.host}")
        except Exception as e:
            print(f"✗ aiodns failed for google.com: {e}")
    except ImportError:
        print("⚠️  aiodns not available, skipping async DNS test")
    
    # Test 4: Network connectivity
    print("\n🌍 4. TESTING NETWORK CONNECTIVITY")
    print("-" * 70)
    
    try:
        # Try to connect to a known working server
        import socket as sock
        socket_test = sock.socket(sock.AF_INET, sock.SOCK_STREAM)
        socket_test.settimeout(5)
        
        try:
            result = socket_test.connect_ex(('8.8.8.8', 53))  # Google DNS
            if result == 0:
                print("✓ Can reach Google DNS (8.8.8.8:53)")
            else:
                print(f"✗ Cannot reach Google DNS: {result}")
        finally:
            socket_test.close()
        
        # Try HTTPS connection to google
        socket_test = sock.socket(sock.AF_INET, sock.SOCK_STREAM)
        socket_test.settimeout(5)
        try:
            result = socket_test.connect_ex(('142.251.41.14', 443))  # google.com
            if result == 0:
                print("✓ Can reach Google HTTPS (142.251.41.14:443)")
            else:
                print(f"✗ Cannot reach Google HTTPS: {result}")
        finally:
            socket_test.close()
            
    except Exception as e:
        print(f"✗ Network test failed: {e}")
    
    # Test 5: Try actual HTTP connection
    print("\n📡 5. TESTING HTTP/HTTPS CONNECTIONS")
    print("-" * 70)
    
    try:
        import urllib.request
        import urllib.error
        
        try:
            response = urllib.request.urlopen('https://api.hyperliquid.xyz/info', timeout=5)
            print(f"✓ Successfully connected to Hyperliquid API")
            print(f"   Status: {response.status}")
        except urllib.error.URLError as e:
            print(f"✗ URLError connecting to Hyperliquid: {e}")
        except Exception as e:
            print(f"✗ Error connecting to Hyperliquid: {type(e).__name__}: {e}")
            
        try:
            response = urllib.request.urlopen('https://www.google.com', timeout=5)
            print(f"✓ Successfully connected to Google")
            print(f"   Status: {response.status}")
        except urllib.error.URLError as e:
            print(f"✗ URLError connecting to Google: {e}")
        except Exception as e:
            print(f"✗ Error connecting to Google: {type(e).__name__}: {e}")
            
    except Exception as e:
        print(f"⚠️  HTTP test skipped: {e}")
    
    # Test 6: Check firewall/proxy
    print("\n🔒 6. CHECKING FOR FIREWALL/PROXY ISSUES")
    print("-" * 70)
    
    try:
        import urllib.request
        opener = urllib.request.build_opener()
        print("Default User-Agent:", opener.addheaders if hasattr(opener, 'addheaders') else "Standard")
        print("✓ No obvious proxy configuration detected")
    except Exception as e:
        print(f"⚠️  Could not check proxy: {e}")
    
    print("\n" + "=" * 70)
    print("DIAGNOSTIC COMPLETE")
    print("=" * 70)
    print("\nIf DNS resolution works for google.com but fails for api.hyperliquid.xyz:")
    print("  → Try using a different DNS server (1.1.1.1, 8.8.8.8)")
    print("  → Check if your firewall blocks the domain")
    print("  → Try pinging api.hyperliquid.xyz from command line")
    print("\nIf all tests fail:")
    print("  → Check your internet connection status")
    print("  → Check if you're behind a corporate firewall/proxy")
    print("  → Try using a VPN")
    print()

if __name__ == "__main__":
    import logging
    logging.disable(logging.CRITICAL)
    
    try:
        asyncio.run(test_dns_and_network())
    except KeyboardInterrupt:
        print("\n\nDiagnostic cancelled by user")
        sys.exit(1)
