import os
from typing import Dict, List, Optional, TypedDict
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from book_chat_agent import RestaurantChatAgent, RestaurantReservation
from book_strategist_agent import RestaurantStrategistAgent
from book_voice_agent import RestaurantVoiceAgent
from book_analyst_agent import AnalystAgent
from config import Config

# Define the state model for the booking workflow
class BookingState(TypedDict):
    """State model for the restaurant booking workflow."""
    messages: List
    reservation_info: Optional[RestaurantReservation]
    restaurant_found: bool
    call_transcripts: List[str]
    call_summaries: List[str]
    call_status: Optional[str]
    final_recommendation: Optional[str]
    analysis_completed: bool
    status: str
    error: Optional[str]

class BookAgentGraph:
    """
    LangGraph-based workflow for restaurant booking using multiple agents.
    
    This orchestrates the flow:
    1. Chat Agent - Collects reservation information
    2. Strategist Agent - Finds restaurant and phone number
    3. Voice Agent - Makes the actual phone call
    """

    def __init__(self, user_id: str = 'user1'):
        self.user_id = user_id

        # Initialize agents
        self.chat_agent = RestaurantChatAgent(user_id)
        self.strategist_agent = RestaurantStrategistAgent()
        self.voice_agent = RestaurantVoiceAgent()
        self.analyst_agent = AnalystAgent()

        # Create workflow graph
        self.workflow = StateGraph(BookingState)

        # Add nodes
        self.workflow.add_node("chat", self._chat_node)
        self.workflow.add_node("strategist", self._strategist_node)
        self.workflow.add_node("voice", self._voice_node)
        self.workflow.add_node("analyst", self._analyst_node)

        # Define conditional edges
        self.workflow.add_conditional_edges("chat", self._should_continue_chat, ["chat", "strategist", END])
        self.workflow.add_conditional_edges("strategist", self._should_make_call, ["voice", END])
        self.workflow.add_conditional_edges("voice", self._should_go_to_analyst, ["analyst", END])
        self.workflow.add_conditional_edges("analyst", self._should_end, [END])

        # Set entry point
        self.workflow.set_entry_point("chat")

        # Compile the graph with memory
        memory = MemorySaver()
        self.graph = self.workflow.compile(checkpointer=memory)

    def _chat_node(self, state: Dict) -> Dict:
        """Chat agent node - collects reservation information."""
        print("\n" + "="*60)
        print("🎯 CHAT AGENT - Collecting Reservation Information")
        print("="*60)
        
        # Get the latest message
        messages = state.get("messages", [])
        if messages:
            latest_message = messages[-1]
            if isinstance(latest_message, HumanMessage):
                print(f"User says: {latest_message.content}")
        
        # Process with chat agent
        result = self.chat_agent(state, {})
        
        # Update state with response
        if result.get("messages"):
            state["messages"] = state.get("messages", []) + [result["messages"]]
            print(f"Chat Agent responds: {result['messages'].content}")
        
        # Update reservation info if collected
        if result.get("reservation_info"):
            state["reservation_info"] = result["reservation_info"]
            state["status"] = "reservation_ready"
            print("\n🎉 Reservation information collected!")
            reservation = result["reservation_info"]
            print(f"Name: {reservation.user_name}")
            print(f"Phone: {reservation.phone_number}")
            print(f"Date: {reservation.date}")
            print(f"Time: {reservation.time}")
            print(f"People: {reservation.number_of_people}")
            print(f"Restaurant: {reservation.restaurant_name}")
            print(f"Occasion: {reservation.special_occasion}")
        
        return state

    def _strategist_node(self, state: Dict) -> Dict:
        """Strategist agent node - finds restaurant and phone number."""
        print("\n" + "="*60)
        print("🎯 STRATEGIST AGENT - Finding Restaurant & Phone Number")
        print("="*60)
        
        if not state.get("reservation_info"):
            state["error"] = "No reservation information available"
            return state
        
        # Process with strategist agent
        result = self.strategist_agent(state)
        
        # Update state with results
        state["restaurant_found"] = result.get("restaurant_found", False)
        if state["restaurant_found"]:
            state["reservation_info"] = result["reservation_info"]
            state["status"] = "restaurant_found"
            reservation = result["reservation_info"]
            print(f"✅ Restaurant found: {reservation.restaurant_name}")
            print(f"📞 Phone number: {reservation.restaurant_phone}")
        else:
            state["error"] = "Restaurant not found in database"
            print("❌ Restaurant not found - cannot proceed with booking")
        
        return state

    def _voice_node(self, state: Dict) -> Dict:
        """Voice agent node - makes the actual phone call."""
        print("\n" + "="*60)
        print("🎯 VOICE AGENT - Making Phone Call to Restaurant")
        print("="*60)
        
        if not state.get("restaurant_found"):
            state["error"] = "Cannot make call - restaurant not found"
            return state
        
        reservation_info = state.get("reservation_info")
        if not reservation_info or not reservation_info.restaurant_phone:
            state["error"] = "Cannot make call - no restaurant phone number"
            return state
        
        # Prepare state for voice agent
        voice_state = {
            "reservation_info": reservation_info,
            "restaurant_name": reservation_info.restaurant_name,
            "restaurant_phone": reservation_info.restaurant_phone,
            "booking_strategy": "Standard booking strategy"
        }
        
        # Make the call (this is async, so we need to handle it properly)
        import asyncio
        try:
            # Run the async voice agent
            result = asyncio.run(self.voice_agent(voice_state))
            
            # Update state with call results
            state["call_transcripts"] = result.get("call_transcripts", [])
            state["call_summaries"] = result.get("call_summaries", [])
            state["call_status"] = result.get("call_status")
            state["status"] = "call_completed"
            
            print(f"✅ Call completed with status: {state['call_status']}")
            if state["call_summaries"]:
                print(f"📋 Call summary: {state['call_summaries'][0]}")
            
        except Exception as e:
            state["error"] = f"Call failed: {str(e)}"
            print(f"❌ Call failed: {e}")
        
        return state

    def _analyst_node(self, state: Dict) -> Dict:
        """Analyst agent node - analyzes call transcript and provides confirmation."""
        print("\n" + "="*60)
        print("🎯 ANALYST AGENT - Analyzing Call & Providing Confirmation")
        print("="*60)
        
        # Process with analyst agent (it handles file reading internally)
        result = self.analyst_agent(state)
        
        # Update state with analysis results
        state["final_recommendation"] = result.get("final_recommendation")
        state["analysis_completed"] = result.get("analysis_completed", False)
        state["status"] = "analysis_completed"
        
        print(f"✅ Analysis completed!")
        print(f"📋 Final recommendation: {state['final_recommendation']}")
        print(f"📊 Conversation turns analyzed: {result.get('conversation_turns', 0)}")
        
        return state

    def _should_continue_chat(self, state: Dict) -> str:
        """Determine if we should continue chatting or move to strategist."""
        # If we have reservation info, move to strategist
        if state.get("reservation_info"):
            print("\n🔄 Moving from Chat Agent to Strategist Agent")
            return "strategist"
        
        # If the last message is from the user, continue chatting
        messages = state.get("messages", [])
        if messages and isinstance(messages[-1], HumanMessage):
            return "chat"
        
        # Otherwise, end the conversation
        return END

    def _should_make_call(self, state: Dict) -> str:
        """Determine if we should make a call or end."""
        if (state.get("restaurant_found") and 
            state.get("reservation_info") and 
            state.get("reservation_info").restaurant_phone):
            print("\n🔄 Moving from Strategist Agent to Voice Agent")
            return "voice"
        
        # If restaurant not found, end with error
        if state.get("error"):
            print(f"\n❌ Ending workflow due to error: {state['error']}")
        
        return END

    def _should_go_to_analyst(self, state: Dict) -> str:
        """Determine if we should go to analyst or end."""
        if state.get("call_status") == "completed":
            print("\n🔄 Moving from Voice Agent to Analyst Agent")
            return "analyst"
        
        # If call failed or didn't complete, end with error
        if state.get("error"):
            print(f"\n❌ Ending workflow due to error: {state['error']}")
        elif state.get("call_status"):
            print(f"\n❌ Call did not complete successfully. Status: {state['call_status']}")
        
        return END

    def _should_end(self, state: Dict) -> str:
        """Determine if we should end the workflow."""
        print("\n🏁 Workflow completed!")
        return END

    def invoke(self, user_input: str, config: Dict = None) -> Dict:
        """Invoke the booking workflow with user input."""
        if config is None:
            import uuid
            config = {"configurable": {"thread_id": str(uuid.uuid4())}}
        
        # Create initial state
        initial_state = {
            "messages": [HumanMessage(content=user_input)],
            "reservation_info": None,
            "restaurant_found": False,
            "call_transcripts": [],
            "call_summaries": [],
            "call_status": None,
            "final_recommendation": None,
            "analysis_completed": False,
            "status": "info_collection",
            "error": None
        }
        
        # Invoke the graph
        results = self.graph.invoke(initial_state, config=config)
        
        return results

    def get_final_response(self, results: Dict) -> str:
        """Extract the final response from the workflow results."""
        if results.get("error"):
            return f"Error: {results['error']}"
        
        if results.get("final_recommendation"):
            return results["final_recommendation"]
        
        if results.get("call_status"):
            return f"Booking workflow completed. Call status: {results['call_status']}"
        
        if results.get("reservation_info"):
            reservation = results["reservation_info"]
            return f"Reservation information collected for {reservation.user_name} at {reservation.restaurant_name}"
        
        # Return the last message content
        messages = results.get("messages", [])
        if messages:
            last_message = messages[-1]
            if hasattr(last_message, 'content'):
                return last_message.content
        
        return "Workflow completed"

