"""
Unit tests for transcription API endpoints.
"""
import pytest
from unittest.mock import Mock, patch, AsyncMock
from fastapi.testclient import TestClient
from datetime import datetime
from app.main import app
from app.models.stt import TranscriptionResponse

client = TestClient(app)


@pytest.fixture
def mock_transcription_response():
    """Create a mock transcription response"""
    return TranscriptionResponse(
        text="This is a test transcription",
        channel="customer",
        provider="openai",
        model="whisper-1",
        duration_seconds=3.5,
        language="en",
        latency_ms=1234.56,
        cost_usd=0.0004,
        timestamp=datetime.now()
    )


@patch('app.api.transcribe.get_default_stt_service')
def test_transcribe_endpoint_customer_channel(mock_get_service, mock_transcription_response):
    """Test transcription endpoint with customer channel"""
    # Mock the STT service
    mock_service = Mock()
    mock_service.transcribe_audio = AsyncMock(return_value=mock_transcription_response)
    mock_get_service.return_value = mock_service

    # Create a fake audio file
    files = {"file": ("test_audio.wav", b"fake_audio_data", "audio/wav")}
    data = {"channel": "customer", "language": "en"}

    # Make request
    response = client.post("/api/v1/transcribe", files=files, data=data)

    # Assertions
    assert response.status_code == 200
    json_response = response.json()
    assert json_response["text"] == "This is a test transcription"
    assert json_response["channel"] == "customer"
    assert json_response["provider"] == "openai"
    assert json_response["model"] == "whisper-1"


@patch('app.api.transcribe.get_default_stt_service')
def test_transcribe_endpoint_agent_channel(mock_get_service, mock_transcription_response):
    """Test transcription endpoint with agent channel"""
    mock_transcription_response.channel = "agent"

    # Mock the STT service
    mock_service = Mock()
    mock_service.transcribe_audio = AsyncMock(return_value=mock_transcription_response)
    mock_get_service.return_value = mock_service

    # Create a fake audio file
    files = {"file": ("agent_audio.wav", b"fake_agent_audio", "audio/wav")}
    data = {"channel": "agent"}

    # Make request
    response = client.post("/api/v1/transcribe", files=files, data=data)

    # Assertions
    assert response.status_code == 200
    json_response = response.json()
    assert json_response["channel"] == "agent"


@patch('app.api.transcribe.STTServiceFactory.create_service')
def test_transcribe_endpoint_with_provider(mock_create_service, mock_transcription_response):
    """Test transcription endpoint with specific provider"""
    # Mock the STT service
    mock_service = Mock()
    mock_service.transcribe_audio = AsyncMock(return_value=mock_transcription_response)
    mock_create_service.return_value = mock_service

    # Create a fake audio file
    files = {"file": ("test_audio.wav", b"fake_audio_data", "audio/wav")}
    data = {"channel": "customer", "provider": "groq"}

    # Make request
    response = client.post("/api/v1/transcribe", files=files, data=data)

    # Assertions
    assert response.status_code == 200
    mock_create_service.assert_called_once_with("groq")


def test_transcribe_endpoint_empty_file():
    """Test transcription endpoint with empty file"""
    files = {"file": ("empty.wav", b"", "audio/wav")}
    data = {"channel": "customer"}

    response = client.post("/api/v1/transcribe", files=files, data=data)

    assert response.status_code == 400
    assert "Empty audio file" in response.json()["detail"]


def test_transcribe_endpoint_missing_file():
    """Test transcription endpoint without file"""
    data = {"channel": "customer"}

    response = client.post("/api/v1/transcribe", data=data)

    assert response.status_code == 422  # Validation error


def test_transcribe_endpoint_invalid_channel():
    """Test transcription endpoint with invalid channel"""
    files = {"file": ("test.wav", b"fake_audio_data", "audio/wav")}
    data = {"channel": "invalid_channel"}

    response = client.post("/api/v1/transcribe", files=files, data=data)

    assert response.status_code == 422  # Validation error


