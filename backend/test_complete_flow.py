#!/usr/bin/env python3
"""
Complete flow test: Chat Agent → Strategist Agent → Voice Agent → Analyst Agent
Demonstrates how data flows through the entire restaurant booking system.
"""

import os
import json
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def create_sample_conversation_file():
    """Create a sample conversation file for testing if none exists."""
    sample_conversation = [
        {"role": "assistant", "content": "Hi, is this Gunbae restaurant? I'd like to make a reservation."},
        {"role": "user", "content": "Yes, this is Gunbae. What can I help you with?"},
        {"role": "assistant", "content": "I'd like to book a table for 3 people on January 25th at 6:30 PM. My name is Test User."},
        {"role": "user", "content": "Let me check our availability. Yes, we have a table available for 3 at 6:30 PM on January 25th. I'll book that for you under Test User."},
        {"role": "assistant", "content": "Perfect! It's for our anniversary celebration. Do you have any special arrangements?"},
        {"role": "user", "content": "Congratulations! Yes, we can offer you window seating and a complimentary dessert. Your confirmation number is #12345."},
        {"role": "assistant", "content": "That sounds wonderful! Thank you so much. We're looking forward to it."},
        {"role": "user", "content": "You're welcome! We'll see you on January 25th at 6:30 PM. Have a great day!"}
    ]
    
    with open("conversation_log.json", "w", encoding="utf-8") as f:
        json.dump(sample_conversation, f, indent=2, ensure_ascii=False)
    print("✅ Created sample conversation file for testing")

