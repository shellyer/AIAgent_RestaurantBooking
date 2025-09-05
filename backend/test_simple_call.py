#!/usr/bin/env python3
"""
Simple test script that mimics the working 1voice_server.py approach.
Tests the basic call functionality without complex dependencies.
"""

import requests
import json
import time

def test_simple_call():
    """Test the simple call endpoint like 1voice_server.py."""
    print("=== Testing Simple Call (like 1voice_server.py) ===")
    
    # Test the basic /call endpoint (same as 1voice_server.py)
    call_data = {
        "to_number": "+10123456789"  # Test number placeholder
    }
    
    try:
        response = requests.post("http://localhost:8000/call", json=call_data)
        if response.status_code == 200:
            result = response.json()
            call_sid = result.get("call_sid")
            print(f"✅ Call initiated successfully!")
            print(f"   Call SID: {call_sid}")
            return call_sid
        else:
            print(f"❌ Call failed with status: {response.status_code}")
            print(f"   Response: {response.text}")
            return None
    except Exception as e:
        print(f"❌ Error making call: {e}")
        return None

def test_server_health():
    """Test if the server is running."""
    print("=== Testing Server Health ===")
    
    try:
        response = requests.get("http://localhost:8000/")
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Server is running: {result}")
            return True
        else:
            print(f"❌ Server responded with status: {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print("❌ Server is not running!")
        print("   Please start it with: uvicorn combined_voice_server:app --host 0.0.0.0 --port 8000")
        return False
    except Exception as e:
        print(f"❌ Error checking server: {e}")
        return False

def main():
    """Main test function."""
    print("🚀 Testing Combined Voice Server (Simple Approach)")
    print("=" * 60)
    
    # Check server health
    if not test_server_health():
        return
    
    # Test simple call (like 1voice_server.py)
    call_sid = test_simple_call()
    
    if call_sid:
        print("\n" + "=" * 60)
        print("✅ Test completed successfully!")
        print(f"📞 Call SID: {call_sid}")
        print("\n📋 Next steps:")
        print("1. Make sure ngrok is running: ngrok http 8000")
        print("2. Update your .env file with the new ngrok URL")
        print("3. Answer the call on your phone (+10123456789)")
        print("4. Test the conversation with the AI")
    else:
        print("\n❌ Test failed. Please check the server logs.")

if __name__ == "__main__":
    main() 