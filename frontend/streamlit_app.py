import streamlit as st
import sys
import os
from pathlib import Path

# Get the absolute path to the backend directory
current_file = Path(__file__).resolve()
backend_path = current_file.parent.parent / "backend"

# Verify the backend directory exists
if not backend_path.exists():
    st.error(f"Backend directory not found at: {backend_path}")
    st.error(f"Current file: {current_file}")
    st.error(f"Available directories: {list(current_file.parent.parent.iterdir())}")
    st.stop()

# Add the backend directory to the Python path
sys.path.insert(0, str(backend_path))

# Change to backend directory to ensure relative imports work
original_cwd = os.getcwd()
try:
    os.chdir(str(backend_path))
except FileNotFoundError:
    st.error(f"Cannot change to backend directory: {backend_path}")
    st.error(f"Current working directory: {os.getcwd()}")
    st.stop()

try:
    from book_chat_agent import RestaurantChatAgent, HumanMessage, AIMessage, get_state, save_state, update_status
    from book_agentgraph import BookAgentGraph
except ImportError as e:
    st.error(f"Import error: {e}")
    st.error(f"Backend path: {backend_path}")
    st.error(f"Current working directory: {os.getcwd()}")
    st.error(f"Python path: {sys.path}")
    st.stop()
finally:
    # Restore original working directory
    os.chdir(original_cwd)

# Page configuration
st.set_page_config(
    page_title="Restaurant Booking Assistant",
    page_icon="🍽️",
    layout="wide"
)

# Custom theme to change red focus colors to white
st.markdown("""
<style>
    /* Direct override of Streamlit's red focus colors */
    .stTextInput > div > div > input:focus,
    .stTextInput > div > div > input:focus-within,
    .stTextInput > div > div > input:focus-visible,
    .stButton > button:focus,
    .stButton > button:focus-within,
    .stButton > button:focus-visible,
    .stForm > div > div > div > div > input:focus,
    .stForm > div > div > div > div > input:focus-within,
    .stForm > div > div > div > div > input:focus-visible {
        border-color: rgba(255, 255, 255, 0.8) !important;
        box-shadow: 0 0 0 2px rgba(255, 255, 255, 0.3) !important;
        outline: none !important;
    }
    
    /* Override any red colors in Streamlit */
    [style*="border-color: rgb(255, 0, 0)"],
    [style*="border-color: red"],
    [style*="box-shadow: 0 0 0 2px rgb(255, 0, 0)"],
    [style*="box-shadow: 0 0 0 2px red"] {
        border-color: rgba(255, 255, 255, 0.8) !important;
        box-shadow: 0 0 0 2px rgba(255, 255, 255, 0.3) !important;
    }
</style>
""", unsafe_allow_html=True)

# Custom CSS for better styling
st.markdown("""
<style>
    /* Dark futuristic background */
    .main {
        background: linear-gradient(135deg, #0a0a0a, #1a1a2e, #16213e);
        color: white;
    }
    
    /* Sidebar styling */
    .css-1d391kg {
        background: linear-gradient(180deg, #1a1a2e, #16213e);
        border-right: 1px solid rgba(255, 255, 255, 0.1);
    }
    
    .chat-message {
        padding: 1.5rem;
        margin-bottom: 1.5rem;
        display: flex;
        flex-direction: column;
        position: relative;
        overflow: hidden;
    }
    
    .chat-message::before {
        content: '';
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        bottom: 0;
        background: linear-gradient(45deg, transparent, rgba(255, 255, 255, 0.05), transparent);
        pointer-events: none;
    }
    .user-message {
        background: linear-gradient(135deg, rgba(25, 118, 210, 0.8), rgba(21, 101, 192, 0.6));
        backdrop-filter: blur(10px);
        border: 1px solid rgba(255, 255, 255, 0.2);
        border-left: 4px solid #1565c0;
        color: white;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
        border-radius: 15px;
    }
    .assistant-message {
        background: linear-gradient(135deg, rgba(123, 31, 162, 0.8), rgba(106, 27, 154, 0.6));
        backdrop-filter: blur(10px);
        border: 1px solid rgba(255, 255, 255, 0.2);
        border-left: 4px solid #6a1b9a;
        color: white;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
        border-radius: 15px;
    }
    .stTextInput > div > div > input {
        border-radius: 20px;
        border: 1px solid rgba(255, 255, 255, 0.2) !important;
        background: rgba(255, 255, 255, 0.1) !important;
        color: white !important;
        backdrop-filter: blur(10px);
    }
    
    .stTextInput > div > div > input:focus {
        border: 1px solid rgba(255, 255, 255, 0.8) !important;
        box-shadow: 0 0 15px rgba(255, 255, 255, 0.3) !important;
        outline: none !important;
    }
    .stButton > button {
        border-radius: 25px;
        background: linear-gradient(135deg, rgba(0, 150, 136, 0.95), rgba(0, 121, 107, 0.9));
        backdrop-filter: blur(10px);
        color: white;
        border: 1px solid rgba(255, 255, 255, 0.4);
        padding: 0.8rem 2rem;
        font-weight: 600;
        font-size: 1.1rem;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
        transition: all 0.3s ease;
        position: relative;
        overflow: hidden;
    }
    
    .stButton > button::before {
        content: '';
        position: absolute;
        top: 0;
        left: -100%;
        width: 100%;
        height: 100%;
        background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.2), transparent);
        transition: left 0.5s;
    }
    
    .stButton > button:hover {
        background: linear-gradient(135deg, rgba(0, 150, 136, 1), rgba(0, 121, 107, 1));
        transform: translateY(-2px);
        box-shadow: 0 12px 40px rgba(0, 0, 0, 0.4);
    }
    
    .stButton > button:hover::before {
        left: 100%;
    }
    
    .stButton > button:active {
        transform: translateY(0);
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.3);
    }
    
    .stButton > button:focus {
        outline: none !important;
        border: 1px solid rgba(255, 255, 255, 0.6) !important;
        box-shadow: 0 0 15px rgba(255, 255, 255, 0.2) !important;
    }
</style>
""", unsafe_allow_html=True)

