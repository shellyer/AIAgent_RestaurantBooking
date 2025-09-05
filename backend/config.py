class Config:
    """Configuration class for the restaurant booking system."""
    
    # OpenAI Model configurations
    CHAT_MODEL = "gpt-4o-mini"  # For chat interactions
    VOICE_MODEL = "gpt-4o"      # For voice interactions
    ANALYST_MODEL = "gpt-4o"    # For analysis tasks
    PLANNER_MODEL = "gpt-4o"    # For strategy planning
    
    # Firebase configuration
    FIREBASE_CREDENTIALS_PATH = "firebase_adminsdk.json"
    
    # Application settings
    DEFAULT_TEMPERATURE = 0.7
    MAX_TOKENS = 4000 