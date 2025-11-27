"""
Unit tests for CallSessionManager service.
"""

import pytest
from unittest.mock import Mock, patch, AsyncMock
from app.services.call_session_manager import CallSessionManager


def test_call_session_manager_initialization():
    """Test CallSessionManager initialization"""
    manager = CallSessionManager()
    
    assert manager.call_sessions == {}
    assert manager.stream_to_call_mapping == {}


def test_register_call_session_new():
    """Test registering a new call session"""
    manager = CallSessionManager()
    
    manager.register_call_session("conference_123", "CA_customer", "CA_agent")
    
    assert "conference_123" in manager.call_sessions
    assert manager.call_sessions["conference_123"]["customer_sid"] == "CA_customer"
    assert manager.call_sessions["conference_123"]["agent_sid"] == "CA_agent"


def test_register_call_session_update():
    """Test updating an existing call session"""
    manager = CallSessionManager()
    
    manager.register_call_session("conference_123", "CA_customer", None)
    manager.register_call_session("conference_123", None, "CA_agent")
    
    assert manager.call_sessions["conference_123"]["customer_sid"] == "CA_customer"
    assert manager.call_sessions["conference_123"]["agent_sid"] == "CA_agent"


def test_register_call_session_partial():
    """Test registering call session with partial data"""
    manager = CallSessionManager()
    
    manager.register_call_session("conference_123", "CA_customer", None)
    
    assert manager.call_sessions["conference_123"]["customer_sid"] == "CA_customer"
    assert manager.call_sessions["conference_123"]["agent_sid"] is None


def test_get_speaker_role_customer():
    """Test getting speaker role for customer"""
    manager = CallSessionManager()
    manager.register_call_session("conference_123", "CA_customer", "CA_agent")
    
    role = manager.get_speaker_role("conference_123", "CA_customer")
    
    assert role == "customer"


def test_get_speaker_role_agent():
    """Test getting speaker role for agent"""
    manager = CallSessionManager()
    manager.register_call_session("conference_123", "CA_customer", "CA_agent")
    
    role = manager.get_speaker_role("conference_123", "CA_agent")
    
    assert role == "agent"


def test_get_speaker_role_unknown():
    """Test getting speaker role for unknown call_sid"""
    manager = CallSessionManager()
    manager.register_call_session("conference_123", "CA_customer", "CA_agent")
    
    role = manager.get_speaker_role("conference_123", "CA_unknown")
    
    assert role == "unknown"


def test_get_speaker_role_search_all_sessions():
    """Test get_speaker_role searches all sessions when direct lookup fails"""
    manager = CallSessionManager()
    manager.register_call_session("conference_123", "CA_customer", "CA_agent")
    
    # Search with different conference_id but same call_sid
    role = manager.get_speaker_role("different_conference", "CA_customer")
    
    assert role == "customer"


def test_register_stream_mapping():
    """Test registering stream to call mapping"""
    manager = CallSessionManager()
    
    manager.register_stream_mapping("MZ_stream123", "CA_call123")
    
    assert manager.stream_to_call_mapping["MZ_stream123"] == "CA_call123"


def test_get_call_sid_from_stream():
    """Test getting call SID from stream SID"""
    manager = CallSessionManager()
    manager.register_stream_mapping("MZ_stream123", "CA_call123")
    
    call_sid = manager.get_call_sid_from_stream("MZ_stream123")
    
    assert call_sid == "CA_call123"


def test_get_call_sid_from_stream_not_found():
    """Test getting call SID from non-existent stream"""
    manager = CallSessionManager()
    
    call_sid = manager.get_call_sid_from_stream("MZ_unknown")
    
    assert call_sid is None


def test_cleanup_session():
    """Test cleaning up a session"""
    manager = CallSessionManager()
    manager.register_call_session("conference_123", "CA_customer", "CA_agent")
    
    assert "conference_123" in manager.call_sessions
    
    manager.cleanup_session("conference_123")
    
    assert "conference_123" not in manager.call_sessions


def test_cleanup_session_not_exists():
    """Test cleaning up a non-existent session"""
    manager = CallSessionManager()
    
    # Should not raise error
    manager.cleanup_session("non_existent")


@patch("app.services.call_session_manager.settings")
@patch("app.services.call_session_manager.Client")
@pytest.mark.asyncio
async def test_end_call_success(mock_client_class, mock_settings):
    """Test ending a call successfully"""
    mock_settings.TWILIO_ACCOUNT_SID = "AC123"
    mock_settings.TWILIO_AUTH_TOKEN = "token123"
    
    mock_client = Mock()
    mock_client_class.return_value = mock_client
    
    mock_conference = Mock()
    mock_conference.sid = "CF123"
    mock_client.conferences.list.return_value = [mock_conference]
    
    mock_participant1 = Mock()
    mock_participant1.call_sid = "CA1"
    mock_participant2 = Mock()
    mock_participant2.call_sid = "CA2"
    mock_client.conferences.return_value.participants.list.return_value = [mock_participant1, mock_participant2]
    
    mock_callback = AsyncMock()
    manager = CallSessionManager()
    
    await manager.end_call("conference_123", mock_callback)
    
    assert mock_client.conferences.return_value.participants.return_value.delete.call_count == 2
    mock_callback.assert_called_once_with("agent_channel", "call_ended", "conference_123")


@patch("app.services.call_session_manager.settings")
@patch("app.services.call_session_manager.Client")
@pytest.mark.asyncio
async def test_end_call_no_conference(mock_client_class, mock_settings):
    """Test ending a call when conference not found"""
    mock_settings.TWILIO_ACCOUNT_SID = "AC123"
    mock_settings.TWILIO_AUTH_TOKEN = "token123"
    
    mock_client = Mock()
    mock_client_class.return_value = mock_client
    mock_client.conferences.list.return_value = []
    
    mock_callback = AsyncMock()
    manager = CallSessionManager()
    
    await manager.end_call("conference_123", mock_callback)
    
    mock_callback.assert_called_once_with("agent_channel", "call_ended", "conference_123")


@patch("app.services.call_session_manager.settings")
@patch("app.services.call_session_manager.Client")
@pytest.mark.asyncio
async def test_end_call_error(mock_client_class, mock_settings):
    """Test ending a call with error"""
    mock_settings.TWILIO_ACCOUNT_SID = "AC123"
    mock_settings.TWILIO_AUTH_TOKEN = "token123"
    
    mock_client = Mock()
    mock_client_class.return_value = mock_client
    mock_client.conferences.list.side_effect = Exception("API Error")
    
    mock_callback = AsyncMock()
    manager = CallSessionManager()
    
    # Error is caught and logged, but callback is not called on error
    await manager.end_call("conference_123", mock_callback)
    
    # Callback is not called when there's an error in the try block
    mock_callback.assert_not_called()

