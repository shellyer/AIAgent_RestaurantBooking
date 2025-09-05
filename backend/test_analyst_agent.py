#!/usr/bin/env python3
"""
Test the analyst agent's ability to read conversation file
"""

import os
import json
from book_analyst_agent import AnalystAgent
from book_chat_agent import RestaurantReservation

def test_analyst_agent():
    print("🧪 Testing Analyst Agent File Reading")
    print("=" * 60)
    
    # Show current working directory
    print(f"Current working directory: {os.getcwd()}")
    
    # Check if conversation file exists
    conversation_file = "conversation_log.json"
    print(f"Looking for: {conversation_file}")
    print(f"Absolute path: {os.path.abspath(conversation_file)}")
    print(f"File exists: {os.path.exists(conversation_file)}")
    
    # Create analyst agent
    agent = AnalystAgent()
    
    # Test reading conversation file
    print("\n--- Testing conversation file reading ---")
    conversation = agent.read_conversation_from_file()
    
    if conversation:
        print(f"✅ Successfully read {len(conversation)} conversation turns")
        print("\nFirst few turns:")
        for i, turn in enumerate(conversation[:3], 1):
            print(f"  {i}. {turn['role']}: {turn['content'][:50]}...")
        if len(conversation) > 3:
            print(f"  ... and {len(conversation) - 3} more turns")
    else:
        print("❌ No conversation data found")
    
    # Test full analyst agent workflow
    print("\n--- Testing full analyst agent workflow ---")
    
    # Create a test reservation
    test_reservation = RestaurantReservation(
        user_name="Test User",
        phone_number="+1234567890",
        date="2025-01-25",
        time="6:30 PM",
        number_of_people=2,
        special_occasion="anniversary",
        restaurant_name="Test Restaurant"
    )
    
    # Test state
    test_state = {
        "reservation_info": test_reservation
    }
    
    print(f"Testing with reservation:")
    print(f"  Name: {test_reservation.user_name}")
    print(f"  Restaurant: {test_reservation.restaurant_name}")
    print(f"  Date: {test_reservation.date}")
    print(f"  Time: {test_reservation.time}")
    print(f"  People: {test_reservation.number_of_people}")
    print(f"  Occasion: {test_reservation.special_occasion}")
    
    # Run analyst agent
    try:
        result = agent(test_state)
        print(f"\n✅ Analyst agent completed successfully!")
        print(f"Final recommendation: {result.get('final_recommendation', 'N/A')}")
        print(f"Analysis completed: {result.get('analysis_completed', False)}")
        print(f"Conversation turns: {result.get('conversation_turns', 0)}")
    except Exception as e:
        print(f"❌ Analyst agent failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_analyst_agent()
