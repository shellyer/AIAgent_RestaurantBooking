#!/usr/bin/env python3
"""
Test script for simple in-memory storage.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from simple_storage import (
    save_state, load_state, update_data, update_status, 
    AppStatus, add_message, get_messages, set_reservation_info,
    get_state_summary, reset_all
)

def test_simple_storage():
    """Test the simple storage functionality."""
    print("🧪 Testing Simple In-Memory Storage")
    print("=" * 50)
    
    # Reset storage
    reset_all()
    
    # Test 1: Basic state operations
    print("\n1. Testing basic state operations...")
    user_id = "test_user_123"
    
    # Save initial state
    initial_state = {
        "status": AppStatus.INFO_COLLECTION.value,
        "messages": [{"role": "user", "content": "Hello, I want to make a reservation"}]
    }
    save_state(user_id, initial_state)
    print("✅ Initial state saved")
    
    # Load and verify
    loaded_state = load_state(user_id)
    if loaded_state.get("status") == AppStatus.INFO_COLLECTION.value:
        print("✅ State loaded correctly")
    else:
        print("❌ State loading failed")
        return False
    
    # Test 2: Message appending
    print("\n2. Testing message appending...")
    new_message = {"role": "assistant", "content": "I can help you with your reservation!"}
    add_message(user_id, new_message)
    
    messages = get_messages(user_id)
    if len(messages) == 2:
        print("✅ Message appended successfully")
        print(f"   Messages: {len(messages)} total")
    else:
        print("❌ Message appending failed")
        return False
    
    # Test 3: Firebase-compatible functions
    print("\n3. Testing Firebase-compatible functions...")
    
    # Test update_data
    update_data(user_id, {"status": AppStatus.STRATEGIZING.value})
    current_state = load_state(user_id)
    if current_state.get("status") == AppStatus.STRATEGIZING.value:
        print("✅ update_data() works")
    else:
        print("❌ update_data() failed")
        return False
    
    # Test update_status
    update_status(user_id, AppStatus.COMPLETED)
    current_state = load_state(user_id)
    if current_state.get("status") == AppStatus.COMPLETED.value:
        print("✅ update_status() works")
    else:
        print("❌ update_status() failed")
        return False
    
    # Test 4: Reservation info
    print("\n4. Testing reservation info...")
    reservation_info = {
        "user_name": "John Doe",
        "phone_number": "+1234567890",
        "date": "2025-01-15",
        "time": "7:00 PM",
        "number_of_people": 4,
        "special_occasion": "birthday"
    }
    set_reservation_info(user_id, reservation_info)
    
    current_state = load_state(user_id)
    if current_state.get("reservation_info"):
        print("✅ Reservation info saved")
        print(f"   Name: {current_state['reservation_info']['user_name']}")
        print(f"   People: {current_state['reservation_info']['number_of_people']}")
    else:
        print("❌ Reservation info failed")
        return False
    
    # Test 5: Multiple messages
    print("\n5. Testing multiple message updates...")
    more_messages = [
        {"role": "user", "content": "Can I get a table by the window?"},
        {"role": "assistant", "content": "I'll check availability for window seating."}
    ]
    update_data(user_id, {"messages": more_messages})
    
    final_messages = get_messages(user_id)
    if len(final_messages) == 4:
        print("✅ Multiple messages appended correctly")
        print(f"   Total messages: {len(final_messages)}")
    else:
        print("❌ Multiple message appending failed")
        return False
    
    # Test 6: State summary
    print("\n6. Testing state summary...")
    summary = get_state_summary()
    if user_id in summary:
        user_summary = summary[user_id]
        print("✅ State summary generated")
        print(f"   Status: {user_summary['status']}")
        print(f"   Messages: {user_summary['message_count']}")
        print(f"   Has reservation: {user_summary['has_reservation']}")
    else:
        print("❌ State summary failed")
        return False
    
    # Test 7: Multiple users
    print("\n7. Testing multiple users...")
    user_id_2 = "test_user_456"
    save_state(user_id_2, {"status": AppStatus.INFO_COLLECTION.value})
    
    summary = get_state_summary()
    if len(summary) == 2:
        print("✅ Multiple users supported")
    else:
        print("❌ Multiple users failed")
        return False
    
    print("\n🎉 All simple storage tests passed!")
    return True

def test_book_chat_agent_compatibility():
    """Test that the storage works with book_chat_agent.py patterns."""
    print("\n🧪 Testing Book Chat Agent Compatibility")
    print("=" * 50)
    
    reset_all()
    
    try:
        # Simulate book_chat_agent.py usage patterns
        user_id = "chat_agent_test"
        
        # Pattern 1: Update messages (like book_chat_agent.py does)
        message_list = [{"role": "user", "content": "I want to book a table"}]
        response_message = {"role": "assistant", "content": "I can help you with that!"}
        
        update_data(user_id, {"messages": message_list + [response_message]})
        print("✅ Message update pattern works")
        
        # Pattern 2: Update status
        update_status(user_id, AppStatus.COMPLETED)
        print("✅ Status update pattern works")
        
        # Pattern 3: Update reservation info
        reservation_data = {
            "user_name": "Test User",
            "phone_number": "+1987654321",
            "date": "2025-02-20",
            "time": "6:30 PM",
            "number_of_people": 2,
            "special_occasion": "anniversary"
        }
        update_data(user_id, {"reservationInfo": reservation_data})
        print("✅ Reservation info pattern works")
        
        # Verify final state
        final_state = load_state(user_id)
        if (final_state.get("messages") and 
            final_state.get("status") == AppStatus.COMPLETED.value and
            final_state.get("reservationInfo")):
            print("✅ All book_chat_agent patterns work correctly")
            return True
        else:
            print("❌ Some patterns failed")
            return False
            
    except Exception as e:
        print(f"❌ Compatibility test failed: {e}")
        return False

if __name__ == "__main__":
    print("🚀 Simple Storage Test Suite")
    print("=" * 60)
    
    # Test basic functionality
    basic_ok = test_simple_storage()
    
    if basic_ok:
        # Test compatibility
        compatibility_ok = test_book_chat_agent_compatibility()
        
        if compatibility_ok:
            print("\n🎉 All tests passed! Simple storage is ready to use.")
            print("\n📝 Benefits of simple storage:")
            print("   ✅ No external dependencies")
            print("   ✅ Super fast (in-memory)")
            print("   ✅ Easy to debug")
            print("   ✅ Perfect for testing")
            print("   ✅ Firebase-compatible API")
        else:
            print("\n⚠️  Basic functionality works but compatibility needs attention.")
    else:
        print("\n❌ Simple storage setup needs to be completed.") 