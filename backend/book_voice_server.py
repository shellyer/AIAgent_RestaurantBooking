import os
import json
import base64
import asyncio
import websockets
from fastapi import FastAPI, WebSocket, Request, Header, HTTPException
from pydantic import BaseModel
from fastapi.responses import HTMLResponse
from twilio.rest import Client
from twilio.twiml.voice_response import VoiceResponse, Connect
from dotenv import load_dotenv

# Debug: Check if .env file exists and load it
import pathlib
current_dir = pathlib.Path(__file__).parent.parent
env_path = current_dir / '.env'
print(f"Looking for .env file at: {env_path}")
print(f".env file exists: {env_path.exists()}")

load_dotenv(env_path)

OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
TWILIO_ACCOUNT_SID = os.getenv('TWILIO_ACCOUNT_SID')
TWILIO_AUTH_TOKEN = os.getenv('TWILIO_AUTH_TOKEN')
TWILIO_PHONE_NUMBER = os.getenv('TWILIO_PHONE_NUMBER')
SERVER_ENDPOINT = os.getenv('SERVER_ENDPOINT')  # e.g. https://your-server.com

# Debug: Print the values (mask sensitive data)
print(f"TWILIO_ACCOUNT_SID: {TWILIO_ACCOUNT_SID[:10]}..." if TWILIO_ACCOUNT_SID else "NOT SET")
print(f"TWILIO_AUTH_TOKEN: {TWILIO_AUTH_TOKEN[:10]}..." if TWILIO_AUTH_TOKEN else "NOT SET")
print(f"TWILIO_PHONE_NUMBER: {TWILIO_PHONE_NUMBER}")
print(f"SERVER_ENDPOINT: {SERVER_ENDPOINT}")

app = FastAPI()
twilio_client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)

# Global variables for call management
current_call_sid = None
current_call_prompts = {}  # Store prompts for each call SID
conversation_history = []  # Store conversation history

class CallRequest(BaseModel):
    to_number: str
    system_prompt: str | None = None
    conversation_text: str | None = None

INITIAL_PROMPT = """You are a friendly and professional AI assistant making restaurant reservation calls. You will be provided with specific booking information and should use that information to make the reservation. Be polite, professional, and patient. Do not reveal your identity as an AI."""

INITIAL_CONVERSATION_TEXT = "Hello, is that the restaurant?"

def save_conversation():
    """Save conversation history to local JSON file."""
    with open("conversation_log.json", "w") as f:
        json.dump(conversation_history, f, ensure_ascii=False, indent=2)

def load_conversation():
    """Load conversation history from local JSON file."""
    global conversation_history
    try:
        with open("conversation_log.json", "r") as f:
            conversation_history = json.load(f)
    except FileNotFoundError:
        conversation_history = []

def check_call_status(call_sid: str) -> str:
    """
    Check the status of a Twilio call.
    
    Args:
        call_sid (str): The call SID
        
    Returns:
        str: Call status
    """
    try:
        call = twilio_client.calls(call_sid).fetch()
        return call.status
    except Exception as e:
        print(f"Error checking call status: {e}")
        return "unknown"

