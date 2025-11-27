"""
Pydantic models for Chat functionality.
"""
from pydantic import BaseModel, field_validator
from typing import List, Optional, Dict, Any
from datetime import datetime


class ConversationMessage(BaseModel):
    """Message in a conversation with customer/agent roles"""
    role: str  # "customer" or "agent"
    content: str


class ChatRequest(BaseModel):
    """Request model for chat endpoint"""
    conversation: List[ConversationMessage]
    conversation_id: str
    model_provider: str  # Single provider: "anthropic", "groq", or "openai"
    domain: str = "bank"  # Domain for analysis: "bank", "public", etc. Defaults to "bank"

    @field_validator("model_provider")
    @classmethod
    def validate_provider(cls, v: str) -> str:
        valid_providers = {"anthropic", "groq", "openai"}
        if v not in valid_providers:
            raise ValueError(f"Invalid model provider: {v}. Valid options are: {', '.join(valid_providers)}")
        return v

    @field_validator("domain")
    @classmethod
    def validate_domain(cls, v: str) -> str:
        valid_domains = {"bank", "public"}
        if v not in valid_domains:
            raise ValueError(f"Invalid domain: {v}. Valid options are: {', '.join(valid_domains)}")
        return v

    class Config:
        extra = "forbid"  # Reject any extra fields not defined in the model


class KeywordData(BaseModel):
    """Detected keyword with confidence score and category"""
    keyword: str
    confidence: float  # 0-1 range
    category: str  # e.g., "financial_distress", "crisis", "action", "life_event"


class EmotionDetection(BaseModel):
    """Detected emotion with intensity"""
    detected_emotion: str
    intensity: str  # "low", "very low", "medium", "high", "very high", "critical"


class SentimentData(BaseModel):
    """Sentiment metrics for conversation analysis"""
    urgency: float  # 0-100 scale
    anxiety: float  # 0-100 scale
    cooperation: float  # 0-100 scale


class RecommendedAction(BaseModel):
    """Single recommended action with completion status"""
    action: str
    is_completed_by_agent: bool = False


class ChatResponse(BaseModel):
    """Response model for chat endpoint"""
    conversation_id: str
    timestamp: datetime
    model: str  # The model that was used (e.g., "claude-3-5-sonnet-20241022")
    response: str  # The AI assistant's response
    usage: Dict[str, Any]  # Token usage information
    latency_ms: float  # Response latency in milliseconds
    keywords: Optional[List[KeywordData]] = None  # Detected keywords with confidence (if analysis was performed)
    conversation_summary: Optional[str] = None  # Conversation summary (if analysis was performed)
    intent: Optional[str] = None  # Primary intent in 3 words or less (if analysis was performed)
    emotions: Optional[List[EmotionDetection]] = None  # Detected customer emotions with intensity (if analysis was performed)
    sentiment: Optional[SentimentData] = None  # Sentiment metrics (if analysis was performed)
    recommended_actions: Optional[List[RecommendedAction]] = None  # Recommended actions for the agent (if analysis was performed)