import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "wealthflow_default_secure_key_987654")
    
    # Database configuration
    # Use SQLite fallback locally if DATABASE_URL is not set
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", 
        "sqlite:///" + os.path.join(os.path.abspath(os.path.dirname(__file__)), "finance.db")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # OAuth configuration
    GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "")
    GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "")
    GOOGLE_DISCOVERY_URL = "https://accounts.google.com/.well-known/openid-configuration"
    
    # API configuration
    GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
    
    # Rate Limiter storage
    RATELIMIT_STORAGE_URI = "memory://"
