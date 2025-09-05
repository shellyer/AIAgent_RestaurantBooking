#!/usr/bin/env python3
"""
Better AI call agent that doesn't modify the running server file.
Uses environment variables to pass prompts to the voice server.
"""

import os
import requests
import json
from openai import OpenAI
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize OpenAI client
client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
def generate_call_prompts(scenario: str, customer_name: str = "Alex") -> tuple[str, str]:
    """
    Generate both a system prompt and a conversation text for the AI to use during a call.
    
    Args:
        scenario (str): Description of what the call should be about.
        customer_name (str): Name for the AI to use when speaking.
        
    Returns:
        tuple: (system_prompt, conversation_text)
    """

    # Define a system prompt
    system_prompt = f"""You are a friendly and professional AI assistant making a phone call to a restaurant. 
You need to make a reservation for the following scenario:
{scenario}
Do not reveal your identity as an AI. Sound natural, polite, and human-like.
Always confirm time and number of people at the end."""

    # Define a user message prompt to GPT-4 to generate conversation text
    prompt = f"""
Create an initial conversation message the AI will say out loud.

Scenario: {scenario}
Customer Name: {customer_name}

Return only the message, no formatting or explanation.
Example: "Hello, I'm Alex. I'd like to make a reservation at XYZ restaurant..."
"""

    # Call GPT-4 to generate initial text
    response = client.chat.completions.create(
        model="gpt-4",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7
    )

    # Try to extract the text response
    try:
        conversation_text = response.choices[0].message.content.strip().strip('"')
    except Exception:
        conversation_text = f"Hello, I'm {customer_name}. I'd like to make a reservation for {scenario}. Do you have availability?"

    return system_prompt, conversation_text


def make_call_with_prompts(phone_number: str, system_prompt: str, conversation_text: str):
    """
    Make a call using the working curl approach.
    """
    print(f"📞 Making call with custom prompts...")
        # Constant system prompt as suggested Do not reveal your identity as an AI.
    
    # Use the same approach as your working curl command
    call_data = {
        "to_number": phone_number,
        "system_prompt": system_prompt,
        "conversation_text": conversation_text
    }
    
    try:
        response = requests.post(
            "http://localhost:8000/call",
            json=call_data,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            result = response.json()
            call_sid = result.get("call_sid")
            print(f"✅ Call initiated successfully! Call SID: {call_sid}")
            return call_sid
        else:
            print(f"❌ Call failed with status {response.status_code}: {response.text}")
            return None
            
    except Exception as e:
        print(f"❌ Error making call: {e}")
        return None

def make_call(phone_number: str, scenario: str, customer_name: str = "Alex"):
    """
    Generate prompts and make a call.
    
    Args:
        phone_number: Phone number to call
        scenario: What the call should be about
        customer_name: Name for the AI to use when calling
    """
    print(f"🤖 AI Agent generating prompts for: {scenario}")
    print(f"👤 Customer Name: {customer_name}")
    
    # Generate prompts using OpenAI
    system_prompt, conversation_text = generate_call_prompts(scenario, customer_name)
    
    print(f"📝 Generated System Prompt: {system_prompt[:100]}...")
    print(f"💬 Generated Conversation Text: {conversation_text}")
    
    # Make the call with the generated prompts
    call_sid = make_call_with_prompts(phone_number, system_prompt, conversation_text)
    
    return call_sid

def main():
    """Main function to run the AI call agent."""
    print("🤖 AI Call Agent v2 (No File Modification)")
    print("=" * 60)
    
    # Test inputs - you can modify these for different scenarios
    phone_number = "+19179718006"  # Your phone number
    customer_name = "Sarah"  # Change this to your preferred name
    scenario = "Thursday Kitchen restaurant, 4 people, August 1st 2025, 7:00 PM, birthday celebration"
    
    print(f"📞 Phone Number: {phone_number}")
    print(f"👤 Customer Name: {customer_name}")
    print(f"🎯 Scenario: {scenario}")
    print()
    
    # Make the call
    call_sid = make_call(phone_number, scenario, customer_name)
    
    if call_sid:
        print(f"\n🎉 AI agent has initiated the call!")
        print(f"📞 Call SID: {call_sid}")
        print(f"📱 Answer your phone at {phone_number}")
        print(f"🤖 The AI will handle the conversation about: {scenario}")
        print(f"🎂 Birthday celebration at Thursday Kitchen!")
    else:
        print("❌ Call failed. Please check if 1voice_server.py is running.")

if __name__ == "__main__":
    main() 