@patch('app.api.transcribe.get_default_stt_service')
def test_transcribe_endpoint_service_error(mock_get_service):
    """Test transcription endpoint when service fails"""
    # Mock the STT service to raise an error
    mock_service = Mock()
    mock_service.transcribe_audio = AsyncMock(side_effect=Exception("STT service error"))
    mock_get_service.return_value = mock_service

    files = {"file": ("test.wav", b"fake_audio_data", "audio/wav")}
    data = {"channel": "customer"}

    response = client.post("/api/v1/transcribe", files=files, data=data)

    assert response.status_code == 500
    assert "Transcription failed" in response.json()["detail"]


# Batch endpoint tests


@patch('app.api.transcribe.get_default_stt_service')
def test_batch_transcribe_both_channels(mock_get_service):
    """Test batch transcription with both customer and agent files"""
    # Mock responses for each channel
    customer_response = TranscriptionResponse(
        text="Customer message",
        channel="customer",
        provider="openai",
        model="whisper-1",
        latency_ms=1000.0,
        cost_usd=0.0003,
        timestamp=datetime.now()
    )

    agent_response = TranscriptionResponse(
        text="Agent message",
        channel="agent",
        provider="openai",
        model="whisper-1",
        latency_ms=1100.0,
        cost_usd=0.0002,
        timestamp=datetime.now()
    )

    # Mock the STT service
    mock_service = Mock()
    mock_service.transcribe_audio = AsyncMock(side_effect=[customer_response, agent_response])
    mock_get_service.return_value = mock_service

    files = [
        ("customer_file", ("customer.wav", b"customer_audio", "audio/wav")),
        ("agent_file", ("agent.wav", b"agent_audio", "audio/wav"))
    ]
    data = {"language": "en"}

    response = client.post("/api/v1/transcribe/batch", files=files, data=data)

    assert response.status_code == 200
    json_response = response.json()
    assert "customer" in json_response
    assert "agent" in json_response
    assert json_response["customer"]["text"] == "Customer message"
    assert json_response["agent"]["text"] == "Agent message"


@patch('app.api.transcribe.get_default_stt_service')
def test_batch_transcribe_customer_only(mock_get_service):
    """Test batch transcription with only customer file"""
    customer_response = TranscriptionResponse(
        text="Customer only",
        channel="customer",
        provider="openai",
        model="whisper-1",
        latency_ms=950.0,
        cost_usd=0.0001,
        timestamp=datetime.now()
    )

    mock_service = Mock()
    mock_service.transcribe_audio = AsyncMock(return_value=customer_response)
    mock_get_service.return_value = mock_service

    files = [("customer_file", ("customer.wav", b"customer_audio", "audio/wav"))]

    response = client.post("/api/v1/transcribe/batch", files=files)

    assert response.status_code == 200
    json_response = response.json()
    assert "customer" in json_response
    assert "agent" not in json_response


def test_batch_transcribe_no_files():
    """Test batch transcription without any files"""
    response = client.post("/api/v1/transcribe/batch")

    assert response.status_code == 400
    assert "At least one audio file" in response.json()["detail"]


def test_batch_transcribe_empty_files():
    """Test batch transcription with empty files"""
    files = [
        ("customer_file", ("customer.wav", b"", "audio/wav")),
        ("agent_file", ("agent.wav", b"", "audio/wav"))
    ]

    response = client.post("/api/v1/transcribe/batch", files=files)

    assert response.status_code == 400
    assert "empty" in response.json()["detail"].lower()


# Providers endpoint test


def test_get_providers():
    """Test get available providers endpoint"""
    response = client.get("/api/v1/transcribe/providers")

    assert response.status_code == 200
    json_response = response.json()
    assert "providers" in json_response
    assert "default_provider" in json_response
    assert "default_language" in json_response

    # Check that both providers are listed
    provider_names = [p["name"] for p in json_response["providers"]]
    assert "openai" in provider_names
    assert "groq" in provider_names

    # Check provider details
    for provider in json_response["providers"]:
        assert "name" in provider
        assert "model" in provider
        assert "description" in provider
        assert "supported_formats" in provider
