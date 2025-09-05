import os
import json
from typing import Dict
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from config import Config

analyst_system_prompt = """You are a restaurant booking confirmation agent. Your task is to:
1. Review the restaurant reservation call transcript
2. Extract the key reservation details
3. Provide a clear confirmation message to the customer

If the reservation was successful, format your response as:
"Reservation confirmed: [Restaurant Name] on [Date] at [Time] for [Number] people. [Any special arrangements mentioned]"

If the reservation was unsuccessful, format your response as:
"Reservation unsuccessful: [Restaurant Name] - [Reason for failure]"

Keep the response concise and customer-friendly. Include any confirmation numbers or special arrangements mentioned in the call.
"""

class AnalystAgent:
    def __init__(self, model: str = Config.ANALYST_MODEL):
        self.llm = ChatOpenAI(model=model)
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", analyst_system_prompt),
            ("human", "Customer Info: {customer_info}\nCall Transcripts: {transcripts}")
        ])

    def read_conversation_from_file(self, file_path: str = "conversation_log.json"):
        """
        Read conversation data from local JSON file.
        
        Args:
            file_path (str): Path to the conversation JSON file
            
        Returns:
            list: Conversation history or empty list if file not found
        """
        # Use absolute path to ensure we find the file regardless of working directory
        if not os.path.isabs(file_path):
            current_file = os.path.dirname(os.path.abspath(__file__))
            file_path = os.path.join(current_file, file_path)
        
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                conversation = json.load(f)
            print(f"✅ Loaded conversation from {file_path}: {len(conversation)} turns")
            return conversation
        except FileNotFoundError:
            print(f"⚠️ Conversation file not found: {file_path}")
            return []
        except json.JSONDecodeError as e:
            print(f"❌ Error parsing conversation file: {e}")
            return []

    def format_conversation_for_analysis(self, conversation: list) -> str:
        """
        Format conversation data for analysis.
        
        Args:
            conversation (list): List of conversation turns
            
        Returns:
            str: Formatted conversation text
        """
        if not conversation:
            return "No conversation data available"
        
        formatted_lines = []
        for turn in conversation:
            role = turn.get("role", "unknown")
            content = turn.get("content", "")
            
            if role == "user":
                formatted_lines.append(f"Restaurant Staff: {content}")
            elif role == "assistant":
                formatted_lines.append(f"Customer: {content}")
            else:
                formatted_lines.append(f"{role.title()}: {content}")
        
        return "\n".join(formatted_lines)

    def __call__(self, state: Dict) -> Dict:
        reservation_info = state.get("reservation_info", None)
        
        print(f"Analyzing restaurant reservation call from local JSON file")

        # Read conversation from local JSON file
        conversation = self.read_conversation_from_file()
        
        # Format conversation for analysis
        formatted_conversation = self.format_conversation_for_analysis(conversation)
        
        # Combine reservation info and conversation for analysis
        analysis_data = f"Reservation Info: {reservation_info}\n\nCall Transcript:\n{formatted_conversation}"

        chain = self.prompt | self.llm
        response = chain.invoke({"customer_info": analysis_data, "transcripts": analysis_data})

        print(f"FINAL RECOMMENDATION: {response.content}")

        return {
            "messages": response,
            "final_recommendation": response.content,
            "analysis_completed": True,
            "conversation_turns": len(conversation)
        }

# Test the analyst agent
if __name__ == "__main__":
    print("🧪 Testing Book Analyst Agent")
    print("=" * 50)
    
    # Create an analyst agent
    agent = AnalystAgent()
    
    # Test with sample reservation
    from book_chat_agent import RestaurantReservation
    
    # Create a test reservation
    test_reservation = RestaurantReservation(
        user_name="Test User",
        phone_number="+1234567890",
        date="2025-01-25",
        time="6:30 PM",
        number_of_people=3,
        special_occasion="anniversary"
    )
    
    # Test state (no need for call_transcripts since we read from file)
    test_state = {
        "reservation_info": test_reservation
    }
    
    print("Testing with reservation:")
    print(f"Name: {test_reservation.user_name}")
    print(f"Date: {test_reservation.date}")
    print(f"Time: {test_reservation.time}")
    print(f"People: {test_reservation.number_of_people}")
    print(f"Occasion: {test_reservation.special_occasion}")
    print()
    
    # Test reading from file
    print("Reading conversation from local JSON file...")
    conversation = agent.read_conversation_from_file()
    
    if conversation:
        print(f"Found {len(conversation)} conversation turns:")
        for i, turn in enumerate(conversation[:3], 1):  # Show first 3 turns
            print(f"  {i}. {turn['role']}: {turn['content'][:50]}...")
        if len(conversation) > 3:
            print(f"  ... and {len(conversation) - 3} more turns")
    else:
        print("No conversation data found. Creating sample data for testing...")
        # Create sample conversation file for testing
        sample_conversation = [
            {"role": "assistant", "content": "Hi, is this Gunbae restaurant? I'd like to make a reservation."},
            {"role": "user", "content": "Yes, this is Gunbae. What can I help you with?"},
            {"role": "assistant", "content": "I'd like to book a table for 3 people on January 25th at 6:30 PM. My name is Test User."},
            {"role": "user", "content": "Let me check our availability. Yes, we have a table available for 3 at 6:30 PM on January 25th. I'll book that for you under Test User."},
            {"role": "assistant", "content": "Perfect! It's for our anniversary celebration. Do you have any special arrangements?"},
            {"role": "user", "content": "Congratulations! Yes, we can offer you window seating and a complimentary dessert. Your confirmation number is #12345."}
        ]
        
        with open("conversation_log.json", "w", encoding="utf-8") as f:
            json.dump(sample_conversation, f, indent=2, ensure_ascii=False)
        print("✅ Created sample conversation file for testing")
    
    print()
    
    # Run analysis
    print("Generating customer confirmation...")
    result = agent(test_state)
    
    print("\n--- Customer Confirmation ---")
    print(f"Confirmation message: {result.get('final_recommendation')}")
    print(f"Conversation turns analyzed: {result.get('conversation_turns', 0)}")
    
    print("\n✅ Test completed!")