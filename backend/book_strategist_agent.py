import pandas as pd
from typing import Dict, List, Tuple
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain.agents.agent_types import AgentType
from pydantic import BaseModel, Field

from config import Config
from book_chat_agent import RestaurantReservation

# Define restaurant data model

class RestaurantMatch(BaseModel):
    """Structured data model for exact restaurant match."""
    restaurant_name: str = Field(description="The exact name of the restaurant")
    phone_number: str = Field(description="The phone number of the restaurant")
    found: bool = Field(description="Whether the restaurant was found in the database")

# system prompt for creating restaurant booking instructions
restaurant_planner_system_prompt = """You are a restaurant booking assistant. Based on the customer's reservation requirements,
you need to create a detailed instruction for a phone call to the restaurant that will help secure the best reservation.
Be concise and write the plan in less than 10 sentences, and include key points only.
Focus on being polite, professional, and mentioning special occasions if applicable.
"""

import os
from pathlib import Path

class RestaurantStrategistAgent:
    def __init__(self, model: str = Config.PLANNER_MODEL, database_path: str = None):
        self.llm = ChatOpenAI(model=model)
        
        # If no database_path provided, use the default location relative to this file
        if database_path is None:
            current_file = Path(__file__).resolve()
            database_path = current_file.parent / "data.csv"
        
        self.restaurants_db = pd.read_csv(database_path)

    def __call__(self, state: Dict) -> Dict:
        reservation_info = state["reservation_info"]
        found, restaurant_name, phone_number = self._get_restaurants_data(reservation_info)

        # Update reservation_info with restaurant details
        if found:
            # Update the reservation_info object with restaurant details
            reservation_info.restaurant_name = restaurant_name
            reservation_info.restaurant_phone = phone_number
            
            print(f"Restaurant found: {restaurant_name} at {phone_number}")
            
            state["restaurant_found"] = True
            state["reservation_info"] = reservation_info
        else:
            # Handle case when restaurant is not found
            print("Restaurant not found - cannot proceed with booking")
            
            state["restaurant_found"] = False
            state["reservation_info"] = reservation_info

        return state

    def _get_restaurants_data(self, reservation_info: RestaurantReservation) -> Tuple[bool, str, str]:
        # read the restaurants database
        # dataflow: sqllite -> pandas dataframe -> list of dictionaries -> list of restaurant objects
        # Note: Room to improve to create this sql agent
        restaurants = self.restaurants_db.to_dict('records')

        # prompt to find exact restaurant match
        find_prompt = ChatPromptTemplate.from_messages([
            ("system", """
                You are a helpful assistant that finds the exact restaurant by name in a database.
                Look for an exact or very close match to the restaurant name mentioned by the customer.
                If the restaurant is found, return the exact name and phone number.
                If not found, return found=False and suggest checking the restaurant name.
                Be flexible with spelling variations and common abbreviations.
            """),
            ("human", "Find the exact restaurant in this list: {restaurants} for the restaurant: {restaurant_name}."),
        ])
        chain = find_prompt | self.llm.with_structured_output(RestaurantMatch)
        response: RestaurantMatch = chain.invoke({ 
            "restaurant_name": reservation_info.restaurant_name, 
            "restaurants": restaurants 
        })
        print("Restaurant Match: ", response)

        if response.found:
            # Find the restaurant in the database
            matched_restaurant = next((r for r in restaurants if r["Name"].lower() == response.restaurant_name.lower()), None)
            if matched_restaurant:
                return True, matched_restaurant["Name"], matched_restaurant["Phone"]
            else:
                return False, "", ""
        else:
            return False, "", ""

# Test the strategist agent
if __name__ == "__main__":
    print("🧪 Testing Book Strategist Agent")
    print("=" * 50)
    
    # Create a strategist agent
    agent = RestaurantStrategistAgent()
    
    # Test with a sample reservation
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
    
    # Test state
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
    
    # Test restaurant matching
    print("Testing restaurant matching...")
    found, name, phone = agent._get_restaurants_data(test_reservation)
    print(f"Restaurant found: {found}")
    print(f"Restaurant name: {name}")
    print(f"Phone number: {phone}")
    print()
    
    # Test full agent call
    print("Testing full agent call...")
    result = agent(test_state)
    
    print("\n--- Results ---")
    print(f"Restaurant found: {result.get('restaurant_found')}")
    print(f"Restaurant name: {result.get('reservation_info').restaurant_name}")
    print(f"Restaurant phone: {result.get('reservation_info').restaurant_phone}")
    print(f"Reservation info updated with restaurant details")
    
    print("\n✅ Test completed!") 