"""
Unit tests for TranscriptionManager service.
"""

import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock, MagicMock
from app.services.transcription_manager import TranscriptionManager
from app.services.audio_buffer import AudioBuffer


@pytest.fixture
def mock_audio_buffer():
    """Create a mock audio buffer"""
    buffer = Mock(spec=AudioBuffer)
    buffer.audio_chunks = [b"audio_chunk"]
    buffer.sample_rate = 8000
    buffer.should_transcribe = Mock(return_value=True)
    buffer.get_audio_data = Mock(return_value=b"audio_data")
    buffer.reset = Mock()
    buffer.on_speech_start = Mock()
    return buffer


@pytest.fixture
def mock_notification_manager():
    """Create a mock notification manager"""
    manager = Mock()
    manager.send_transcription_queued = AsyncMock()
    manager.send_transcription_cancelled = AsyncMock()
    manager.send_transcription = AsyncMock()
    return manager


def test_transcription_manager_initialization(mock_notification_manager):
    """Test TranscriptionManager initialization"""
    audio_buffers = {}
    manager = TranscriptionManager(
        audio_buffers=audio_buffers,
        notification_manager=mock_notification_manager
    )
    
    assert manager.audio_buffers == audio_buffers
    assert manager.notification_manager == mock_notification_manager
    assert manager.transcription_provider == "groq"
    assert manager.enable_customer_audio_enhancement == False
    assert manager.customer_audio_speed_factor == 1.0
    assert manager.transcription_queues == {}
    assert manager.transcription_processors == {}


def test_transcription_manager_initialization_with_params(mock_notification_manager):
    """Test TranscriptionManager initialization with custom parameters"""
    audio_buffers = {}
    manager = TranscriptionManager(
        audio_buffers=audio_buffers,
        notification_manager=mock_notification_manager,
        transcription_provider="anthropic",
        enable_customer_audio_enhancement=True,
        customer_audio_speed_factor=1.1
    )
    
    assert manager.transcription_provider == "anthropic"
    assert manager.enable_customer_audio_enhancement == True
    assert manager.customer_audio_speed_factor == 1.1


def test_on_speaker_speech_start(mock_notification_manager, mock_audio_buffer):
    """Test on_speaker_speech_start method"""
    audio_buffers = {"conference_123_customer": mock_audio_buffer}
    manager = TranscriptionManager(audio_buffers, mock_notification_manager)
    
    manager.on_speaker_speech_start("conference_123", "customer")
    
    mock_audio_buffer.on_speech_start.assert_called_once()


def test_on_speaker_speech_start_no_buffer(mock_notification_manager):
    """Test on_speaker_speech_start when buffer doesn't exist"""
    audio_buffers = {}
    manager = TranscriptionManager(audio_buffers, mock_notification_manager)
    
    # Should not raise error
    manager.on_speaker_speech_start("conference_123", "customer")


@pytest.mark.asyncio
async def test_on_speaker_speech_stop_success(mock_notification_manager, mock_audio_buffer):
    """Test on_speaker_speech_stop successfully queues transcription"""
    audio_buffers = {"conference_123_customer": mock_audio_buffer}
    manager = TranscriptionManager(audio_buffers, mock_notification_manager)
    
    await manager.on_speaker_speech_stop("conference_123", "customer")
    
    assert "conference_123" in manager.transcription_queues
    mock_audio_buffer.is_processing = True
    mock_audio_buffer.reset.assert_called_once()
    mock_notification_manager.send_transcription_queued.assert_called_once()


@pytest.mark.asyncio
async def test_on_speaker_speech_stop_insufficient_audio(mock_notification_manager, mock_audio_buffer):
    """Test on_speaker_speech_stop with insufficient audio"""
    mock_audio_buffer.should_transcribe.return_value = False
    audio_buffers = {"conference_123_customer": mock_audio_buffer}
    manager = TranscriptionManager(audio_buffers, mock_notification_manager)
    
    await manager.on_speaker_speech_stop("conference_123", "customer")
    
    assert "conference_123" not in manager.transcription_queues
    mock_notification_manager.send_transcription_queued.assert_not_called()


@pytest.mark.asyncio
async def test_on_speaker_speech_stop_no_buffer(mock_notification_manager):
    """Test on_speaker_speech_stop when buffer doesn't exist"""
    audio_buffers = {}
    manager = TranscriptionManager(audio_buffers, mock_notification_manager)
    
    await manager.on_speaker_speech_stop("conference_123", "customer")
    
    assert "conference_123" not in manager.transcription_queues


def test_enhance_audio_for_customer_no_enhancement(mock_notification_manager):
    """Test enhance_audio_for_customer with enhancement disabled"""
    manager = TranscriptionManager({}, mock_notification_manager, enable_customer_audio_enhancement=False)
    
    pcm_audio = b"\x00\x01\x02\x03" * 1000
    result = manager.enhance_audio_for_customer(pcm_audio, 8000, enable_enhancement=False)
    
    assert isinstance(result, bytes)
    assert len(result) > 0


