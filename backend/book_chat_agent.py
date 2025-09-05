import os
from typing import Dict
from pydantic import BaseModel, Field
from langchain_core.messages import AIMessage, HumanMessage
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableConfig
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from config import Config
# from . import firebase  # Commented out - using simple in-memory storage instead
# from .simple_storage import update_data, update_status, AppStatus

# Simple in-memory storage for LLM flows
state = {}

def save_state(data: dict):
    """Save state data by updating with new values."""
    state.update(data)

def get_state() -> dict:
    """Get current state data."""
    return state

def update_status(status: str):
    """Update status."""
    save_state({"status": status})



# Define the restaurant reservation data model
class RestaurantReservation(BaseModel):
    """Structured data model for restaurant reservation information."""
    user_name: str = Field(description="The name of the person making the reservation")
    phone_number: str = Field(description="The phone number for the reservation")
    date: str = Field(description="The date of the reservation (e.g., '2025-01-15' or 'January 15th, 2025')")
    time: str = Field(description="The time of the reservation (e.g., '7:00 PM' or '19:00')")
    number_of_people: int = Field(description="The number of people for the reservation")
    special_occasion: str = Field(description="The special occasion if any (e.g., 'anniversary', 'promotion celebration', 'birthday', 'none')")
    restaurant_name: str | None = Field(default=None, description="The name of the restaurant for the reservation")
    restaurant_phone: str | None = Field(default=None, description="The phone number of the restaurant")

chat_system_prompt = """
You are an AI agent that helps collect information for restaurant reservations.
You need to gather the following information:
1. User name (the person making the reservation)
2. Phone number (for the reservation)
3. Restaurant name (which restaurant they want to book)
4. Date of the meal (specific date)
5. Time of the meal (specific time)
6. Number of people
7. Special occasion (such as anniversary, promotion, birthday, or none)

MANDATORY: When you have ALL 7 pieces of information, you MUST call the RestaurantReservation tool.
DO NOT ask for confirmation. DO NOT ask for clarification. DO NOT ask for additional details.
JUST CALL THE TOOL.

If any information is missing, ask for it. Be friendly and professional.
"""

class RestaurantChatAgent:
    """
    An AI agent that collects restaurant reservation information.
    
    This agent uses a conversational interface to gather essential information
    needed for making restaurant reservations. It maintains conversation
    state and updates Firebase with collected information.
    
    Attributes:
        llm (ChatOpenAI): The language model used for generating responses
        user_id (str): Unique identifier for the current user session
        prompt (ChatPromptTemplate): Template for structuring conversations
    """
    
    def __init__(self, user_id: str, model: str = Config.CHAT_MODEL):
        """
        Initialize the RestaurantChatAgent with user session and language model.
        
        Args:
            user_id (str): Unique identifier for the user session
            model (str, optional): The language model to use. Defaults to Config.CHAT_MODEL.
        """
        self.llm = ChatOpenAI(model=model)
        self.user_id = user_id
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", chat_system_prompt),
            ("human", "{input}"),
        ])

    def __call__(self, state: Dict, config: RunnableConfig) -> Dict:
        """
        Process the current conversation state and generate appropriate responses.
        
        This method is the main entry point for the restaurant chat agent. It processes
        incoming messages, generates responses using the language model, and
        updates the conversation state. When all required information is collected,
        it extracts reservation information and updates the application status.
        
        Args:
            state (Dict): Current conversation state containing messages and other context
            config (RunnableConfig): Configuration for the runnable execution
            
        Returns:
            Dict: Updated state containing the response message and reservation info if complete
            
        Note:
            - Updates Firebase with conversation messages
            - Changes app status to RESERVATION_READY when information collection is complete
            - Extracts structured reservation information when all data is gathered
        """
        # Get current messages from state
        current_messages = state.get("messages", [])
        
        # Get existing conversation history from storage
        existing_state = get_state()
        existing_messages = existing_state.get("messages", [])
        
        # Combine existing conversation with new messages
        if existing_messages:
            # Convert existing messages to LangChain format
            all_messages = []
            for msg in existing_messages:
                if msg["role"] == "user":
                    all_messages.append(HumanMessage(content=msg["content"]))
                elif msg["role"] == "assistant":
                    all_messages.append(AIMessage(content=msg["content"]))
            
            # Add current messages
            all_messages.extend(current_messages)
        else:
            all_messages = current_messages

        # Process the complete conversation history
        chain = self.prompt | self.llm.bind_tools([RestaurantReservation])
        
        # Format the conversation history as a readable string
        conversation_text = ""
        for msg in all_messages:
            if isinstance(msg, HumanMessage):
                conversation_text += f"User: {msg.content}\n"
            elif isinstance(msg, AIMessage):
                conversation_text += f"Assistant: {msg.content}\n"
        
        print(f"\n=== CONVERSATION SENT TO LLM ===")
        print(conversation_text)
        print(f"=== END CONVERSATION ===")
        
        response = chain.invoke({"input": conversation_text})
        
        # Convert all messages to storage format
        message_list = list(map(lambda x: { "role": "user" if isinstance(x, HumanMessage) else "assistant", "content": x.content }, all_messages))
        
        # save the current response
        # If response.tool_calls is empty or None, then run this block.
        response_message = { "role": "assistant", "content": response.content if not response.tool_calls else "Perfect! I have all the information I need for your reservation." }
        
        # update the messages in firebase   
        # firebase.update_data(self.user_id, { "messages": message_list + [response_message] })
        
        # update the messages in simple storage with complete conversation history
        save_state({ "messages": message_list + [response_message] })

        reservation_info = None
        if isinstance(response, AIMessage) and response.tool_calls:
            print("\n Reservation information collected \n")
            reservation_info = self._extract_reservation_info(response.tool_calls[0]["args"])
            # firebase.update_status(self.user_id, firebase.AppStatus.RESERVATION_READY)
            
            # update status in simple storage
            update_status("completed")
            
            # Store tool call information
            save_state({ 
                "tool_called": True,
                "tool_name": response.tool_calls[0]["name"],
                "tool_args": response.tool_calls[0]["args"]
            })

        # Update state with response
        return {
            "messages": response,
            "reservation_info": reservation_info
        }

    def _extract_reservation_info(self, content: str) -> Dict:
        """
        Extract and structure reservation information from the conversation.
        
        This method processes the collected conversation data to create a structured
        RestaurantReservation object. It handles missing information by making reasonable
        assumptions and updates Firebase with the structured data.
        
        Args:
            content (str): Raw conversation content containing reservation information
            
        Returns:
            Dict: Structured reservation information as a dictionary
            
        Note:
            - Validates date and time formats
            - Ensures phone number is properly formatted
            - Updates Firebase with the structured reservation information
        """
        # Implementation to parse the structured summary into RestaurantReservation object
        prompt = ChatPromptTemplate.from_messages([("human", """
            Summarize the restaurant reservation information.
            Make sure all required fields are filled:
            - user_name: The person's name
            - phone_number: Their phone number
            - date: The reservation date (format as YYYY-MM-DD if possible)
            - time: The reservation time (format as HH:MM AM/PM)
            - number_of_people: Number of people (integer)
            - special_occasion: The special occasion or "none"
            
            {request}
        """)])
        chain = prompt | self.llm.with_structured_output(RestaurantReservation)
        reservation_info: RestaurantReservation = chain.invoke({"request": content})
        # firebase.update_data(self.user_id, { "reservationInfo": reservation_info.model_dump() })
        
        # update reservation info in simple storage
        save_state({ "reservationInfo": reservation_info.model_dump() })
        return reservation_info

