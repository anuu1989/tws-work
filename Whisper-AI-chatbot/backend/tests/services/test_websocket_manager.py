"""
Unit tests for WebSocketManager service.
"""

import pytest
import json
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from fastapi import WebSocket
from app.services.websocket_manager import WebSocketManager


@pytest.fixture
def mock_websocket():
    """Create a mock WebSocket"""
    ws = Mock(spec=WebSocket)
    ws.accept = AsyncMock()
    ws.send_text = AsyncMock()
    ws.client_state = Mock()
    ws.client_state.name = "CONNECTED"
    return ws


@pytest.fixture
def websocket_manager():
    """Create a WebSocketManager instance"""
    return WebSocketManager()


def test_websocket_manager_initialization(websocket_manager):
    """Test WebSocketManager initialization"""
    assert websocket_manager.active_connections == {}
    assert websocket_manager.call_sessions == {}
    assert websocket_manager.stream_to_call_mapping == {}
    assert websocket_manager.audio_buffers == {}
    assert websocket_manager.transcription_provider == "groq"
    assert websocket_manager.llm_model_provider == "groq"
    assert websocket_manager.domain == "bank"
    assert websocket_manager.enable_customer_audio_enhancement == False
    assert websocket_manager.customer_audio_speed_factor == 1.0


@pytest.mark.asyncio
async def test_connect(websocket_manager, mock_websocket):
    """Test connecting a WebSocket"""
    await websocket_manager.connect(mock_websocket, "agent_channel")
    
    mock_websocket.accept.assert_called_once()
    assert "agent_channel" in websocket_manager.active_connections
    assert mock_websocket in websocket_manager.active_connections["agent_channel"]


@pytest.mark.asyncio
async def test_disconnect(websocket_manager, mock_websocket):
    """Test disconnecting a WebSocket"""
    await websocket_manager.connect(mock_websocket, "agent_channel")
    await websocket_manager.disconnect(mock_websocket, "agent_channel")
    
    assert "agent_channel" not in websocket_manager.active_connections


@pytest.mark.asyncio
async def test_send_to_channel(websocket_manager, mock_websocket):
    """Test sending message to channel"""
    await websocket_manager.connect(mock_websocket, "agent_channel")
    
    message = {"type": "test", "data": "hello"}
    await websocket_manager.send_to_channel("agent_channel", message)
    
    mock_websocket.send_text.assert_called_once_with(json.dumps(message))


@pytest.mark.asyncio
async def test_send_to_channel_removes_closed_connection(websocket_manager, mock_websocket):
    """Test that closed connections are removed"""
    await websocket_manager.connect(mock_websocket, "agent_channel")
    
    mock_websocket.send_text.side_effect = Exception("Connection closed")
    
    message = {"type": "test"}
    await websocket_manager.send_to_channel("agent_channel", message)
    
    assert "agent_channel" not in websocket_manager.active_connections


@pytest.mark.asyncio
async def test_notify_agent_of_inbound_call(websocket_manager, mock_websocket):
    """Test notifying agent of inbound call"""
    await websocket_manager.connect(mock_websocket, "agent_channel")
    
    await websocket_manager.notify_agent_of_inbound_call("conference_123", "+1234567890")
    
    mock_websocket.send_text.assert_called()
    call_args = json.loads(mock_websocket.send_text.call_args[0][0])
    assert call_args["type"] == "inbound_call"
    assert call_args["conference_name"] == "conference_123"
    assert call_args["customer_from"] == "+1234567890"


@pytest.mark.asyncio
async def test_send_speaker_activity(websocket_manager, mock_websocket):
    """Test sending speaker activity"""
    await websocket_manager.connect(mock_websocket, "agent_channel")
    
    await websocket_manager.send_speaker_activity("agent_channel", "customer", "CA123")
    
    mock_websocket.send_text.assert_called()
    call_args = json.loads(mock_websocket.send_text.call_args[0][0])
    assert call_args["type"] == "speaker_activity"
    assert call_args["speaker"] == "customer"
    assert call_args["call_sid"] == "CA123"


@pytest.mark.asyncio
async def test_send_transcription_queued(websocket_manager, mock_websocket):
    """Test sending transcription queued notification"""
    await websocket_manager.connect(mock_websocket, "agent_channel")
    
    await websocket_manager.send_transcription_queued("agent_channel", "customer", "conference_123", "trans_123")
    
    mock_websocket.send_text.assert_called()
    call_args = json.loads(mock_websocket.send_text.call_args[0][0])
    assert call_args["type"] == "transcription_queued"
    assert call_args["speaker"] == "customer"
    assert call_args["conference_id"] == "conference_123"
    assert call_args["transcription_id"] == "trans_123"


