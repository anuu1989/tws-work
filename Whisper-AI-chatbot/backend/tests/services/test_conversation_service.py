import pytest
from datetime import datetime
from app.services.conversation_service import ConversationService


def test_create_conversation():
    """Test creating a new conversation"""
    service = ConversationService()
    conversation_id = service.create_conversation()

    assert conversation_id is not None
    assert isinstance(conversation_id, str)
    assert len(conversation_id) > 0
    assert service.conversation_exists(conversation_id)


def test_create_conversation_with_id():
    """Test creating a conversation with a specific ID"""
    service = ConversationService()
    conversation_id = "test-123"

    service.create_conversation_with_id(conversation_id)

    assert service.conversation_exists(conversation_id)
    assert service.get_conversation(conversation_id) == []


def test_create_conversation_with_id_does_not_overwrite():
    """Test that creating conversation with existing ID doesn't overwrite"""
    service = ConversationService()
    conversation_id = "test-123"

    service.create_conversation_with_id(conversation_id)
    service.add_message(conversation_id, "user", "Hello")

    # Try to create again
    service.create_conversation_with_id(conversation_id)

    # Message should still exist
    assert len(service.get_conversation(conversation_id)) == 1


def test_add_message():
    """Test adding a message to a conversation"""
    service = ConversationService()
    conversation_id = service.create_conversation()

    service.add_message(conversation_id, "user", "Hello")

    messages = service.get_conversation(conversation_id)
    assert len(messages) == 1
    assert messages[0]["role"] == "user"
    assert messages[0]["content"] == "Hello"
    assert "timestamp" in messages[0]


def test_add_message_creates_conversation_if_not_exists():
    """Test that adding message to non-existent conversation creates it"""
    service = ConversationService()
    conversation_id = "new-conversation"

    service.add_message(conversation_id, "user", "Hello")

    assert service.conversation_exists(conversation_id)
    assert len(service.get_conversation(conversation_id)) == 1


def test_add_message_with_custom_timestamp():
    """Test adding a message with a custom timestamp"""
    service = ConversationService()
    conversation_id = service.create_conversation()
    custom_time = datetime(2024, 1, 1, 12, 0, 0)

    service.add_message(conversation_id, "user", "Hello", timestamp=custom_time)

    messages = service.get_conversation(conversation_id)
    assert messages[0]["timestamp"] == custom_time


def test_add_multiple_messages():
    """Test adding multiple messages maintains order"""
    service = ConversationService()
    conversation_id = service.create_conversation()

    service.add_message(conversation_id, "user", "First")
    service.add_message(conversation_id, "assistant", "Second")
    service.add_message(conversation_id, "user", "Third")

    messages = service.get_conversation(conversation_id)
    assert len(messages) == 3
    assert messages[0]["content"] == "First"
    assert messages[1]["content"] == "Second"
    assert messages[2]["content"] == "Third"


def test_get_conversation_empty():
    """Test getting a conversation that doesn't exist returns empty list"""
    service = ConversationService()

    messages = service.get_conversation("non-existent")

    assert messages == []


def test_get_conversation_with_messages():
    """Test getting a conversation with messages"""
    service = ConversationService()
    conversation_id = service.create_conversation()

    service.add_message(conversation_id, "user", "Hello")
    service.add_message(conversation_id, "assistant", "Hi there")

    messages = service.get_conversation(conversation_id)

    assert len(messages) == 2
    assert messages[0]["role"] == "user"
    assert messages[1]["role"] == "assistant"


def test_get_messages_for_llm():
    """Test getting messages formatted for LLM (without timestamps)"""
    service = ConversationService()
    conversation_id = service.create_conversation()

    service.add_message(conversation_id, "user", "Hello")
    service.add_message(conversation_id, "assistant", "Hi there")

    llm_messages = service.get_messages_for_llm(conversation_id)

    assert len(llm_messages) == 2
    assert llm_messages[0] == {"role": "user", "content": "Hello"}
    assert llm_messages[1] == {"role": "assistant", "content": "Hi there"}
    assert "timestamp" not in llm_messages[0]
    assert "timestamp" not in llm_messages[1]


def test_get_messages_for_llm_empty():
    """Test getting LLM messages for non-existent conversation"""
    service = ConversationService()

    llm_messages = service.get_messages_for_llm("non-existent")

    assert llm_messages == []


def test_clear_conversation():
    """Test clearing a conversation"""
    service = ConversationService()
    conversation_id = service.create_conversation()

    service.add_message(conversation_id, "user", "Hello")
    service.add_message(conversation_id, "assistant", "Hi")

    assert len(service.get_conversation(conversation_id)) == 2

    service.clear_conversation(conversation_id)

    assert len(service.get_conversation(conversation_id)) == 0
    assert service.conversation_exists(conversation_id)


def test_clear_non_existent_conversation():
    """Test clearing a conversation that doesn't exist"""
    service = ConversationService()

    # Should not raise an error
    service.clear_conversation("non-existent")


def test_conversation_exists():
    """Test checking if a conversation exists"""
    service = ConversationService()
    conversation_id = service.create_conversation()

    assert service.conversation_exists(conversation_id) is True
    assert service.conversation_exists("non-existent") is False


def test_multiple_conversations_isolated():
    """Test that multiple conversations are isolated from each other"""
    service = ConversationService()

    conv1 = service.create_conversation()
    conv2 = service.create_conversation()

    service.add_message(conv1, "user", "Message 1")
    service.add_message(conv2, "user", "Message 2")

    assert len(service.get_conversation(conv1)) == 1
    assert len(service.get_conversation(conv2)) == 1
    assert service.get_conversation(conv1)[0]["content"] == "Message 1"
    assert service.get_conversation(conv2)[0]["content"] == "Message 2"


def test_global_conversation_service_instance():
    """Test that the global conversation service instance exists"""
    from app.services.conversation_service import conversation_service

    assert conversation_service is not None
    assert isinstance(conversation_service, ConversationService)