def test_enhance_audio_for_customer_with_enhancement(mock_notification_manager):
    """Test enhance_audio_for_customer with enhancement enabled"""
    manager = TranscriptionManager({}, mock_notification_manager, enable_customer_audio_enhancement=True)
    
    pcm_audio = b"\x00\x01\x02\x03" * 1000
    result = manager.enhance_audio_for_customer(pcm_audio, 8000, enable_enhancement=True)
    
    assert isinstance(result, bytes)
    assert len(result) > 0


def test_enhance_audio_for_customer_speed_factor(mock_notification_manager):
    """Test enhance_audio_for_customer with speed factor"""
    manager = TranscriptionManager({}, mock_notification_manager, customer_audio_speed_factor=1.1)
    
    pcm_audio = b"\x00\x01\x02\x03" * 1000
    result = manager.enhance_audio_for_customer(pcm_audio, 8000, speed_factor=1.1)
    
    assert isinstance(result, bytes)


def test_enhance_audio_for_customer_error_handling(mock_notification_manager):
    """Test enhance_audio_for_customer error handling"""
    manager = TranscriptionManager({}, mock_notification_manager)
    
    # Test with invalid audio (should return original)
    with patch('app.services.transcription_manager.np.frombuffer', side_effect=Exception("Error")):
        pcm_audio = b"test"
        result = manager.enhance_audio_for_customer(pcm_audio, 8000)
        
        assert result == pcm_audio


@patch("app.services.transcription_manager.httpx")
@pytest.mark.asyncio
async def test_transcribe_audio_buffer_success(mock_httpx, mock_notification_manager):
    """Test successful audio transcription"""
    # Create audio data with some content
    audio_data = b"\x00\x01\x02\x03" * 2000  # Enough for RMS check
    
    manager = TranscriptionManager({}, mock_notification_manager)
    
    # Mock HTTP response - transcription manager looks for 'text' field
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "text": "Hello world",
        "conversation": [{"role": "customer", "content": "Hello world", "start": 0.0, "end": 1.0}]
    }
    mock_httpx.AsyncClient.return_value.__aenter__.return_value.post = AsyncMock(return_value=mock_response)
    
    await manager.transcribe_audio_buffer("conference_123", "customer", audio_data, "timestamp_123")
    
    mock_notification_manager.send_transcription.assert_called_once()


@patch("app.services.transcription_manager.httpx")
@pytest.mark.asyncio
async def test_transcribe_audio_buffer_silence_detected(mock_httpx, mock_notification_manager):
    """Test transcription with silence detected"""
    # Create audio data - the actual silence detection is complex and depends on RMS
    # This test verifies the transcription pipeline runs and handles the response
    audio_data = b"\x00\x01\x02\x03" * 2000
    
    manager = TranscriptionManager({}, mock_notification_manager)
    
    # Mock response with empty text (simulating silence/no speech detected)
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "text": "",  # Empty text indicates silence
        "conversation": []
    }
    mock_httpx.AsyncClient.return_value.__aenter__.return_value.post = AsyncMock(return_value=mock_response)
    
    await manager.transcribe_audio_buffer("conference_123", "customer", audio_data, "timestamp_123")
    
    # With empty text, send_transcription should not be called
    # (the code checks if transcript_text is truthy before sending)
    mock_notification_manager.send_transcription.assert_not_called()


@patch("app.services.transcription_manager.httpx")
@pytest.mark.asyncio
async def test_transcribe_audio_buffer_agent_no_enhancement(mock_httpx, mock_notification_manager):
    """Test agent audio transcription (no enhancement)"""
    audio_data = b"\x00\x01\x02\x03" * 2000
    
    manager = TranscriptionManager({}, mock_notification_manager)
    
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "text": "Hello",
        "conversation": [{"role": "agent", "content": "Hello", "start": 0.0, "end": 1.0}]
    }
    mock_httpx.AsyncClient.return_value.__aenter__.return_value.post = AsyncMock(return_value=mock_response)
    
    await manager.transcribe_audio_buffer("conference_123", "agent", audio_data, "timestamp_123")
    
    mock_notification_manager.send_transcription.assert_called_once()


@patch("app.services.transcription_manager.httpx")
@pytest.mark.asyncio
async def test_transcribe_audio_buffer_error(mock_httpx, mock_notification_manager):
    """Test transcription error handling"""
    audio_data = b"\x00\x01\x02\x03" * 2000
    
    manager = TranscriptionManager({}, mock_notification_manager)
    
    mock_httpx.AsyncClient.return_value.__aenter__.return_value.post = AsyncMock(side_effect=Exception("API Error"))
    
    # Should not raise exception
    await manager.transcribe_audio_buffer("conference_123", "customer", audio_data, "timestamp_123")