@pytest.mark.asyncio
async def test_send_transcription_cancelled(websocket_manager, mock_websocket):
    """Test sending transcription cancelled notification"""
    await websocket_manager.connect(mock_websocket, "agent_channel")
    
    await websocket_manager.send_transcription_cancelled("agent_channel", "customer", "conference_123", "trans_123")
    
    mock_websocket.send_text.assert_called()
    call_args = json.loads(mock_websocket.send_text.call_args[0][0])
    assert call_args["type"] == "transcription_cancelled"


@pytest.mark.asyncio
async def test_send_call_status(websocket_manager, mock_websocket):
    """Test sending call status"""
    await websocket_manager.connect(mock_websocket, "agent_channel")
    
    await websocket_manager.send_call_status("agent_channel", "call_active", "CA123")
    
    mock_websocket.send_text.assert_called()
    call_args = json.loads(mock_websocket.send_text.call_args[0][0])
    assert call_args["type"] == "call_status"
    assert call_args["status"] == "call_active"
    assert call_args["call_sid"] == "CA123"


def test_register_call_session(websocket_manager):
    """Test registering a call session"""
    websocket_manager.register_call_session("conference_123", "CA_customer", "CA_agent")
    
    assert "conference_123" in websocket_manager.call_sessions
    assert websocket_manager.call_sessions["conference_123"]["customer_sid"] == "CA_customer"
    assert websocket_manager.call_sessions["conference_123"]["agent_sid"] == "CA_agent"


def test_get_speaker_role_customer(websocket_manager):
    """Test getting speaker role for customer"""
    websocket_manager.register_call_session("conference_123", "CA_customer", "CA_agent")
    
    role = websocket_manager.get_speaker_role("conference_123", "CA_customer")
    
    assert role == "customer"


def test_get_speaker_role_agent(websocket_manager):
    """Test getting speaker role for agent"""
    websocket_manager.register_call_session("conference_123", "CA_customer", "CA_agent")
    
    role = websocket_manager.get_speaker_role("conference_123", "CA_agent")
    
    assert role == "agent"


def test_get_speaker_role_unknown(websocket_manager):
    """Test getting speaker role for unknown call_sid"""
    websocket_manager.register_call_session("conference_123", "CA_customer", "CA_agent")
    
    role = websocket_manager.get_speaker_role("conference_123", "CA_unknown")
    
    assert role == "unknown"


def test_on_speaker_speech_start(websocket_manager):
    """Test on_speaker_speech_start only works if buffer exists"""
    # Buffer doesn't exist yet, so nothing happens
    websocket_manager.on_speaker_speech_start("conference_123", "customer")
    
    buffer_key = "conference_123_customer"
    # Buffer is not created by on_speaker_speech_start
    assert buffer_key not in websocket_manager.audio_buffers
    
    # Create buffer first (this happens when audio is received)
    from app.services.websocket_manager import AudioBuffer
    websocket_manager.audio_buffers[buffer_key] = AudioBuffer("conference_123", "customer")
    
    # Now it should work
    websocket_manager.on_speaker_speech_start("conference_123", "customer")
    assert websocket_manager.audio_buffers[buffer_key].first_speech_detected == True


def test_on_speaker_speech_start_existing_buffer(websocket_manager):
    """Test on_speaker_speech_start with existing buffer"""
    from app.services.websocket_manager import AudioBuffer
    buffer_key = "conference_123_customer"
    websocket_manager.audio_buffers[buffer_key] = AudioBuffer("conference_123", "customer")
    buffer = websocket_manager.audio_buffers[buffer_key]
    
    # Call again
    websocket_manager.on_speaker_speech_start("conference_123", "customer")
    
    # Should use same buffer
    assert websocket_manager.audio_buffers[buffer_key] == buffer
    assert buffer.first_speech_detected == True


@pytest.mark.asyncio
async def test_on_speaker_speech_stop_insufficient_audio(websocket_manager):
    """Test on_speaker_speech_stop with insufficient audio"""
    websocket_manager.on_speaker_speech_start("conference_123", "customer")
    
    # Buffer has no audio chunks, so should_transcribe will return False
    await websocket_manager.on_speaker_speech_stop("conference_123", "customer")
    
    # Should not create queue
    assert "conference_123" not in websocket_manager.transcription_queues


def test_get_connection_health(websocket_manager, mock_websocket):
    """Test getting connection health"""
    # Note: This is an async method but we can test the state
    import asyncio
    
    async def test_health():
        await websocket_manager.connect(mock_websocket, "agent_channel")
        health = websocket_manager.get_connection_health("agent_channel")
        return health
    
    health = asyncio.run(test_health())
    
    assert health["status"] == "healthy"
    assert health["total_connections"] == 1
    assert health["healthy_connections"] == 1


def test_get_connection_health_no_channel(websocket_manager):
    """Test getting connection health for non-existent channel"""
    health = websocket_manager.get_connection_health("agent_channel")
    
    assert health["status"] == "no_channel"
    assert health["connections"] == 0

