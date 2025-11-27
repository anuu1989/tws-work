from typing import List, Dict, Optional, Any
from datetime import datetime
import uuid


class ConversationService:
    """Service to manage conversation history and recommended actions"""

    def __init__(self) -> None:
        # In-memory storage for now (can be replaced with database later)
        self.conversations: Dict[str, List[Dict[str, Any]]] = {}
        # Store recommended actions per conversation
        self.recommended_actions: Dict[str, List[Dict[str, Any]]] = {}

    def create_conversation(self) -> str:
        """Create a new conversation and return its ID"""
        conversation_id = str(uuid.uuid4())
        self.conversations[conversation_id] = []
        return conversation_id

    def create_conversation_with_id(self, conversation_id: str) -> None:
        """Create a conversation with a specific ID"""
        if conversation_id not in self.conversations:
            self.conversations[conversation_id] = []

    def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        timestamp: Optional[datetime] = None
    ) -> None:
        """Add a message to a conversation"""
        if conversation_id not in self.conversations:
            self.conversations[conversation_id] = []

        message: Dict[str, Any] = {
            "role": role,
            "content": content,
            "timestamp": timestamp or datetime.now()
        }
        self.conversations[conversation_id].append(message)

    def get_conversation(self, conversation_id: str) -> List[Dict[str, Any]]:
        """Get all messages in a conversation"""
        return self.conversations.get(conversation_id, [])

    def get_messages_for_llm(self, conversation_id: str) -> List[Dict[str, str]]:
        """
        Get messages formatted for LLM APIs (without timestamps)
        Returns format: [{"role": "user", "content": "..."}, ...]
        """
        conversation = self.get_conversation(conversation_id)
        return [
            {"role": msg["role"], "content": msg["content"]}
            for msg in conversation
        ]

    def clear_conversation(self, conversation_id: str) -> None:
        """Clear a conversation"""
        if conversation_id in self.conversations:
            self.conversations[conversation_id] = []

    def conversation_exists(self, conversation_id: str) -> bool:
        """Check if a conversation exists"""
        return conversation_id in self.conversations

    def set_recommended_actions(
        self,
        conversation_id: str,
        actions: List[Dict[str, Any]]
    ) -> None:
        """Store or update recommended actions for a conversation"""
        if conversation_id not in self.conversations:
            self.create_conversation_with_id(conversation_id)
        self.recommended_actions[conversation_id] = actions

    def get_recommended_actions(self, conversation_id: str) -> List[Dict[str, Any]]:
        """Get recommended actions for a conversation"""
        return self.recommended_actions.get(conversation_id, [])

    def clear_recommended_actions(self, conversation_id: str) -> None:
        """Clear recommended actions for a conversation"""
        if conversation_id in self.recommended_actions:
            self.recommended_actions[conversation_id] = []


# Global conversation service instance
conversation_service = ConversationService()