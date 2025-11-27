"""
Unit tests for STT (Speech-to-Text) services.

Following the test patterns from test_llm_service.py.
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime
from app.services.stt_service import (
    OpenAISTTService,
    GroqSTTService,
    STTServiceFactory,
    get_default_stt_service
)
from app.models.stt import TranscriptionResponse


# OpenAISTTService Tests


@patch('app.services.stt_service.OpenAI')
@patch('app.services.stt_service.settings')
def test_openai_stt_service_init(mock_settings, mock_openai):
    """Test OpenAISTTService initialization"""
    mock_settings.OPENAI_WHISPER_MODEL = "whisper-1"
    mock_settings.OPENAI_API_KEY = "test-openai-key"

    service = OpenAISTTService()

    mock_openai.assert_called_once_with(api_key="test-openai-key")
    assert service.model_id == "whisper-1"


@patch('app.services.stt_service.OpenAI')
@patch('app.services.stt_service.settings')
def test_openai_stt_service_init_failure(mock_settings, mock_openai):
    """Test OpenAISTTService initialization failure"""
    mock_settings.OPENAI_WHISPER_MODEL = "whisper-1"
    mock_settings.OPENAI_API_KEY = "test-openai-key"
    mock_openai.side_effect = Exception("API key invalid")

    with pytest.raises(Exception, match="API key invalid"):
        OpenAISTTService()


@pytest.mark.asyncio
@patch('app.services.stt_service.OpenAI')
@patch('app.services.stt_service.settings')
async def test_openai_transcribe_audio_customer_channel(mock_settings, mock_openai):
    """Test OpenAI audio transcription for customer channel"""
    mock_settings.OPENAI_WHISPER_MODEL = "whisper-1"
    mock_settings.OPENAI_API_KEY = "test-openai-key"

    mock_client = Mock()
    mock_openai.return_value = mock_client

    # Mock transcription response
    mock_transcription = Mock()
    mock_transcription.text = "Hello, I need help with my order"
    mock_transcription.duration = 3.5
    mock_transcription.language = "en"

    mock_client.audio.transcriptions.create.return_value = mock_transcription

    service = OpenAISTTService()
    audio_data = b"fake_audio_data"
    channel = "customer"

    response = await service.transcribe_audio(audio_data, channel, language="en")

    assert isinstance(response, TranscriptionResponse)
    assert response.text == "Hello, I need help with my order"
    assert response.channel == "customer"
    assert response.provider == "openai"
    assert response.model == "whisper-1"
    assert response.duration_seconds == 3.5
    assert response.language == "en"
    assert isinstance(response.timestamp, datetime)


@pytest.mark.asyncio
@patch('app.services.stt_service.OpenAI')
@patch('app.services.stt_service.settings')
async def test_openai_transcribe_audio_agent_channel(mock_settings, mock_openai):
    """Test OpenAI audio transcription for agent channel"""
    mock_settings.OPENAI_WHISPER_MODEL = "whisper-1"
    mock_settings.OPENAI_API_KEY = "test-openai-key"

    mock_client = Mock()
    mock_openai.return_value = mock_client

    # Mock transcription response
    mock_transcription = Mock()
    mock_transcription.text = "Sure, let me check that for you"
    mock_transcription.duration = 2.8
    mock_transcription.language = "en"

    mock_client.audio.transcriptions.create.return_value = mock_transcription

    service = OpenAISTTService()
    audio_data = b"fake_audio_data_agent"
    channel = "agent"

    response = await service.transcribe_audio(audio_data, channel)

    assert response.text == "Sure, let me check that for you"
    assert response.channel == "agent"
    assert response.provider == "openai"


@pytest.mark.asyncio
@patch('app.services.stt_service.OpenAI')
@patch('app.services.stt_service.settings')
async def test_openai_transcribe_audio_no_language(mock_settings, mock_openai):
    """Test OpenAI audio transcription without specifying language"""
    mock_settings.OPENAI_WHISPER_MODEL = "whisper-1"
    mock_settings.OPENAI_API_KEY = "test-openai-key"

    mock_client = Mock()
    mock_openai.return_value = mock_client

    # Mock transcription response without language
    mock_transcription = Mock()
    mock_transcription.text = "Transcribed text"
    # Simulate no duration or language attributes
    del mock_transcription.duration
    del mock_transcription.language

    mock_client.audio.transcriptions.create.return_value = mock_transcription

    service = OpenAISTTService()
    audio_data = b"fake_audio_data"
    channel = "customer"

    response = await service.transcribe_audio(audio_data, channel)

    assert response.text == "Transcribed text"
    assert response.duration_seconds is None
    assert response.language is None


@pytest.mark.asyncio
@patch('app.services.stt_service.OpenAI')
@patch('app.services.stt_service.settings')
async def test_openai_transcribe_audio_error(mock_settings, mock_openai):
    """Test OpenAI audio transcription error handling"""
    mock_settings.OPENAI_WHISPER_MODEL = "whisper-1"
    mock_settings.OPENAI_API_KEY = "test-openai-key"

    mock_client = Mock()
    mock_openai.return_value = mock_client
    mock_client.audio.transcriptions.create.side_effect = Exception("API rate limit exceeded")

    service = OpenAISTTService()
    audio_data = b"fake_audio_data"
    channel = "customer"

    with pytest.raises(Exception, match="OpenAI Whisper transcription failed"):
        await service.transcribe_audio(audio_data, channel)


def test_openai_get_provider_name():
    """Test OpenAI provider name"""
    with patch('app.services.stt_service.settings'):
        with patch('app.services.stt_service.OpenAI'):
            service = OpenAISTTService()
            assert service.get_provider_name() == "openai"


def test_openai_get_model_name():
    """Test OpenAI model name format"""
    with patch('app.services.stt_service.settings') as mock_settings:
        mock_settings.OPENAI_WHISPER_MODEL = "whisper-1"
        with patch('app.services.stt_service.OpenAI'):
            service = OpenAISTTService()
            assert service.get_model_name() == "openai/whisper-1"


# GroqSTTService Tests


@patch('app.services.stt_service.Groq')
@patch('app.services.stt_service.settings')
def test_groq_stt_service_init(mock_settings, mock_groq):
    """Test GroqSTTService initialization"""
    mock_settings.GROQ_WHISPER_MODEL = "whisper-large-v3"
    mock_settings.GROQ_API_KEY = "test-groq-key"

    service = GroqSTTService()

    mock_groq.assert_called_once_with(api_key="test-groq-key")
    assert service.model_id == "whisper-large-v3"


@patch('app.services.stt_service.Groq')
@patch('app.services.stt_service.settings')
def test_groq_stt_service_init_failure(mock_settings, mock_groq):
    """Test GroqSTTService initialization failure"""
    mock_settings.GROQ_WHISPER_MODEL = "whisper-large-v3"
    mock_settings.GROQ_API_KEY = "test-groq-key"
    mock_groq.side_effect = Exception("Connection timeout")

    with pytest.raises(Exception, match="Connection timeout"):
        GroqSTTService()


@pytest.mark.asyncio
@patch('app.services.stt_service.Groq')
@patch('app.services.stt_service.settings')
async def test_groq_transcribe_audio_customer_channel(mock_settings, mock_groq):
    """Test Groq audio transcription for customer channel"""
    mock_settings.GROQ_WHISPER_MODEL = "whisper-large-v3"
    mock_settings.GROQ_API_KEY = "test-groq-key"

    mock_client = Mock()
    mock_groq.return_value = mock_client

    # Mock transcription response
    mock_transcription = Mock()
    mock_transcription.text = "Can you help me with shipping?"
    mock_transcription.duration = 2.3
    mock_transcription.language = "en"

    mock_client.audio.transcriptions.create.return_value = mock_transcription

    service = GroqSTTService()
    audio_data = b"fake_groq_audio_data"
    channel = "customer"

    response = await service.transcribe_audio(audio_data, channel, language="en")

    assert isinstance(response, TranscriptionResponse)
    assert response.text == "Can you help me with shipping?"
    assert response.channel == "customer"
    assert response.provider == "groq"
    assert response.model == "whisper-large-v3"
    assert response.duration_seconds == 2.3
    assert response.language == "en"


@pytest.mark.asyncio
@patch('app.services.stt_service.Groq')
@patch('app.services.stt_service.settings')
async def test_groq_transcribe_audio_agent_channel(mock_settings, mock_groq):
    """Test Groq audio transcription for agent channel"""
    mock_settings.GROQ_WHISPER_MODEL = "whisper-large-v3"
    mock_settings.GROQ_API_KEY = "test-groq-key"

    mock_client = Mock()
    mock_groq.return_value = mock_client

    # Mock transcription response
    mock_transcription = Mock()
    mock_transcription.text = "I will process your refund immediately"
    mock_transcription.duration = 3.1
    mock_transcription.language = "en"

    mock_client.audio.transcriptions.create.return_value = mock_transcription

    service = GroqSTTService()
    audio_data = b"fake_groq_audio_data_agent"
    channel = "agent"

    response = await service.transcribe_audio(audio_data, channel)

    assert response.text == "I will process your refund immediately"
    assert response.channel == "agent"
    assert response.provider == "groq"


@pytest.mark.asyncio
@patch('app.services.stt_service.Groq')
@patch('app.services.stt_service.settings')
async def test_groq_transcribe_audio_error(mock_settings, mock_groq):
    """Test Groq audio transcription error handling"""
    mock_settings.GROQ_WHISPER_MODEL = "whisper-large-v3"
    mock_settings.GROQ_API_KEY = "test-groq-key"

    mock_client = Mock()
    mock_groq.return_value = mock_client
    mock_client.audio.transcriptions.create.side_effect = Exception("Model unavailable")

    service = GroqSTTService()
    audio_data = b"fake_audio_data"
    channel = "agent"

    with pytest.raises(Exception, match="Groq Whisper transcription failed"):
        await service.transcribe_audio(audio_data, channel)


def test_groq_get_provider_name():
    """Test Groq provider name"""
    with patch('app.services.stt_service.settings'):
        with patch('app.services.stt_service.Groq'):
            service = GroqSTTService()
            assert service.get_provider_name() == "groq"


def test_groq_get_model_name():
    """Test Groq model name format"""
    with patch('app.services.stt_service.settings') as mock_settings:
        mock_settings.GROQ_WHISPER_MODEL = "whisper-large-v3"
        with patch('app.services.stt_service.Groq'):
            service = GroqSTTService()
            assert service.get_model_name() == "groq/whisper-large-v3"


# STTServiceFactory Tests


@patch('app.services.stt_service.settings')
def test_factory_create_openai_service(mock_settings):
    """Test factory creates OpenAI service"""
    mock_settings.OPENAI_WHISPER_MODEL = "whisper-1"
    mock_settings.OPENAI_API_KEY = "test-key"

    with patch('app.services.stt_service.OpenAI'):
        service = STTServiceFactory.create_service("openai")
        assert isinstance(service, OpenAISTTService)


@patch('app.services.stt_service.settings')
def test_factory_create_groq_service(mock_settings):
    """Test factory creates Groq service"""
    mock_settings.GROQ_WHISPER_MODEL = "whisper-large-v3"
    mock_settings.GROQ_API_KEY = "test-key"

    with patch('app.services.stt_service.Groq'):
        service = STTServiceFactory.create_service("groq")
        assert isinstance(service, GroqSTTService)


def test_factory_invalid_provider():
    """Test factory raises error for invalid provider"""
    with pytest.raises(ValueError, match="Unsupported STT provider: invalid"):
        STTServiceFactory.create_service("invalid")


def test_factory_case_insensitive():
    """Test factory handles case-insensitive provider names"""
    with patch('app.services.stt_service.settings'):
        with patch('app.services.stt_service.OpenAI'):
            service = STTServiceFactory.create_service("OPENAI")
            assert isinstance(service, OpenAISTTService)


# Default service tests


@patch('app.services.stt_service.settings')
def test_get_default_stt_service_openai(mock_settings):
    """Test get default STT service returns OpenAI when configured"""
    mock_settings.STT_PROVIDER = "openai"
    mock_settings.OPENAI_WHISPER_MODEL = "whisper-1"
    mock_settings.OPENAI_API_KEY = "test-key"

    with patch('app.services.stt_service.OpenAI'):
        service = get_default_stt_service()
        assert isinstance(service, OpenAISTTService)


@patch('app.services.stt_service.settings')
def test_get_default_stt_service_groq(mock_settings):
    """Test get default STT service returns Groq when configured"""
    mock_settings.STT_PROVIDER = "groq"
    mock_settings.GROQ_WHISPER_MODEL = "whisper-large-v3"
    mock_settings.GROQ_API_KEY = "test-key"

    with patch('app.services.stt_service.Groq'):
        service = get_default_stt_service()
        assert isinstance(service, GroqSTTService)