# Test the chat agent
if __name__ == "__main__":
    print("🧪 Testing Book Chat Agent")
    print("=" * 50)
    
    # Create a chat agent
    agent = RestaurantChatAgent("test_user")
    
    # Test conversation flow
    test_messages = [
        HumanMessage(content="Hello, I'd like to make a restaurant reservation"),
        HumanMessage(content="My name is John Smith"),
        HumanMessage(content="My phone number is +1234567890"),
        HumanMessage(content="I want to book for 4 people"),
        HumanMessage(content="The date is January 15th, 2025"),
        HumanMessage(content="The time is 7:00 PM"),
        HumanMessage(content="It's for a birthday celebration")
    ]
    
    print("Starting conversation...")
    
    # Initialize state
    current_state = {"messages": []}
    
    for i, message in enumerate(test_messages, 1):
        print(f"\n--- Step {i} ---")
        print(f"User says: {message.content}")
        
        # Show state before adding user message
        print(f"State BEFORE adding user message: {len(current_state['messages'])} messages")
        
        # Add user message to state
        current_state["messages"].append(message)
        
        # Show state after adding user message
        print(f"State AFTER adding user message: {len(current_state['messages'])} messages")
        
        # Process the message with current state
        result = agent(current_state, {})
        
        # Show LLM response
        if result.get("messages"):
            print(f"LLM responds: {result['messages'].content}")
        else:
            print("LLM response: None")
        
        # Get updated state from storage
        stored_state = get_state()
        print(f"Stored state: {len(stored_state.get('messages', []))} messages")
        print(f"Status: {stored_state.get('status', 'N/A')}")
        
        # Show last few messages in state
        messages = stored_state.get('messages', [])
        if messages:
            print("Last 3 messages in state:")
            for msg in messages[-3:]:
                print(f"  {msg['role']}: {msg['content'][:50]}...")
        
        if result.get("reservation_info"):
            print("\n🎉 Reservation completed!")
            reservation = result["reservation_info"]
            print(f"Name: {reservation.user_name}")
            print(f"Phone: {reservation.phone_number}")
            print(f"Date: {reservation.date}")
            print(f"Time: {reservation.time}")
            print(f"People: {reservation.number_of_people}")
            print(f"Occasion: {reservation.special_occasion}")
            break
        
        print("-" * 50)
    
    print("\n--- Final State ---")
    final_state = get_state()
    print(final_state)
    print(f"Status: {final_state.get('status', 'N/A')}")
    print(f"Total Messages: {len(final_state.get('messages', []))}")
    if final_state.get('reservationInfo'):
        print(f"Reservation: {final_state['reservationInfo']['user_name']} - {final_state['reservationInfo']['number_of_people']} people")
    
    print("\n✅ Test completed!") 