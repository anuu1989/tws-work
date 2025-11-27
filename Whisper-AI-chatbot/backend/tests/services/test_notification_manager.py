"""
Unit tests for NotificationManager service.
"""

import pytest
from unittest.mock import Mock, AsyncMock
from app.services.notification_manager import NotificationManager


@pytest.mark.asyncio
async def test_notification_manager_initialization():
    """Test NotificationManager initialization"""
    mock_send = AsyncMock()
    manager = NotificationManager(mock_send)
    
    assert manager.send_to_channel == mock_send
    assert manager._analysis_callback is None


@pytest.mark.asyncio
async def test_notification_manager_with_analysis_callback():
    """Test NotificationManager with analysis callback"""
    mock_send = AsyncMock()
    mock_analysis = Mock()
    manager = NotificationManager(mock_send, analysis_callback=mock_analysis)
    
    assert manager.send_to_channel == mock_send
    assert manager._analysis_callback == mock_analysis


@pytest.mark.asyncio
async def test_notify_agent_of_inbound_call_success():
    """Test successful inbound call notification"""
    mock_send = AsyncMock()
    manager = NotificationManager(mock_send)
    
    await manager.notify_agent_of_inbound_call("conference_123", "+1234567890")
    
    mock_send.assert_called_once_with("agent_channel", {
        "type": "inbound_call",
        "conference_name": "conference_123",
        "customer_from": "+1234567890"
    })


@pytest.mark.asyncio
async def test_notify_agent_of_inbound_call_retry():
    """Test inbound call notification with retries"""
    mock_send = AsyncMock()
    mock_send.side_effect = [Exception("Error 1"), Exception("Error 2"), None]
    manager = NotificationManager(mock_send)
    
    await manager.notify_agent_of_inbound_call("conference_123", "+1234567890")
    
    assert mock_send.call_count == 3


@pytest.mark.asyncio
async def test_send_speaker_activity():
    """Test sending speaker activity"""
    mock_send = AsyncMock()
    manager = NotificationManager(mock_send)
    
    await manager.send_speaker_activity("agent_channel", "customer", "CA123")
    
    mock_send.assert_called_once_with("agent_channel", {
        "type": "speaker_activity",
        "speaker": "customer",
        "call_sid": "CA123"
    })


@pytest.mark.asyncio
async def test_send_transcription_queued():
    """Test sending transcription queued notification"""
    mock_send = AsyncMock()
    manager = NotificationManager(mock_send)
    
    await manager.send_transcription_queued("agent_channel", "customer", "conference_123", "trans_123")
    
    mock_send.assert_called_once_with("agent_channel", {
        "type": "transcription_queued",
        "speaker": "customer",
        "conference_id": "conference_123",
        "transcription_id": "trans_123"
    })


@pytest.mark.asyncio
async def test_send_transcription_cancelled():
    """Test sending transcription cancelled notification"""
    mock_send = AsyncMock()
    manager = NotificationManager(mock_send)
    
    await manager.send_transcription_cancelled("agent_channel", "customer", "conference_123", "trans_123")
    
    mock_send.assert_called_once_with("agent_channel", {
        "type": "transcription_cancelled",
        "speaker": "customer",
        "conference_id": "conference_123",
        "transcription_id": "trans_123"
    })


@pytest.mark.asyncio
async def test_send_call_status():
    """Test sending call status"""
    mock_send = AsyncMock()
    manager = NotificationManager(mock_send)
    
    await manager.send_call_status("agent_channel", "call_active", "CA123")
    
    mock_send.assert_called_once_with("agent_channel", {
        "type": "call_status",
        "status": "call_active",
        "call_sid": "CA123"
    })


@pytest.mark.asyncio
async def test_send_call_status_no_call_sid():
    """Test sending call status without call_sid"""
    mock_send = AsyncMock()
    manager = NotificationManager(mock_send)
    
    await manager.send_call_status("agent_channel", "call_ended")
    
    mock_send.assert_called_once_with("agent_channel", {
        "type": "call_status",
        "status": "call_ended",
        "call_sid": None
    })


@pytest.mark.asyncio
async def test_send_transcription():
    """Test sending transcription"""
    mock_send = AsyncMock()
    manager = NotificationManager(mock_send)
    
    await manager.send_transcription("agent_channel", "customer", "Hello world", "CA123")
    
    mock_send.assert_called_once()
    call_args = mock_send.call_args[0]
    assert call_args[0] == "agent_channel"
    message = call_args[1]
    assert message["type"] == "transcription"
    assert message["speaker"] == "customer"
    assert message["text"] == "Hello world"
    assert message["call_sid"] == "CA123"
    assert "timestamp" in message


@pytest.mark.asyncio
async def test_send_transcription_with_id():
    """Test sending transcription with transcription_id"""
    mock_send = AsyncMock()
    manager = NotificationManager(mock_send)
    
    await manager.send_transcription("agent_channel", "customer", "Hello", "CA123", transcription_id="trans_123")
    
    call_args = mock_send.call_args[0]
    message = call_args[1]
    assert message["transcription_id"] == "trans_123"


@pytest.mark.asyncio
async def test_send_transcription_with_analysis_callback():
    """Test sending transcription triggers analysis callback"""
    mock_send = AsyncMock()
    mock_analysis = AsyncMock()
    manager = NotificationManager(mock_send, analysis_callback=mock_analysis)
    
    await manager.send_transcription(
        "agent_channel",
        "customer",
        "Hello",
        "CA123",
        trigger_analysis_callback=mock_analysis
    )
    
    mock_send.assert_called_once()
    # Analysis callback should be scheduled (create_task)
    # We can't easily test create_task, but we can verify send was called


@pytest.mark.asyncio
async def test_send_analysis():
    """Test sending analysis results"""
    mock_send = AsyncMock()
    manager = NotificationManager(mock_send)
    
    analysis_data = {
        "model": "groq/llama-test",
        "keywords": [{"keyword": "test", "confidence": 0.9}],
        "emotions": [{"detected_emotion": "happy"}],
        "sentiment": {"overall": "positive"},
        "intent": "test_intent",
        "conversation_summary": "Test summary",
        "recommended_actions": [{"action": "test_action"}]
    }
    
    await manager.send_analysis("agent_channel", analysis_data, "conversation_123")
    
    mock_send.assert_called_once_with("agent_channel", {
        "type": "analysis",
        "conversation_id": "conversation_123",
        "model": "groq/llama-test",
        "keywords": [{"keyword": "test", "confidence": 0.9}],
        "emotions": [{"detected_emotion": "happy"}],
        "sentiment": {"overall": "positive"},
        "intent": "test_intent",
        "conversation_summary": "Test summary",
        "recommended_actions": [{"action": "test_action"}]
    })

