import os
import time
import asyncio
import requests
from typing import Dict, List
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from dotenv import load_dotenv

from config import Config
from book_chat_agent import RestaurantReservation

# Remove the function imports - we'll use HTTP API calls instead
# import sys
# import pathlib
# sys.path.append(str(pathlib.Path(__file__).parent))
# from book_voice_server import initiate_call_with_prompt, check_call_status

load_dotenv()

class RestaurantVoiceAgent:
    def __init__(self, model: str = Config.VOICE_MODEL, server_url: str = "http://localhost:8000"):
        self.llm = ChatOpenAI(model=model)
        self.server_url = server_url

    def _format_phone_number(self, phone_number: str) -> str:
        """
        Format phone number to E.164 format for Twilio compatibility.
        
        Args:
            phone_number (str or int): Phone number in any format
            
        Returns:
            str: Phone number in E.164 format (+1XXXXXXXXXX)
        """
        # Convert to string if it's an integer
        phone_str = str(phone_number)
        
        # Remove any non-digit characters
        digits_only = ''.join(filter(str.isdigit, phone_str))
        
        # If it's already in E.164 format (starts with +), return as is
        if phone_str.startswith('+'):
            return phone_str
        
        # If it's 10 digits, assume US number and add +1
        if len(digits_only) == 10:
            return f"+1{digits_only}"
        
        # If it's 11 digits and starts with 1, add +
        if len(digits_only) == 11 and digits_only.startswith('1'):
            return f"+{digits_only}"
        
        # If it's already 11 digits with country code, add +
        if len(digits_only) == 11:
            return f"+{digits_only}"
        
        # Default: assume US number and add +1
        return f"+1{digits_only}"

    def _make_http_call(self, phone_number: str, initial_prompt: str, conversation_text: str) -> str:
        """
        Make an HTTP API call to the voice server to initiate a call.
        
        Args:
            phone_number (str): The restaurant's phone number
            initial_prompt (str): The system prompt for the AI
            conversation_text (str): The initial conversation text
            
        Returns:
            str: The call SID
        """
        try:
            # Format phone number for Twilio
            formatted_phone = self._format_phone_number(phone_number)
            print(f"📞 Formatting phone number: {phone_number} → {formatted_phone}")
            
            response = requests.post(f"{self.server_url}/call", json={
                "to_number": formatted_phone,
                "system_prompt": initial_prompt,
                "conversation_text": conversation_text
            })
            response.raise_for_status()
            result = response.json()
            return result["call_sid"]
        except requests.exceptions.RequestException as e:
            print(f"Error making HTTP call to voice server: {e}")
            raise

    def _check_call_status_http(self, call_sid: str) -> str:
        """
        Check call status via HTTP API.
        
        Args:
            call_sid (str): The call SID
            
        Returns:
            str: The call status
        """
        try:
            response = requests.get(f"{self.server_url}/call-status/{call_sid}")
            response.raise_for_status()
            result = response.json()
            return result["status"]
        except requests.exceptions.RequestException as e:
            print(f"Error checking call status: {e}")
            return "unknown"



    async def __call__(self, state: Dict) -> Dict:
        """
        Make restaurant reservation calls using the voice server.
        
        Args:
            state (Dict): Contains reservation_info, selected_restaurant, and booking_strategy
            
        Returns:
            Dict: Call results and transcripts
        """
        reservation_info = state["reservation_info"]
        restaurant_name = reservation_info.restaurant_name
        restaurant_phone = reservation_info.restaurant_phone

        if not restaurant_phone:
            print("No restaurant phone number found - cannot make call")
            return {
                "call_transcripts": [],
                "call_summaries": [],
                "error": "No restaurant phone number found"
            }

        print(f"Making reservation call to: {restaurant_name} at {restaurant_phone}")

        # Update status (removed Firebase dependency)
        print(f"Status: Calling restaurant - {restaurant_name}")

        # Prepare the call prompt
        call_prompt = self._prepare_call_prompt(reservation_info, restaurant_name, restaurant_phone)
        initial_conversation_text = self._get_initial_conversation_text(reservation_info, restaurant_name)
        
        print("\n" + "="*60)
        print("🎯 VOICE AGENT - PROMPTS BEING SENT TO VOICE SERVER")
        print("="*60)
        print(f"📞 Phone Number: {restaurant_phone}")
        print(f"🏪 Restaurant: {restaurant_name}")
        print(f"👤 Customer: {reservation_info.user_name}")
        print("\n📋 INITIAL PROMPT (System Instructions):")
        print("-" * 40)
        print(call_prompt)
        print("\n🗣️ INITIAL CONVERSATION TEXT (First Words):")
        print("-" * 40)
        print(f'"{initial_conversation_text}"')
        print("="*60)
        
        # Make the call using book_ voice_server.py functions
        call_sid = self._make_http_call(
            phone_number=restaurant_phone,
            initial_prompt=call_prompt,
            conversation_text=initial_conversation_text
        )

        print(f"Call initiated: {call_sid}")

        # Monitor call status
        call_status = self._monitor_call(call_sid)
        
        # Transcript is saved to conversation_log.json by voice server
        # Analyst agent will read it directly from the file
        call_transcript = None
        call_summary = f"Call completed with status: {call_status}"

        print(f"Call completed with status: {call_status}")
        print(f"Call summary: {call_summary}")
        if call_transcript:
            print(f"Call transcript: {call_transcript[:200]}...")


        return {
            "call_transcripts": [call_transcript] if call_transcript else [],
            "call_summaries": [call_summary],
            "call_status": call_status,
            "restaurant_name": restaurant_name,
            "restaurant_phone": restaurant_phone
        }

    def _prepare_call_prompt(self, reservation_info: RestaurantReservation, restaurant_name: str, restaurant_phone: str) -> str:
        """
        Prepare the prompt for the voice call - system instructions + booking information.
        """
        prompt = f"""You are {reservation_info.user_name}, a customer calling to make a restaurant reservation. You are NOT an AI assistant - you are the actual customer making this call. 

IMPORTANT: Never mention that you are an AI, assistant, or automated system. You are simply {reservation_info.user_name} calling to book a table.

Your reservation details:
- Your Name: {reservation_info.user_name}
- Your Phone: {reservation_info.phone_number}
- Date: {reservation_info.date}
- Time: {reservation_info.time}
- Number of people: {reservation_info.number_of_people}
- Special occasion: {reservation_info.special_occasion}
- Restaurant: {restaurant_name}

Be polite, natural, and conversational. Speak as if you are the actual customer making this call. If asked, you can provide all the booking details above. Do not mention that you are an AI or automated system under any circumstances.
"""
        return prompt

    def _get_initial_conversation_text(self, reservation_info: RestaurantReservation, restaurant_name: str = None) -> str:
        """
        Generate the initial conversation text for the call - simple greeting.
        """
        if restaurant_name:
            return f"Hi, is this {restaurant_name}? I'd like to make a reservation."
        else:
            return "Hi, I'd like to make a reservation."

    def _monitor_call(self, call_sid: str) -> str:
        """
        Monitor the call status until completion using HTTP API.
        """
        while True:
            status = self._check_call_status_http(call_sid)
            print(f"Call {call_sid} status: {status}")
            
            if status in ["completed", "busy", "no-answer", "failed", "canceled"]:
                return status
            
            time.sleep(5)  # Wait 5 seconds before checking again



# Test the voice agent
if __name__ == "__main__":
    print("🧪 Testing Book Voice Agent")
    print("=" * 50)
    
    # Create a voice agent
    agent = RestaurantVoiceAgent()
    
    # Test with sample data (without making actual calls)
    from book_chat_agent import RestaurantReservation
    
    # Create a test reservation
    test_reservation = RestaurantReservation(
        user_name="John Smith",
        phone_number="+1234567890",
        date="2025-01-15",
        time="7:00 PM",
        number_of_people=4,
        special_occasion="birthday"
    )
    
    # Test state (simulating output from strategist agent)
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
    
    # Test prompt preparation (without making actual call)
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
    
    # Test async call (without making actual call)
    print("Testing async call preparation...")
    async def test_async_call():
        # This would make the actual call if server is running
        # For now, just test the async structure
        print("Async call structure is ready!")
        return {"status": "async_ready"}
    
    import asyncio
    result = asyncio.run(test_async_call())
    print(f"Async test result: {result}")
    print()
    
    print("✅ Test completed! (No actual calls made)")
    print("Note: To test actual calls, you need the voice server running.") 