from pydantic_settings import BaseSettings
from pydantic import field_validator
from typing import List
import logging
from app.core.secrets import get_api_key

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    # API Settings
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "Whisper-AI-chatbot"

    # AWS Settings
    AWS_REGION: str = "ap-southeast-2"

    # CORS Settings - More permissive for development and production
    ALLOWED_ORIGINS: List[str] = [
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ]
    
    # Additional CORS origins from environment (for production ALB URLs)
    ADDITIONAL_CORS_ORIGINS: str = ""

    # Groq Settings
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "meta-llama/llama-4-scout-17b-16e-instruct"

    # Anthropic Settings
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "claude-3-5-sonnet-20241022"

    # OpenAI Settings
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o"

    # STT (Speech-to-Text) Settings
    STT_PROVIDER: str = "openai"  # "openai" or "groq"
    OPENAI_WHISPER_MODEL: str = "whisper-1"
    GROQ_WHISPER_MODEL: str = "whisper-large-v3"
    STT_LANGUAGE: str = "en"  # Default language for transcription
    TRANSCRIBE_API_URL: str = "http://localhost:8000/api/v1/transcribe"  # Transcription API endpoint (defaults to localhost for same-container calls)

    # Audio Debug Settings (for local testing only)
    SAVE_AUDIO_DEBUG: bool = False  # Set to True to save audio files locally

    # LLM Analysis Settings
    LLM_ANALYSIS_CHUNK_SIZE: int = 4  # Number of messages to analyze per chunk (0 = analyze entire conversation)

    # Database Settings
    DATABASE_URL: str = "sqlite:///./chatbot.db"

    # Langfuse Settings (optional)
    LANGFUSE_PUBLIC_KEY: str = ""
    LANGFUSE_SECRET_KEY: str = ""
    LANGFUSE_HOST: str = ""
  
    # Twilio Sandbox Settings
    TWILIO_ACCOUNT_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_SANDBOX_NUMBER: str = ""
    TWILIO_WEBHOOK_URL: str = "https://backend.heywhisper.net"
    TWILIO_API_KEY: str = ""
    TWILIO_API_SECRET: str = ""
    TWILIO_TWIML_APP_SID: str = ""
    NGROK_HOST: str = "backend.heywhisper.net"

    class Config:
        env_file = ".env"
        case_sensitive = True

    @field_validator("GROQ_API_KEY")
    @classmethod
    def validate_groq_key(cls, v: str) -> str:
        if not v:
            logger.warning("GROQ_API_KEY is not set - Groq service will not work")
        return v

    @field_validator("ANTHROPIC_API_KEY")
    @classmethod
    def validate_anthropic_key(cls, v: str) -> str:
        if not v:
            logger.warning("ANTHROPIC_API_KEY is not set - Anthropic service will not work")
        return v
    
    def get_all_cors_origins(self) -> List[str]:
        """Get all CORS origins including additional ones from environment"""
        origins = self.ALLOWED_ORIGINS.copy()
        
        # Add additional origins from environment variable
        if self.ADDITIONAL_CORS_ORIGINS:
            additional = [origin.strip() for origin in self.ADDITIONAL_CORS_ORIGINS.split(",") if origin.strip()]
            origins.extend(additional)
        
        return origins

    @field_validator("OPENAI_API_KEY")
    @classmethod
    def validate_openai_key(cls, v: str) -> str:
        if not v:
            logger.warning("OPENAI_API_KEY is not set - OpenAI service will not work")
        return v

    @field_validator("TWILIO_ACCOUNT_SID")
    @classmethod
    def validate_twilio_sid(cls, v: str) -> str:
        if not v:
            logger.warning("TWILIO_ACCOUNT_SID is not set - Twilio service will not work")
        return v

    @field_validator("TWILIO_AUTH_TOKEN")
    @classmethod
    def validate_twilio_token(cls, v: str) -> str:
        if not v:
            logger.warning("TWILIO_AUTH_TOKEN is not set - Twilio service will not work")
        return v

    @field_validator("TWILIO_API_KEY", "TWILIO_API_SECRET", "TWILIO_TWIML_APP_SID")
    @classmethod
    def validate_twilio_strings(cls, v) -> str:
        # Handle tuple input (from environment variables)
        if isinstance(v, tuple):
            v = v[0] if v else ""
        # Ensure it's a string
        v = str(v) if v else ""
        if not v:
            logger.warning(f"Twilio setting is not set - Twilio service may not work fully")
        return v


# Initialize settings with environment variables from .env
settings = Settings()

# Override API keys with AWS Secrets Manager values if running on ECS Fargate
# This happens after Pydantic loads from .env, so local development still works
if not settings.GROQ_API_KEY:
    settings.GROQ_API_KEY = get_api_key("GROQ_API_KEY", secret_name="poc/groq/key", aws_region=settings.AWS_REGION)

if not settings.ANTHROPIC_API_KEY:
    settings.ANTHROPIC_API_KEY = get_api_key("ANTHROPIC_API_KEY", secret_name="poc/anthropic/key", aws_region=settings.AWS_REGION)

if not settings.OPENAI_API_KEY:
    settings.OPENAI_API_KEY = get_api_key("OPENAI_API_KEY", aws_region=settings.AWS_REGION)

if not settings.TWILIO_ACCOUNT_SID: 
    settings.TWILIO_ACCOUNT_SID = get_api_key("TWILIO_ACCOUNT_SID", secret_name="poc/twilio/sid", aws_region=settings.AWS_REGION)

if not settings.TWILIO_AUTH_TOKEN:
    settings.TWILIO_AUTH_TOKEN = get_api_key("TWILIO_AUTH_TOKEN", secret_name="poc/twilio/token", aws_region=settings.AWS_REGION)

if not settings.TWILIO_API_KEY:
    settings.TWILIO_API_KEY = get_api_key("TWILIO_API_KEY", secret_name="poc/twilio/api_key", aws_region=settings.AWS_REGION)

if not settings.TWILIO_API_SECRET:
    settings.TWILIO_API_SECRET = get_api_key("TWILIO_API_SECRET", secret_name="poc/twilio/api_secret", aws_region=settings.AWS_REGION)

if not settings.TWILIO_TWIML_APP_SID:
    settings.TWILIO_TWIML_APP_SID = get_api_key("TWILIO_TWIML_APP_SID", secret_name="poc/twilio/twiml_app_sid", aws_region=settings.AWS_REGION)

if not settings.TWILIO_SANDBOX_NUMBER:
    settings.TWILIO_SANDBOX_NUMBER = get_api_key("TWILIO_SANDBOX_NUMBER", secret_name="poc/twilio/sandbox_number", aws_region=settings.AWS_REGION)