def initiate_call_with_prompt(phone_number: str, initial_prompt: str, conversation_text: str, user_id: str):
    """
    Initiate a call with specific prompts using the voice server functionality.
    
    Args:
        phone_number (str): The restaurant's phone number to call
        initial_prompt (str): The prompt for the AI voice agent
        conversation_text (str): The initial conversation text
        user_id (str): The user ID for tracking
        
    Returns:
        str: The call SID
    """
    global INITIAL_PROMPT, INITIAL_CONVERSATION_TEXT, current_call_sid
    
    # Update global variables
    print(f"🔄 BEFORE UPDATE - INITIAL_PROMPT: {INITIAL_PROMPT[:100]}...")
    print(f"🔄 BEFORE UPDATE - INITIAL_CONVERSATION_TEXT: {INITIAL_CONVERSATION_TEXT}")
    
    INITIAL_PROMPT = initial_prompt
    INITIAL_CONVERSATION_TEXT = conversation_text
    
    # Debug: Print what's being set
    print(f"✅ AFTER UPDATE - INITIAL_PROMPT: {INITIAL_PROMPT[:100]}...")
    print(f"✅ AFTER UPDATE - INITIAL_CONVERSATION_TEXT: {INITIAL_CONVERSATION_TEXT}")
    
    # Create the call
    call = twilio_client.calls.create(
        to=phone_number,
        from_=TWILIO_PHONE_NUMBER,
        url=f'{SERVER_ENDPOINT}/outgoing-call-twiml'
    )
    
    # Store the call SID for tracking
    current_call_sid = call.sid
    
    # Store the prompts for this call
    global current_call_prompts
    current_call_prompts[call.sid] = {
        "prompt": initial_prompt,
        "conversation_text": conversation_text
    }
    
    print(f"Call initiated with SID: {current_call_sid}")
    print(f"Stored prompts for call {call.sid}")
    
    return call.sid

@app.get("/")
async def index():
    return {"message": "Voice Server is running!"}

@app.post("/call")
async def make_call(request: CallRequest):
    """Initiate a call with specific prompts via HTTP API."""
    global current_call_sid, current_call_prompts
    
    # Create the call
    call = twilio_client.calls.create(
        to=request.to_number,
        from_=TWILIO_PHONE_NUMBER,
        url=f"{SERVER_ENDPOINT}/outgoing-call-twiml"
    )
    
    # Store the call SID for tracking
    current_call_sid = call.sid
    
    # Store the prompts for this specific call (if provided)
    if request.system_prompt or request.conversation_text:
        current_call_prompts[call.sid] = {
            "prompt": request.system_prompt or INITIAL_PROMPT,
            "conversation_text": request.conversation_text or INITIAL_CONVERSATION_TEXT
        }
        print(f"Stored prompts for call {call.sid}")
        print(f"  Prompt: {current_call_prompts[call.sid]['prompt'][:100]}...")
        print(f"  Conversation text: {current_call_prompts[call.sid]['conversation_text']}")
    
    print(f"Call initiated with SID: {current_call_sid}")
    
    return {"call_sid": call.sid}

@app.get("/call-status/{call_sid}")
async def get_call_status(call_sid: str):
    """Get the status of a call via HTTP API."""
    status = check_call_status(call_sid)
    return {"call_sid": call_sid, "status": status}

@app.api_route("/outgoing-call-twiml", methods=["GET", "POST"])
async def outgoing_call_twiml(request: Request):
    """TwiML for Twilio to connect the call to our websocket."""
    print(f"TwiML request - hostname: {request.url.hostname}")
    print(f"TwiML request - full URL: {request.url}")
    
    response = VoiceResponse()
    response.say("Please wait while we connect you to the AI assistant.")
    connect = Connect()
    connect.stream(url=f'wss://{request.url.hostname}/media-stream') # see def handle_media_stream(...) for details
    response.append(connect)
    return HTMLResponse(content=str(response), media_type="application/xml")