# Test the booking agent graph
if __name__ == "__main__":
    print("🧪 Testing Book Agent Graph")
    print("=" * 60)
    
    # Create the agent graph
    agent_graph = BookAgentGraph("test_user")
    
    # Test conversation flow with complete information
    test_inputs = [
        "Hello, I'd like to make a restaurant reservation",
        "My name is John Smith",
        "My phone number is +1234567890", 
        "I want to book for 4 people",
        "The date is January 15th, 2025",
        "The time is 7:00 PM",
        "It's for a birthday celebration",
        "I want to book at Gunbae"
    ]
    
    print("Starting booking workflow...")
    print("Note: This will simulate the workflow without making actual calls")
    print("Expected flow: Chat Agent → Strategist Agent → Voice Agent → Analyst Agent")
    
    # Initialize config
    import uuid
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}
    
    # Process each input
    for i, user_input in enumerate(test_inputs, 1):
        print(f"\n--- Step {i} ---")
        print(f"User: {user_input}")
        
        # Invoke the workflow
        results = agent_graph.invoke(user_input, config)
        
        # Get the response
        response = agent_graph.get_final_response(results)
        print(f"Response: {response}")
        
        # Show current state
        print(f"Status: {results.get('status', 'N/A')}")
        if results.get('reservation_info'):
            reservation = results['reservation_info']
            print(f"✅ Reservation: {reservation.user_name} - {reservation.number_of_people} people")
            print(f"   Restaurant: {reservation.restaurant_name}")
            print(f"   Date: {reservation.date} at {reservation.time}")
            print(f"   Occasion: {reservation.special_occasion}")
        if results.get('restaurant_found'):
            print(f"✅ Restaurant found: {results.get('restaurant_found')}")
            if results.get('reservation_info') and results['reservation_info'].restaurant_phone:
                print(f"   Phone: {results['reservation_info'].restaurant_phone}")
        if results.get('call_status'):
            print(f"✅ Call status: {results['call_status']}")
        if results.get('final_recommendation'):
            print(f"✅ Final recommendation: {results['final_recommendation']}")
        if results.get('analysis_completed'):
            print(f"✅ Analysis completed: {results['analysis_completed']}")
        if results.get('error'):
            print(f"❌ Error: {results['error']}")
        
        print("-" * 50)
    
    print("\n" + "="*60)
    print("🏁 FINAL WORKFLOW SUMMARY")
    print("="*60)
    
    # Get final results
    final_results = agent_graph.invoke("", config)  # Empty input to get final state
    
    print(f"Final Status: {final_results.get('status', 'N/A')}")
    
    if final_results.get('reservation_info'):
        reservation = final_results['reservation_info']
        print(f"\n📋 RESERVATION INFORMATION:")
        print(f"   Name: {reservation.user_name}")
        print(f"   Phone: {reservation.phone_number}")
        print(f"   Date: {reservation.date}")
        print(f"   Time: {reservation.time}")
        print(f"   People: {reservation.number_of_people}")
        print(f"   Occasion: {reservation.special_occasion}")
        print(f"   Restaurant: {reservation.restaurant_name}")
        print(f"   Restaurant Phone: {reservation.restaurant_phone}")
    
    print(f"\n🔍 WORKFLOW PROGRESS:")
    print(f"   Restaurant Found: {final_results.get('restaurant_found', False)}")
    print(f"   Call Status: {final_results.get('call_status', 'Not attempted')}")
    print(f"   Call Transcripts: {len(final_results.get('call_transcripts', []))}")
    print(f"   Call Summaries: {len(final_results.get('call_summaries', []))}")
    print(f"   Analysis Completed: {final_results.get('analysis_completed', False)}")
    print(f"   Final Recommendation: {final_results.get('final_recommendation', 'Not available')}")
    
    if final_results.get('error'):
        print(f"\n❌ ERRORS:")
        print(f"   {final_results['error']}")
    
    print("\n✅ Test completed!")
    print("Note: To test actual calls, ensure the voice server is running.")
    
    # Additional test: Test with a single comprehensive input
    print("\n" + "="*60)
    print("🧪 TESTING WITH COMPREHENSIVE INPUT")
    print("="*60)
    
    comprehensive_input = """
    I want to make a restaurant reservation. My name is Jane Doe, my phone number is +1987654321. 
    I want to book for 2 people on February 20th, 2025 at 8:00 PM for an anniversary celebration at Gunbae restaurant.
    """
    
    print(f"User: {comprehensive_input.strip()}")
    
    # Create new config for this test
    config2 = {"configurable": {"thread_id": str(uuid.uuid4())}}
    comprehensive_results = agent_graph.invoke(comprehensive_input, config2)
    
    print(f"\nResponse: {agent_graph.get_final_response(comprehensive_results)}")
    print(f"Status: {comprehensive_results.get('status', 'N/A')}")
    
    if comprehensive_results.get('reservation_info'):
        reservation = comprehensive_results['reservation_info']
        print(f"✅ Complete reservation created for {reservation.user_name}")
        print(f"   Restaurant: {reservation.restaurant_name} ({reservation.restaurant_phone})")
    
    print(f"Restaurant found: {comprehensive_results.get('restaurant_found', False)}")
    print(f"Call attempted: {comprehensive_results.get('call_status') is not None}")
    print(f"Analysis completed: {comprehensive_results.get('analysis_completed', False)}")
    if comprehensive_results.get('final_recommendation'):
        print(f"Final recommendation: {comprehensive_results['final_recommendation']}")
    
    print("\n🎯 Workflow test completed successfully!")