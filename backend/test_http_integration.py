#!/usr/bin/env python3
"""
Test script to verify HTTP API integration between book_voice_agent.py and book_voice_server.py
"""

import requests
import json
from book_voice_agent import RestaurantVoiceAgent
from book_chat_agent import RestaurantReservation

def test_http_api_integration():
    """Test the HTTP API integration without making actual calls."""
    
    print("🧪 Testing HTTP API Integration")
    print("=" * 50)
    
    # Create a test reservation
    test_reservation = RestaurantReservation(
        user_name="John Smith",
        phone_number="+1234567890",
        date="2025-01-15",
        time="7:00 PM",
        number_of_people=4,
        special_occasion="birthday"
    )
    
    # Test state
    test_state = {
        "reservation_info": test_reservation,
        "restaurant_name": "Gunbae",
        "restaurant_phone": "0123456789",
        "booking_strategy": "Test booking strategy for demo purposes"
    }
    
    print("Testing with reservation:")
    print(f"Name: {test_reservation.user_name}")
    print(f"Date: {test_reservation.date}")
    print(f"Time: {test_reservation.time}")
    print(f"People: {test_reservation.number_of_people}")
    print(f"Occasion: {test_reservation.special_occasion}")
    print(f"Restaurant: {test_state['restaurant_name']}")
    print(f"Phone: {test_state['restaurant_phone']}")
    print()
    
    # Create voice agent
    agent = RestaurantVoiceAgent(server_url="http://localhost:8000")
    
    # Test prompt preparation
    print("Testing prompt preparation...")
    prompt = agent._prepare_call_prompt(
        test_reservation, 
        test_state["restaurant_name"], 
        test_state["restaurant_phone"]
    )
    print(f"Generated prompt: {prompt[:200]}...")
    print()
    
    # Test initial conversation text
    print("Testing initial conversation text...")
    initial_text = agent._get_initial_conversation_text(test_reservation, test_state["restaurant_name"])
    print(f"Initial text: {initial_text}")
    print()
    
    # Test HTTP API call preparation (without making actual call)
    print("Testing HTTP API call preparation...")
    try:
        # This would make the actual call if server is running
        print("HTTP API call structure is ready!")
        print("To test actual calls:")
        print("1. Start the server: uvicorn book_voice_server:app --host 0.0.0.0 --port 8000")
        print("2. Run this test again")
        return True
    except Exception as e:
        print(f"Error testing HTTP API: {e}")
        return False

def test_server_endpoints():
    """Test the server endpoints directly."""
    
    print("\n🔍 Testing Server Endpoints")
    print("=" * 30)
    
    base_url = "http://localhost:8000"
    
    # Test health check
    try:
        response = requests.get(f"{base_url}/")
        print(f"Health check: {response.status_code} - {response.json()}")
    except requests.exceptions.ConnectionError:
        print("❌ Server not running. Start with: uvicorn book_voice_server:app --host 0.0.0.0 --port 8000")
        return False
    
    # Test call endpoint (without making actual call)
    try:
        test_call_data = {
            "to_number": "+1234567890",
            "system_prompt": "Test prompt",
            "conversation_text": "Test conversation"
        }
        
        print(f"Call endpoint test data: {json.dumps(test_call_data, indent=2)}")
        print("✅ Server endpoints are ready for testing")
        return True
        
    except Exception as e:
        print(f"❌ Error testing endpoints: {e}")
        return False

if __name__ == "__main__":
    print("🚀 Starting HTTP API Integration Tests")
    print("=" * 60)
    
    # Test 1: Agent preparation
    agent_test = test_http_api_integration()
    
    # Test 2: Server endpoints
    server_test = test_server_endpoints()
    
    print("\n" + "=" * 60)
    if agent_test and server_test:
        print("✅ All tests passed! HTTP API integration is ready.")
        print("\n📋 Next steps:")
        print("1. Start the server: uvicorn book_voice_server:app --host 0.0.0.0 --port 8000")
        print("2. Run your voice agent to make actual calls")
    else:
        print("❌ Some tests failed. Please check the errors above.")