def test_complete_flow():
    print("🔄 Testing Complete Restaurant Booking Flow")
    print("=" * 60)
    
    # Step 1: Chat Agent (Information Collection)
    print("\n📝 Step 1: Chat Agent - Collecting Reservation Information")
    print("-" * 50)
    
    from book_chat_agent import RestaurantChatAgent, RestaurantReservation
    
    # Create a test reservation (simulating what chat agent would collect)
    test_reservation = RestaurantReservation(
        user_name="Test User",
        phone_number="+1234567890",
        date="2025-01-25",
        time="6:30 PM",
        number_of_people=3,
        special_occasion="anniversary",
        restaurant_name="Gunbae"  # Customer's restaurant preference
    )
    
    print(f"✅ Reservation information collected:")
    print(f"   Name: {test_reservation.user_name}")
    print(f"   Phone: {test_reservation.phone_number}")
    print(f"   Date: {test_reservation.date}")
    print(f"   Time: {test_reservation.time}")
    print(f"   People: {test_reservation.number_of_people}")
    print(f"   Occasion: {test_reservation.special_occasion}")
    
    # Step 2: Strategist Agent (Restaurant Matching & Strategy)
    print("\n🎯 Step 2: Strategist Agent - Finding Restaurant & Creating Strategy")
    print("-" * 50)
    
    from book_strategist_agent import RestaurantStrategistAgent
    
    strategist = RestaurantStrategistAgent()
    
    # Input state for strategist (from chat agent output)
    strategist_input = {
        "reservation_info": test_reservation
    }
    
    # Run strategist agent
    strategist_output = strategist(strategist_input)
    
    print(f"✅ Restaurant found: {strategist_output.get('restaurant_found')}")
    print(f"✅ Restaurant name: {strategist_output.get('reservation_info').restaurant_name}")
    print(f"✅ Restaurant phone: {strategist_output.get('reservation_info').restaurant_phone}")
    print(f"✅ Reservation info updated with restaurant details")
    
    # Step 3: Voice Agent (Call Preparation)
    print("\n📞 Step 3: Voice Agent - Preparing for Restaurant Call")
    print("-" * 50)
    
    from book_voice_agent import RestaurantVoiceAgent
    
    voice_agent = RestaurantVoiceAgent()
    
    # Input state for voice agent (from strategist output)
    voice_input = {
        "reservation_info": strategist_output.get("reservation_info")
    }
    
    # Test voice agent preparation (without making actual call)
    prompt = voice_agent._prepare_call_prompt(
        voice_input["reservation_info"],
        voice_input["reservation_info"].restaurant_name,
        voice_input["reservation_info"].restaurant_phone
    )
    
    initial_text = voice_agent._get_initial_conversation_text(
        voice_input["reservation_info"], 
        voice_input["reservation_info"].restaurant_name
    )
    
    print(f"✅ Call prompt prepared: {prompt[:200]}...")
    print(f"✅ Initial conversation: {initial_text}")
    
    # Step 4: Actually Make the Call
    print("\n📞 Step 4: Making Actual Restaurant Call")
    print("-" * 50)
    
    # Check if voice server is running
    import requests
    try:
        response = requests.get("http://localhost:8000/", timeout=5)
        if response.status_code == 200:
            print("✅ Voice server is running!")
            
            # Make the actual call
            print("🚀 Initiating restaurant call...")
            import asyncio
            call_result = asyncio.run(voice_agent(voice_input))
            
            print(f"✅ Call completed!")
            print(f"   Call status: {call_result.get('call_status')}")
            print(f"   Restaurant: {call_result.get('restaurant_name')}")
            print(f"   Phone: {call_result.get('restaurant_phone')}")
            
            if call_result.get('call_summaries'):
                print(f"   Summary: {call_result['call_summaries'][0][:200]}...")
        else:
            print("❌ Voice server not responding properly")
    except requests.exceptions.RequestException:
        print("❌ Voice server not running!")
        print("   Please start the voice server with:")
        print("   uvicorn book_voice_server:app --host 0.0.0.0 --port 8000")
    
    # Step 5: Test Analyst Agent (Customer Confirmation)
    print("\n📊 Step 5: Testing Analyst Agent (Customer Confirmation)")
    print("-" * 50)
    
    from book_analyst_agent import AnalystAgent
    
    analyst = AnalystAgent()
    
    # Check if conversation file exists, create sample if not
    if not os.path.exists("conversation_log.json"):
        print("📝 No conversation file found. Creating sample conversation for testing...")
        create_sample_conversation_file()
    
    # Test reading conversation from file
    print("📖 Reading conversation from local JSON file...")
    try:
        with open("conversation_log.json", "r", encoding="utf-8") as f:
            conversation = json.load(f)
        print(f"✅ Loaded conversation: {len(conversation)} turns")
        
        # Show first few turns
        print("📋 Sample conversation turns:")
        for i, turn in enumerate(conversation[:3], 1):
            role = "Customer" if turn['role'] == 'assistant' else "Restaurant"
            print(f"   {i}. {role}: {turn['content'][:60]}...")
        if len(conversation) > 3:
            print(f"   ... and {len(conversation) - 3} more turns")
    except Exception as e:
        print(f"❌ Error reading conversation file: {e}")
        return
    
    # Input state for analyst agent (only needs reservation info now)
    analyst_input = {
        "reservation_info": test_reservation
    }
    
    # Run analyst agent
    print("🤖 Running analyst agent to generate customer confirmation...")
    analyst_result = analyst(analyst_input)
    
    print(f"✅ Customer confirmation generated:")
    print(f"   {analyst_result.get('final_recommendation')}")
    print(f"   Conversation turns analyzed: {analyst_result.get('conversation_turns', 0)}")
    
    # Summary
    print("\n🎉 Complete Flow Summary")
    print("=" * 60)
    print("✅ Step 1: Chat Agent collected reservation details")
    print("✅ Step 2: Strategist Agent found restaurant and created strategy")
    print("✅ Step 3: Voice Agent prepared call materials")
    if 'call_result' in locals():
        print("✅ Step 4: Voice Agent made actual restaurant call")
    else:
        print("❌ Step 4: Voice call not made (server not running)")
    print("✅ Step 5: Analyst Agent read conversation from JSON file and provided customer confirmation")
    
    print("\n📋 Complete Data Flow:")
    print("   Chat Agent Output → Strategist Agent Input")
    print("   Strategist Agent Output → Voice Agent Input")
    print("   Voice Agent → Twilio API → Restaurant Call")
    print("   Call Conversation → conversation_log.json")
    print("   conversation_log.json → Analyst Agent → Customer Confirmation")

if __name__ == "__main__":
    test_complete_flow() 