def initialize_session_state():
    """Initialize session state variables."""
    if 'messages' not in st.session_state:
        st.session_state.messages = []
    if 'agent' not in st.session_state:
        st.session_state.agent = BookAgentGraph("streamlit_user")
    if 'conversation_started' not in st.session_state:
        st.session_state.conversation_started = False
    if 'reservation_complete' not in st.session_state:
        st.session_state.reservation_complete = False

def reset_conversation():
    """Reset the conversation and clear all state."""
    st.session_state.messages = []
    st.session_state.conversation_started = False
    st.session_state.reservation_complete = False
    if hasattr(st.session_state, 'last_result'):
        st.session_state.last_result = None

def display_messages():
    """Display all messages in the chat interface."""
    for message in st.session_state.messages:
        if message["role"] == "user":
            st.markdown(f"""
            <div class="chat-message user-message">
                <strong>You:</strong> {message["content"]}
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown(f"""
            <div class="chat-message assistant-message">
                <strong>Assistant:</strong> {message["content"]}
            </div>
            """, unsafe_allow_html=True)

def process_user_input(user_input):
    """Process user input and get agent response."""
    if not user_input.strip():
        return
    
    # Add user message to session state
    st.session_state.messages.append({"role": "user", "content": user_input})
    
    # Use the agent graph for complete workflow
    with st.spinner("Processing your request through the complete booking workflow..."):
        result = st.session_state.agent.invoke(user_input)
    
    # Store the result for display
    st.session_state.last_result = result
    
    # Get the final response from the agent graph
    final_response = st.session_state.agent.get_final_response(result)
    
    # Add assistant response to session state
    st.session_state.messages.append({"role": "assistant", "content": final_response})
    
    # Check if the complete workflow is finished
    if result.get("analysis_completed") or result.get("final_recommendation"):
        st.session_state.reservation_complete = True

def display_reservation_info():
    """Display the completed reservation information."""
    # Get the last result from the agent graph
    if hasattr(st.session_state, 'last_result') and st.session_state.last_result:
        result = st.session_state.last_result
        
        st.success("🎉 Complete Booking Workflow Finished!")
        
        # Display reservation info if available
        if result.get("reservation_info"):
            reservation = result["reservation_info"]
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("### Reservation Details")
                st.write(f"**Name:** {reservation.user_name}")
                st.write(f"**Phone:** {reservation.phone_number}")
                st.write(f"**Date:** {reservation.date}")
            
            with col2:
                st.write(f"**Time:** {reservation.time}")
                st.write(f"**Number of People:** {reservation.number_of_people}")
                st.write(f"**Restaurant:** {reservation.restaurant_name}")
                st.write(f"**Special Occasion:** {reservation.special_occasion}")
        
        # Display workflow progress
        st.markdown("### Workflow Progress")
        st.write(f"**Restaurant Found:** {result.get('restaurant_found', False)}")
        st.write(f"**Call Status:** {result.get('call_status', 'Not attempted')}")
        st.write(f"**Analysis Completed:** {result.get('analysis_completed', False)}")
        
        # Display final recommendation
        if result.get("final_recommendation"):
            st.markdown("### Final Recommendation")
            st.info(result["final_recommendation"])

def main():
    """Main application function."""
    initialize_session_state()
    
    # Header
    st.title("🍽️ Restaurant Booking Assistant")
    st.markdown("Welcome! I'm here to help you make a restaurant reservation. Please provide the following information:")
    st.markdown("- Your name")
    st.markdown("- Phone number")
    st.markdown("- Date and time")
    st.markdown("- Number of people")
    st.markdown("- Special occasion (if any)")
    
    # Sidebar for controls
    with st.sidebar:
        st.header("Controls")
        
        if st.button("🔄 Reset Conversation", use_container_width=True):
            reset_conversation()
            st.rerun()
        
        st.markdown("---")
        
        # Display current state information
        st.subheader("Current State")
        st.write(f"**Messages:** {len(st.session_state.messages)}")
        
        if hasattr(st.session_state, 'last_result') and st.session_state.last_result:
            result = st.session_state.last_result
            st.write(f"**Status:** {result.get('status', 'Not started')}")
            st.write(f"**Restaurant Found:** {result.get('restaurant_found', False)}")
            st.write(f"**Call Status:** {result.get('call_status', 'Not attempted')}")
            st.write(f"**Analysis Completed:** {result.get('analysis_completed', False)}")
        
        if st.session_state.reservation_complete:
            st.success("✅ Complete Workflow Finished")
    
    # Main chat interface
    if not st.session_state.reservation_complete:
        # Display existing messages
        display_messages()
        
        # Input area
        st.markdown("---")
        
        # Use form for reliable Enter key detection
        with st.form(key="message_form", clear_on_submit=True):
            user_input = st.text_input(
                "Type your message here:",
                placeholder="e.g., My name is John Smith",
                key="user_input"
            )
            
            submit_button = st.form_submit_button("Send", use_container_width=True)
            
            # Process input when form is submitted (Enter key or Send button)
            if submit_button and user_input:
                process_user_input(user_input)
                st.rerun()
        

    
    else:
        # Display reservation completion
        display_reservation_info()
        
        # Option to start new conversation
        if st.button("Start New Reservation", use_container_width=True):
            reset_conversation()
            st.rerun()

if __name__ == "__main__":
    main() 