@app.websocket("/media-stream")
async def handle_media_stream(websocket: WebSocket):
    """Bridge Twilio audio to OpenAI real-time API and relay responses."""
    print("WebSocket connection established")
    await websocket.accept()
    
    try:
        async with websockets.connect(
            'wss://api.openai.com/v1/realtime?model=gpt-4o-realtime-preview-2024-10-01',
            extra_headers={
                "Authorization": f"Bearer {OPENAI_API_KEY}",
                "OpenAI-Beta": "realtime=v1"
            }
        ) as openai_ws:
            print("Connected to OpenAI Realtime API")
            
            # Get the prompts for this specific call
            call_prompts = current_call_prompts.get(current_call_sid, {
                "prompt": INITIAL_PROMPT,
                "conversation_text": INITIAL_CONVERSATION_TEXT
            })
            
            print(f"🔍 About to initialize session with:")
            print(f"   PROMPT: {call_prompts['prompt'][:200]}...")
            print(f"   CONVERSATION_TEXT: {call_prompts['conversation_text']}")
            
            await initialize_session(openai_ws, call_prompts['prompt'], call_prompts['conversation_text'])
            print("Session updated")
            
            stream_sid = None

            # Add these state variables for interruption handling
            latest_media_timestamp = 0
            last_assistant_item = None
            response_start_timestamp_twilio = None
            initial_message_completed = False  # Track if initial message is done
            
            # Add conversation history tracking
            current_ai_response_buffer = ""
            is_ai_responding = False

            async def receive_from_twilio():
                nonlocal stream_sid, latest_media_timestamp  # Add latest_media_timestamp
                async for message in websocket.iter_text():
                    try:
                        data = json.loads(message)
                        print(f"Received from Twilio: {data.get('event', 'unknown')}")
                        
                        if data.get('event') == 'start':
                            stream_sid = data['start']['streamSid']
                            print(f"Stream started: {stream_sid}")
                            response_start_timestamp_twilio = None
                            latest_media_timestamp = 0
                            last_assistant_item = None
                            initial_message_completed = False  # Reset for new call
                        elif data.get('event') == 'media':
                            latest_media_timestamp = int(data['media']['timestamp'])  # Add this line
                            await openai_ws.send(json.dumps({
                                "type": "input_audio_buffer.append",
                                "audio": data['media']['payload']
                            }))
                            print("Audio sent to OpenAI")
                        elif data.get('event') == 'mark':
                            # Mark events are not used for interruption handling anymore
                            pass
                    except Exception as e:
                        print(f"Error in receive_from_twilio: {e}")
            
            async def send_to_twilio():
                nonlocal stream_sid, last_assistant_item, response_start_timestamp_twilio, initial_message_completed, current_ai_response_buffer, is_ai_responding  # Add conversation tracking
                async for openai_message in openai_ws:
                    try:
                        response = json.loads(openai_message)
                        print(f"Received from OpenAI: {response.get('type', 'unknown')}")
                        
                        # Debug: Log all event types to understand what we're receiving
                        if response.get('type') not in ['response.audio.delta']:  # Skip audio deltas to reduce noise
                            print(f"DEBUG - Full OpenAI response: {json.dumps(response, indent=2)}")
                        
                        if response.get('type') == 'response.audio.delta' and 'delta' in response:
                            audio_payload = base64.b64encode(base64.b64decode(response['delta'])).decode('utf-8')
                            await websocket.send_json({
                                "event": "media",
                                "streamSid": stream_sid or "dummy",
                                "media": {"payload": audio_payload}
                            })
                            print("Audio sent to Twilio")
                            
                            # Add these lines for interruption handling
                            if response_start_timestamp_twilio is None:
                                response_start_timestamp_twilio = latest_media_timestamp
                            
                            if response.get('item_id'):
                                last_assistant_item = response['item_id']
                            
                            # Interruption handling without mark events
                            
                        elif response.get('type') == 'conversation.item.input_audio_transcription.completed':
                            user_text = response.get('transcript', '')
                            print(f"User said: {user_text}")
                            if user_text:
                                conversation_history.append({"role": "user", "content": user_text})
                                save_conversation()
                        elif response.get('type') == 'response.audio_transcript.done':
                            # Try to capture AI response from audio transcript
                            ai_text = response.get('transcript', '')
                            if ai_text and ai_text.strip():
                                print(f"AI audio transcript: {ai_text}")
                                conversation_history.append({"role": "assistant", "content": ai_text})
                                save_conversation()
                        elif response.get('type') == 'response.text':
                            ai_text = response.get('text', '')
                            print(f"AI text chunk: {ai_text}")
                            if ai_text:
                                # Buffer the AI response text
                                current_ai_response_buffer += ai_text
                                is_ai_responding = True
                        elif response.get('type') == 'response.done':
                            print("AI response completed")
                            # Save the complete AI response when done
                            if is_ai_responding and current_ai_response_buffer.strip():
                                print(f"AI complete response: {current_ai_response_buffer}")
                                conversation_history.append({"role": "assistant", "content": current_ai_response_buffer.strip()})
                                save_conversation()
                                # Reset buffer
                                current_ai_response_buffer = ""
                                is_ai_responding = False
                            initial_message_completed = True  # Mark initial message as completed
                        elif response.get('type') == 'error':
                            print(f"OpenAI error: {response}")
                        # Add this section for interruption detection
                        elif response.get('type') == 'input_audio_buffer.speech_started':
                            print("Speech started detected.")
                            if last_assistant_item and initial_message_completed:  # Only interrupt after initial message
                                print(f"Interrupting response with id: {last_assistant_item}")
                                await handle_speech_started_event()
                            else:
                                print("Ignoring interruption during initial message")
                    except Exception as e:
                        print(f"Error in send_to_twilio: {e}")
            
            async def handle_speech_started_event():
                """Handle interruption when the caller's speech starts."""
                nonlocal response_start_timestamp_twilio, last_assistant_item, latest_media_timestamp, stream_sid
                print("Handling speech started event.")
                if response_start_timestamp_twilio is not None:
                    elapsed_time = latest_media_timestamp - response_start_timestamp_twilio
                    print(f"Calculating elapsed time for truncation: {latest_media_timestamp} - {response_start_timestamp_twilio} = {elapsed_time}ms")

                    if last_assistant_item:
                        print(f"Truncating item with ID: {last_assistant_item}, Truncated at: {elapsed_time}ms")

                        truncate_event = {
                            "type": "conversation.item.truncate",
                            "item_id": last_assistant_item,
                            "content_index": 0,
                            "audio_end_ms": elapsed_time
                        }
                        await openai_ws.send(json.dumps(truncate_event))

                    await websocket.send_json({
                        "event": "clear",
                        "streamSid": stream_sid
                    })

                    last_assistant_item = None
                    response_start_timestamp_twilio = None

            await asyncio.gather(receive_from_twilio(), send_to_twilio())
            
            print("Call completed")
            
    except Exception as e:
        print(f"Error in websocket handler: {e}")
        raise

