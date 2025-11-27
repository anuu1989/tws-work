from fastapi.testclient import TestClient
from unittest.mock import Mock, patch, AsyncMock
from app.main import app

client = TestClient(app)

def test_chat_request_with_missing_model_provider():
    """Test that missing 'model_provider' field is rejected"""
    response = client.post(
        "/api/v1/chat",
        json={
            "conversation": [{"role": "customer", "content": "Hello"}],
            "conversation_id": "test-123"
            # model_provider is missing
        }
    )

    assert response.status_code == 422
    error_detail = response.json()["detail"][0]
    assert "missing" in error_detail["type"]


def test_chat_request_with_invalid_provider():
    """Test that invalid provider names are rejected"""
    response = client.post(
        "/api/v1/chat",
        json={
            "conversation": [{"role": "customer", "content": "Hello"}],
            "conversation_id": "test-123",
            "model_provider": "bedrock"  # Invalid provider
        }
    )

    assert response.status_code == 422
    error_detail = response.json()["detail"][0]
    assert "Invalid model provider" in error_detail["msg"]
    assert "bedrock" in error_detail["msg"]


def test_chat_request_with_valid_single_provider():
    """Test that single valid provider is accepted"""
    with patch("app.api.chat.conversation_service") as mock_conv, \
         patch("app.api.chat.ai_assistant_response") as mock_ai:

        # Mock conversation service
        mock_conv.conversation_exists.return_value = False
        mock_conv.create_conversation_with_id.return_value = None
        mock_conv.add_message.return_value = None
        mock_conv.get_messages_for_llm.return_value = [{"role": "customer", "content": "Hello"}]

        # Mock AI assistant response
        mock_ai.return_value = {
            "groq_response": {
                "model": "groq/llama-test",
                "response": "Test response",
                "analysis": None,
                "usage": {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30},
                "latency_ms": 100.0
            }
        }

        response = client.post(
            "/api/v1/chat",
            json={
                "conversation": [{"role": "customer", "content": "Hello"}],
                "conversation_id": "test-123",
                "model_provider": "groq"
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert data["model"] == "groq/llama-test"
        assert data["response"] == "Test response"
        assert data["conversation_id"] == "test-123"
        assert data["usage"]["prompt_tokens"] == 10


def test_chat_request_with_anthropic_provider():
    """Test that anthropic provider works"""
    with patch("app.api.chat.conversation_service") as mock_conv, \
         patch("app.api.chat.ai_assistant_response") as mock_ai:

        # Mock conversation service
        mock_conv.conversation_exists.return_value = False
        mock_conv.create_conversation_with_id.return_value = None
        mock_conv.add_message.return_value = None
        mock_conv.get_messages_for_llm.return_value = [{"role": "customer", "content": "Hello"}]

        # Mock AI assistant response
        mock_ai.return_value = {
            "anthropic_response": {
                "model": "anthropic/claude-test",
                "response": "Anthropic response",
                "analysis": None,
                "usage": {"input_tokens": 10, "output_tokens": 20},
                "latency_ms": 150.0
            }
        }

        response = client.post(
            "/api/v1/chat",
            json={
                "conversation": [{"role": "customer", "content": "Hello"}],
                "conversation_id": "test-123",
                "model_provider": "anthropic"
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert data["model"] == "anthropic/claude-test"
        assert data["response"] == "Anthropic response"
        assert data["conversation_id"] == "test-123"


def test_chat_request_with_case_sensitive_providers():
    """Test that provider names are case-sensitive"""
    response = client.post(
        "/api/v1/chat",
        json={
            "conversation": [{"role": "customer", "content": "Hello"}],
            "conversation_id": "test-123",
            "model_provider": "Anthropic"  # Wrong case
        }
    )

    assert response.status_code == 422
    error_detail = response.json()["detail"][0]
    assert "Invalid model provider" in error_detail["msg"]


def test_chat_request_with_multiple_conversation_messages():
    """Test that multiple messages in conversation are accepted"""
    with patch("app.api.chat.conversation_service") as mock_conv, \
         patch("app.api.chat.ai_assistant_response") as mock_ai:

        # Mock conversation service
        mock_conv.conversation_exists.return_value = False
        mock_conv.create_conversation_with_id.return_value = None
        mock_conv.add_message.return_value = None
        mock_conv.get_messages_for_llm.return_value = [
            {"role": "customer", "content": "Hi this is John"},
            {"role": "agent", "content": "Hello John, how can I help you?"},
            {"role": "customer", "content": "I have sent $10,000"}
        ]

        # Mock AI assistant response
        mock_ai.return_value = {
            "groq_response": {
                "model": "groq/llama-test",
                "response": "Test response",
                "analysis": None,
                "usage": {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30},
                "latency_ms": 100.0
            }
        }

        response = client.post(
            "/api/v1/chat",
            json={
                "conversation": [
                    {"role": "customer", "content": "Hi this is John"},
                    {"role": "agent", "content": "Hello John, how can I help you?"},
                    {"role": "customer", "content": "I have sent $10,000"}
                ],
                "conversation_id": "test-123",
                "model_provider": "groq"
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert data["model"] == "groq/llama-test"
        assert data["response"] == "Test response"


def test_chat_preserves_conversation_history_across_calls():
    """Test that conversation history persists across multiple API calls"""
    with patch("app.api.chat.conversation_service") as mock_conv, \
         patch("app.api.chat.ai_assistant_response") as mock_ai:

        # Mock conversation service for first call
        mock_conv.conversation_exists.return_value = False
        mock_conv.create_conversation_with_id.return_value = None
        mock_conv.add_message.return_value = None

        # First call - return only the first message
        mock_conv.get_messages_for_llm.return_value = [
            {"role": "customer", "content": "Hello"}
        ]

        # Mock AI assistant response
        mock_ai.return_value = {
            "groq_response": {
                "model": "groq/llama-test",
                "response": "Hi there!",
                "analysis": None,
                "usage": {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30},
                "latency_ms": 100.0
            }
        }

        # First API call
        response1 = client.post(
            "/api/v1/chat",
            json={
                "conversation": [{"role": "customer", "content": "Hello"}],
                "conversation_id": "test-persistent",
                "model_provider": "groq"
            }
        )

        assert response1.status_code == 200

        # Now simulate second call - conversation exists and has full history
        mock_conv.conversation_exists.return_value = True
        mock_conv.get_messages_for_llm.return_value = [
            {"role": "customer", "content": "Hello"},
            {"role": "assistant", "content": "Hi there!"},
            {"role": "customer", "content": "I need help"}
        ]

        # Second API call with new message
        response2 = client.post(
            "/api/v1/chat",
            json={
                "conversation": [{"role": "customer", "content": "I need help"}],
                "conversation_id": "test-persistent",
                "model_provider": "groq"
            }
        )

        assert response2.status_code == 200

        # Verify that get_messages_for_llm was called to retrieve full history
        assert mock_conv.get_messages_for_llm.called
        assert mock_conv.get_messages_for_llm.call_count == 2


def test_chat_response_includes_analysis():
    """Test that analysis fields are included when present"""
    with patch("app.api.chat.conversation_service") as mock_conv, \
         patch("app.api.chat.ai_assistant_response") as mock_ai:

        # Mock conversation service
        mock_conv.conversation_exists.return_value = False
        mock_conv.create_conversation_with_id.return_value = None
        mock_conv.add_message.return_value = None
        mock_conv.get_messages_for_llm.return_value = [{"role": "customer", "content": "I need a loan"}]

        # Mock AI assistant response with analysis (using new keyword format)
        mock_ai.return_value = {
            "groq_response": {
                "model": "groq/llama-test",
                "response": "I can help you with a loan application",
                "analysis": {
                    "keywords": [
                        {"keyword": "loan", "confidence": 0.9, "category": "action"},
                        {"keyword": "financial assistance", "confidence": 0.8, "category": "action"}
                    ],
                    "conversation_summary": "Customer inquiring about loan options"
                },
                "usage": {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30},
                "latency_ms": 100.0
            }
        }

        response = client.post(
            "/api/v1/chat",
            json={
                "conversation": [{"role": "customer", "content": "I need a loan"}],
                "conversation_id": "test-analysis",
                "model_provider": "groq"
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["keywords"]) == 2
        assert data["keywords"][0]["keyword"] == "loan"
        assert data["keywords"][1]["keyword"] == "financial assistance"
        assert data["conversation_summary"] == "Customer inquiring about loan options"

def test_chat_response_includes_new_analysis_fields():
    """Test that new analysis fields (intent, emotions, recommended_actions) are included when present"""
    with patch("app.api.chat.conversation_service") as mock_conv, \
         patch("app.api.chat.ai_assistant_response") as mock_ai:

        # Mock conversation service
        mock_conv.conversation_exists.return_value = False
        mock_conv.create_conversation_with_id.return_value = None
        mock_conv.add_message.return_value = None
        mock_conv.get_messages_for_llm.return_value = [
            {"role": "customer", "content": "I lost my job and can't pay my mortgage"}
        ]

        # Mock AI assistant response with comprehensive analysis (using new keyword format)
        mock_ai.return_value = {
            "anthropic_response": {
                "model": "anthropic/claude-test",
                "response": "I understand you're facing financial difficulties",
                "analysis": {
                    "keywords": [
                        {"keyword": "job loss", "confidence": 0.95, "category": "life_event"},
                        {"keyword": "mortgage", "confidence": 0.9, "category": "financial_distress"},
                        {"keyword": "payment difficulty", "confidence": 0.9, "category": "financial_distress"}
                    ],
                    "conversation_summary": "Customer experiencing financial hardship due to unemployment",
                    "intent": "payment extension request",
                    "emotions": [
                        {"detected_emotion": "anxious", "intensity": "high"},
                        {"detected_emotion": "worried", "intensity": "high"}
                    ],
                    "recommended_actions": [
                        {"action": "check consent", "is_completed_by_agent": False},
                        {"action": "verify employment status", "is_completed_by_agent": False},
                        {"action": "discuss payment plan options", "is_completed_by_agent": False}
                    ]
                },
                "usage": {"input_tokens": 15, "output_tokens": 25},
                "latency_ms": 150.0
            }
        }

        response = client.post(
            "/api/v1/chat",
            json={
                "conversation": [{"role": "customer", "content": "I lost my job and can't pay my mortgage"}],
                "conversation_id": "test-full-analysis",
                "model_provider": "anthropic"
            }
        )

        assert response.status_code == 200
        data = response.json()

        # Check basic response fields
        assert data["model"] == "anthropic/claude-test"
        assert data["response"] == "I understand you're facing financial difficulties"

        # Check analysis fields
        assert len(data["keywords"]) == 3
        assert data["keywords"][0]["keyword"] == "job loss"
        assert data["keywords"][1]["keyword"] == "mortgage"
        assert data["keywords"][2]["keyword"] == "payment difficulty"
        assert data["conversation_summary"] == "Customer experiencing financial hardship due to unemployment"
        assert data["intent"] == "payment extension request"

        # Check emotions
        assert len(data["emotions"]) == 2
        assert data["emotions"][0]["detected_emotion"] == "anxious"
        assert data["emotions"][0]["intensity"] == "high"
        assert data["emotions"][1]["detected_emotion"] == "worried"
        assert data["emotions"][1]["intensity"] == "high"

        # Check recommended actions
        assert len(data["recommended_actions"]) == 3
        assert data["recommended_actions"][0]["action"] == "check consent"
        assert data["recommended_actions"][0]["is_completed_by_agent"] == False
        assert data["recommended_actions"][1]["action"] == "verify employment status"
        assert data["recommended_actions"][1]["is_completed_by_agent"] == False
        assert data["recommended_actions"][2]["action"] == "discuss payment plan options"
        assert data["recommended_actions"][2]["is_completed_by_agent"] == False


# Domain Parameter Tests


def test_chat_request_defaults_to_bank_domain():
    """Test that domain defaults to 'bank' when not specified"""
    with patch("app.api.chat.conversation_service") as mock_conv, \
         patch("app.api.chat.ai_assistant_response") as mock_ai:

        # Mock conversation service
        mock_conv.conversation_exists.return_value = False
        mock_conv.create_conversation_with_id.return_value = None
        mock_conv.add_message.return_value = None
        mock_conv.get_messages_for_llm.return_value = [{"role": "customer", "content": "Hello"}]

        # Mock AI assistant response
        mock_ai.return_value = {
            "groq_response": {
                "model": "groq/llama-test",
                "response": "Test response",
                "analysis": None,
                "usage": {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30},
                "latency_ms": 100.0
            }
        }

        response = client.post(
            "/api/v1/chat",
            json={
                "conversation": [{"role": "customer", "content": "Hello"}],
                "conversation_id": "test-123",
                "model_provider": "groq"
                # domain is not specified - should default to "bank"
            }
        )

        assert response.status_code == 200
        # Verify that ai_assistant_response was called with domain="bank" (default)
        mock_ai.assert_called_once()
        call_args = mock_ai.call_args
        assert call_args.kwargs["domain"] == "bank"


def test_chat_request_with_bank_domain():
    """Test that 'bank' domain is accepted and passed correctly"""
    with patch("app.api.chat.conversation_service") as mock_conv, \
         patch("app.api.chat.ai_assistant_response") as mock_ai:

        # Mock conversation service
        mock_conv.conversation_exists.return_value = False
        mock_conv.create_conversation_with_id.return_value = None
        mock_conv.add_message.return_value = None
        mock_conv.get_messages_for_llm.return_value = [{"role": "customer", "content": "Hello"}]

        # Mock AI assistant response
        mock_ai.return_value = {
            "groq_response": {
                "model": "groq/llama-test",
                "response": "Bank response",
                "analysis": None,
                "usage": {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30},
                "latency_ms": 100.0
            }
        }

        response = client.post(
            "/api/v1/chat",
            json={
                "conversation": [{"role": "customer", "content": "Hello"}],
                "conversation_id": "test-123",
                "model_provider": "groq",
                "domain": "bank"
            }
        )

        assert response.status_code == 200
        # Verify that ai_assistant_response was called with correct domain
        mock_ai.assert_called_once()
        call_args = mock_ai.call_args
        assert call_args.kwargs["domain"] == "bank"


def test_chat_request_with_public_domain():
    """Test that 'public' domain is accepted and passed correctly"""
    with patch("app.api.chat.conversation_service") as mock_conv, \
         patch("app.api.chat.ai_assistant_response") as mock_ai:

        # Mock conversation service
        mock_conv.conversation_exists.return_value = False
        mock_conv.create_conversation_with_id.return_value = None
        mock_conv.add_message.return_value = None
        mock_conv.get_messages_for_llm.return_value = [{"role": "customer", "content": "Hello"}]

        # Mock AI assistant response
        mock_ai.return_value = {
            "groq_response": {
                "model": "groq/llama-test",
                "response": "Public sector response",
                "analysis": None,
                "usage": {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30},
                "latency_ms": 100.0
            }
        }

        response = client.post(
            "/api/v1/chat",
            json={
                "conversation": [{"role": "customer", "content": "Hello"}],
                "conversation_id": "test-123",
                "model_provider": "groq",
                "domain": "public"
            }
        )

        assert response.status_code == 200
        # Verify that ai_assistant_response was called with correct domain
        mock_ai.assert_called_once()
        call_args = mock_ai.call_args
        assert call_args.kwargs["domain"] == "public"


def test_chat_request_with_invalid_domain():
    """Test that invalid domain names are rejected"""
    response = client.post(
        "/api/v1/chat",
        json={
            "conversation": [{"role": "customer", "content": "Hello"}],
            "conversation_id": "test-123",
            "model_provider": "groq",
            "domain": "invalid_domain"  # Invalid domain
        }
    )

    assert response.status_code == 422
    error_detail = response.json()["detail"][0]
    assert "Invalid domain" in error_detail["msg"]
    assert "invalid_domain" in error_detail["msg"]
