"""
Pydantic models for Speech-to-Text (STT) functionality.
"""
from pydantic import BaseModel, field_validator
from typing import Optional, Literal
from datetime import datetime


class TranscriptionRequest(BaseModel):
    """Request model for audio transcription"""
    audio_data: bytes
    channel: Literal["customer", "agent"]  # Track which audio channel this is from
    provider: Literal["openai", "groq"] = "groq"
    language: Optional[str] = None  # ISO 639-1 language code (e.g., "en", "es")

    @field_validator("provider")
    @classmethod
    def validate_provider(cls, v: str) -> str:
        valid_providers = {"openai", "groq"}
        if v not in valid_providers:
            raise ValueError(f"Invalid provider: {v}. Valid options are: {', '.join(valid_providers)}")
        return v

    @field_validator("channel")
    @classmethod
    def validate_channel(cls, v: str) -> str:
        valid_channels = {"customer", "agent"}
        if v not in valid_channels:
            raise ValueError(f"Invalid channel: {v}. Valid options are: {', '.join(valid_channels)}")
        return v

    class Config:
        extra = "forbid"  # Reject any extra fields not defined in the model


class TranscriptionResponse(BaseModel):
    """Response model for audio transcription"""
    text: str
    channel: Literal["customer", "agent"]
    provider: str
    model: str
    duration_seconds: Optional[float] = None  # Duration of audio processed
    language: Optional[str] = None  # Detected or specified language
    latency_ms: float  # Transcription latency in milliseconds
    cost_usd: float  # Cost in USD for this transcription
    timestamp: datetime

    class Config:
        extra = "forbid"


class TranscriptionError(BaseModel):
    """Error model for transcription failures"""
    error: str
    channel: Literal["customer", "agent"]
    provider: str
    timestamp: datetime