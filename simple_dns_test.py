import socket
print("Testing DNS for api.hyperliquid.xyz...")
try:
    result = socket.gethostbyname('api.hyperliquid.xyz')
    print(f"SUCCESS: {result}")
except Exception as e:
    print(f"FAILED: {e}")

print("\nTesting DNS for google.com...")
try:
    result = socket.gethostbyname('google.com')
    print(f"SUCCESS: {result}")
except Exception as e:
    print(f"FAILED: {e}")