async def initialize_session(openai_ws, prompt=None, conversation_text=None):
    # Use provided prompts or fall back to global defaults
    session_prompt = prompt or INITIAL_PROMPT
    session_conversation_text = conversation_text or INITIAL_CONVERSATION_TEXT
    
    print(f"DEBUG: initialize_session called with PROMPT: {session_prompt[:100]}...")
    print(f"DEBUG: initialize_session called with CONVERSATION_TEXT: {session_conversation_text}")
    
    session_update = {
        "type": "session.update",
        "session": {
            "turn_detection": {"type": "server_vad"},
            "input_audio_format": "g711_ulaw",
            "output_audio_format": "g711_ulaw",
            "voice": "alloy",
            "instructions": session_prompt,
            "modalities": ["text", "audio"],
            "temperature": 0.7,
            "input_audio_transcription": {"model": "whisper-1"}
        }
    }
    await openai_ws.send(json.dumps(session_update))
    await send_initial_conversation_item(openai_ws, session_conversation_text)

async def send_initial_conversation_item(openai_ws, conversation_text=None):
    # Use provided conversation text or fall back to global default
    text_to_send = conversation_text or INITIAL_CONVERSATION_TEXT
    
    # Send initial message separately
    # This ensures proper context establishment
    initial_conversation_item = {
        "type": "conversation.item.create",
        "item": {
            "type": "message",
            "role": "assistant",
            "content": [{"type": "input_text", "text": text_to_send}]
        }
    }
    await openai_ws.send(json.dumps(initial_conversation_item))
    await openai_ws.send(json.dumps({"type": "response.create"}))
    print(f"Initial message sent: '{text_to_send}'")

# To run: uvicorn voice_server:app --host 0.0.0.0 --port 8000