#!/usr/bin/env python3
"""
Test tool calling specifically
"""

from book_chat_agent import RestaurantChatAgent, HumanMessage, AIMessage

def test_tool_calling():
    print("🧪 Testing Tool Calling")
    print("=" * 50)
    
    # Create chat agent
    agent = RestaurantChatAgent("test_user")
    
    # Test with complete information in one message
    complete_message = HumanMessage(content="My name is Test User, phone number +15551234567, I want to book at Gunbae for 4 people on October 3rd, 2025 at 7pm for a birthday celebration")
    
    state = {"messages": [complete_message]}
    
    print("Testing with complete information:")
    print(f"Message: {complete_message.content}")
    print()
    
    # Process with agent
    result = agent(state, {})
    
    print("Result:")
    print(f"Response type: {type(result.get('messages'))}")
    print(f"Has tool calls: {hasattr(result.get('messages'), 'tool_calls')}")
    if hasattr(result.get('messages'), 'tool_calls'):
        print(f"Tool calls: {result.get('messages').tool_calls}")
    print(f"Reservation info: {result.get('reservation_info')}")
    
    # Check if tool was called
    if result.get('reservation_info'):
        print("✅ Tool was called successfully!")
    else:
        print("❌ Tool was not called")

if __name__ == "__main__":
    test_tool_calling()
