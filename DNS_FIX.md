# DNS and Network Connectivity Fix

## Problem
The bot was failing with DNS errors when connecting to Hyperliquid:
```
aiodns.error.DNSError: (11, 'Could not contact DNS servers')
ClientConnectorDNSError: Cannot connect to host api.hyperliquid.xyz:443
```

Despite having internet access, the DNS resolution was failing intermittently.

## Root Cause
The issue was likely caused by:
1. **aiodns resolver** - CCXT uses aiodns by default which can be unreliable on some systems
2. **No retry logic** - First connection failure would crash the entire bot
3. **Connection timeouts** - No handling for transient network issues

## Solution Implemented

### 1. Switch DNS Resolver (exchange_wrapper.py)
Changed from aiodns to aiohttp's AsyncResolver (system resolver):
```python
connector = aiohttp.TCPConnector(
    ttl_dns_cache=300,
    use_dns_cache=True,
    resolver=aiohttp.AsyncResolver(),  # System resolver instead of aiodns
)
```

### 2. Add Retry Logic with Exponential Backoff
New method `_fetch_balance_with_retry()` automatically retries 3 times:
- Wait 1 second after first failure
- Wait 2 seconds after second failure  
- Wait 4 seconds after third failure
- Logs each attempt for visibility

Handles both DNS errors and timeout errors:
```python
for attempt in range(3):
    try:
        return await exchange.fetch_balance(params)
    except (OSError, Exception) as e:
        if 'dns' in str(e).lower() or 'timeout' in str(e).lower():
            wait_time = 2 ** attempt  # 1, 2, 4 seconds
            await asyncio.sleep(wait_time)
            continue
```

### 3. Improved CCXT Configuration
- Added DNS cache with 300 second TTL
- Set `use_dns_cache=True` for better performance
- Configure both Hyperliquid and Binance to use the custom connector

## What to Do If DNS Still Fails

1. **Check system DNS servers:**
   ```
   Settings > Network & Internet > WiFi > Advanced options
   ```
   Look for DNS server settings

2. **Try manual DNS configuration:**
   - Use Google DNS: 8.8.8.8, 8.8.4.4
   - Or Cloudflare DNS: 1.1.1.1, 1.0.0.1

3. **Test from command line:**
   ```
   ping api.hyperliquid.xyz
   nslookup api.hyperliquid.xyz
   ```

4. **Check firewall/antivirus:**
   - Some security software blocks crypto exchange domains
   - Try temporarily disabling to test

5. **Try a VPN:**
   - Some ISPs/networks block crypto exchanges
   - Using a VPN can bypass restrictions

## Testing the Fix

Run the bot normally:
```bash
python main.py
```

You should see in logs:
- Hyperliquid exchange initialization
- Automatic retries if first attempt fails  
- Connection success with account balance
- Loading of market symbols

Example successful log:
```
- execution.exchange_wrapper - INFO - Initializing hyperliquid exchange wrapper...
- execution.exchange_wrapper - INFO - hyperliquid connected successfully
- execution.exchange_wrapper - INFO - Account balance: $10,000.00
- execution.exchange_wrapper - INFO - Loaded 150 symbols
```

## Files Modified
1. `trading_bot/execution/exchange_wrapper.py`
   - Added aiohttp import
   - Updated `_init_exchange()` to use custom connector
   - Added `_fetch_balance_with_retry()` method with exponential backoff
   - Updated `initialize()` to use retry method

## Next Steps
1. Run the bot: `python main.py`
2. Monitor logs for connection success
3. If still failing, run the DNS diagnostic: `python diagnose_dns.py`
4. Check system DNS settings if needed
5. Try alternate DNS servers if local DNS is the issue

