# Restaurant Booking AI System

A sophisticated multi-agent AI system for automated restaurant reservations using voice calls, chat interfaces, and intelligent decision-making.

## Project Structure

```
RestaurantBooking_public/
├── backend/                         # AI Backend System
│   ├── book_agentgraph.py           # Main workflow orchestration
│   ├── book_chat_agent.py           # Chat interface agent
│   ├── book_strategist_agent.py     # Restaurant search & strategy
│   ├── book_voice_agent.py          # Voice call agent
│   ├── book_voice_server.py         # Voice server (Twilio + OpenAI)
│   ├── book_analyst_agent.py        # Analysis & recommendations
│   ├── book_call_agent.py           # Call management agent
│   ├── config.py                    # Configuration settings
│   ├── data.csv                     # Sample restaurant data (public)
│   ├── requirements.txt             # Python dependencies
│   ├── test_*.py                    # Test files for each component
│
├── frontend/                        # User Interface
│   ├── streamlit_app.py             # Main Streamlit application
│   ├── .streamlit/                  # Streamlit configuration
│   │   └── config.toml                 # Theme & app settings
│   ├── requirements.txt             # Frontend dependencies
│
├── .gitignore                       # Git ignore rules
└── README.md                        # This file
```

## System Architecture

### **AI Agents**
- **Chat Agent**: Collects reservation information through conversation
- **Strategist Agent**: Finds restaurants and creates booking strategies  
- **Voice Agent**: Prepares and manages phone calls
- **Analyst Agent**: Analyzes call outcomes and provides confirmations

### **Core Components**
- **LangGraph Workflow**: Orchestrates multi-agent interactions
- **Voice Server**: Handles real-time phone calls with Twilio
- **Streamlit UI**: Beautiful web interface for user interactions
- **State Management**: Tracks conversation and booking progress

### **Technologies**
- **AI/ML**: OpenAI GPT, LangChain, LangGraph
- **Voice**: Twilio, WebSockets, Real-time communication
- **Backend**: FastAPI, Python async/await
- **Frontend**: Streamlit, Modern UI/UX
- **Storage**: In-memory state management (development)

## Features

- 🍽️ Interactive chat interface for restaurant reservations
- 💬 Real-time conversation with the AI agent
- 📋 Automatic collection of reservation details
- 🎨 Beautiful, responsive UI
- 🔄 Conversation reset functionality
- 📊 Real-time state monitoring

## Setup

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Set up environment variables:**
   Make sure you have a `.env` file in the backend directory with your OpenAI API key:
   ```
   OPENAI_API_KEY=your_openai_api_key_here
   ```

3. **Run the Streamlit app:**
   ```bash
   streamlit run streamlit_app.py
   ```

4. **Open your browser:**
   The app will open automatically at `http://localhost:8501`

## Usage

1. **Start a conversation:** Type your first message to begin
2. **Provide information:** The assistant will guide you through providing:
   - Your name
   - Phone number
   - Date and time
   - Number of people
   - Special occasion (if any)
3. **Complete reservation:** Once all information is collected, the reservation will be completed
4. **Reset conversation:** Use the sidebar controls to start a new conversation

## Features

- **Real-time chat:** See responses immediately
- **State monitoring:** Track conversation progress in the sidebar
- **Responsive design:** Works on desktop and mobile
- **Auto-completion:** Press Enter to send messages
- **Reset functionality:** Start fresh conversations anytime

## Frontend and Backend

Frontend (Streamlit): http://localhost:8501
Backend (Voice Server): http://localhost:8000

## Terminal for Demo 

Terminal 1: 
uvicorn backend.book_voice_server:app --host 0.0.0.0 --port 8000 

Terminal 2: 
ngrok http 8000 

Terminal 3:
curl -X POST "http://localhost:8000/call" -H "Content-Type: application/json" -d '{"to_number": "+10123456789"}'

How they work together:

Terminal 1 runs your voice server locally
Terminal 2 creates a public tunnel so Twilio can reach your local server
Terminal 3 triggers the actual phone call (you only run this when you want to make a call)

## Twillo has free account which is enough for this project.