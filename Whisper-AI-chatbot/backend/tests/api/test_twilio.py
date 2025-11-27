"""
Unit tests for Twilio API endpoints.
"""

from fastapi.testclient import TestClient
from unittest.mock import Mock, patch, AsyncMock
from app.main import app

client = TestClient(app)

def test_create_safe_conference_name():
    from app.api.twilio import create_safe_conference_name
    
    call_sid = "CA1234567890abcdef"
    result = create_safe_conference_name(call_sid)
    assert result.startswith("room_")
    assert "CA1234567890abcdef" in result
    assert len(result) <= 30
    
    call_sid_special = "CA-123_456@789"
    result = create_safe_conference_name(call_sid_special)
    assert result.startswith("room_")
    assert len(result) <= 30
    
    call_sid_long = "CA" + "a" * 50
    result = create_safe_conference_name(call_sid_long)
    assert len(result) == 30


def test_is_agent_participant():
    from app.api.twilio import is_agent_participant
    
    assert is_agent_participant("client:agent_callcenter") == True
    assert is_agent_participant("agent_callcenter") == True
    assert is_agent_participant("agent_123") == True
    assert is_agent_participant("+1234567890") == False
    assert is_agent_participant("+61437545253") == False
    assert is_agent_participant("") == False
    assert is_agent_participant(None) == False
    assert is_agent_participant("unknown_format") == True


def test_create_error_twiml():
    from app.api.twilio import create_error_twiml
    
    message = "Test error message"
    result = create_error_twiml(message)
    
    assert isinstance(result, str)
    assert "Test error message" in result
    assert "<?xml" in result or "<Response>" in result


@patch("app.api.twilio.settings")
@patch("app.api.twilio.AccessToken")
@patch("app.api.twilio.VoiceGrant")
def test_get_twilio_token_success(mock_voice_grant_class, mock_access_token_class, mock_settings):
    mock_settings.TWILIO_ACCOUNT_SID = "AC123"
    mock_settings.TWILIO_API_KEY = "SK123"
    mock_settings.TWILIO_API_SECRET = "secret123"
    mock_settings.TWILIO_TWIML_APP_SID = "AP123"
    
    mock_token_instance = Mock()
    mock_token_instance.add_grant = Mock()
    mock_token_instance.to_jwt = Mock(return_value="test_jwt_token_123")
    mock_access_token_class.return_value = mock_token_instance
    
    mock_voice_grant_instance = Mock()
    mock_voice_grant_class.return_value = mock_voice_grant_instance
    
    response = client.post("/api/v1/twilio/token")
    
    assert response.status_code == 200
    data = response.json()
    assert data["token"] == "test_jwt_token_123"
    assert data["identity"] == "agent_callcenter"
    
    mock_access_token_class.assert_called_once_with(
        "AC123", "SK123", "secret123", identity="agent_callcenter"
    )
    mock_voice_grant_class.assert_called_once_with(
        outgoing_application_sid="AP123",
        incoming_allow=True
    )
    mock_token_instance.add_grant.assert_called_once_with(mock_voice_grant_instance)


@patch("app.api.twilio.settings")
@patch("app.api.twilio.AccessToken")
def test_get_twilio_token_failure(mock_access_token_class, mock_settings):
    mock_settings.TWILIO_ACCOUNT_SID = "AC123"
    mock_settings.TWILIO_API_KEY = "SK123"
    mock_settings.TWILIO_API_SECRET = "secret123"
    mock_settings.TWILIO_TWIML_APP_SID = "AP123"
    
    mock_access_token_class.side_effect = Exception("Token generation failed")
    
    response = client.post("/api/v1/twilio/token")
    
    assert response.status_code == 500
    assert "Failed to generate token" in response.text

@patch("app.api.twilio.settings")
@patch("app.api.twilio.websocket_manager")
@patch("app.api.twilio.create_safe_conference_name")
def test_handle_inbound_call_success(mock_create_name, mock_ws_manager, mock_settings):
    mock_settings.TWILIO_WEBHOOK_URL = "https://example.com"
    mock_create_name.return_value = "room_CA1234567890abcdef"
    mock_ws_manager.notify_agent_of_inbound_call = Mock()
    
    form_data = {
        "CallSid": "CA1234567890abcdef",
        "From": "+61437545253"
    }
    
    response = client.post("/api/v1/twilio/inbound-call", data=form_data)
    
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/xml"
    assert "room_CA1234567890abcdef" in response.text
    assert "conference" in response.text.lower()
    
    mock_ws_manager.notify_agent_of_inbound_call.assert_called_once_with(
        conference_name="room_CA1234567890abcdef",
        customer_from="+61437545253"
    )


@patch("app.api.twilio.settings")
@patch("app.api.twilio.websocket_manager")
@patch("app.api.twilio.create_safe_conference_name")
@patch("app.api.twilio.create_error_twiml")
def test_handle_inbound_call_error(mock_create_error, mock_create_name, mock_ws_manager, mock_settings):
    mock_settings.TWILIO_WEBHOOK_URL = "https://example.com"
    mock_create_name.return_value = "room_CA1234567890abcdef"
    mock_create_error.return_value = "<Response><Say>We're sorry, there was an error connecting your call. Please try again later.</Say><Hangup/></Response>"
    
    with patch("app.api.twilio.VoiceResponse", side_effect=Exception("TwiML generation error")):
        form_data = {
            "CallSid": "CA1234567890abcdef",
            "From": "+61437545352"
        }
        
        response = client.post("/api/v1/twilio/inbound-call", data=form_data)
        
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/xml"
        assert "error" in response.text.lower() or "sorry" in response.text.lower()


@patch("app.api.twilio.settings")
def test_handle_agent_connect_success(mock_settings):
    mock_settings.TWILIO_WEBHOOK_URL = "https://example.com"
    
    form_data = {
        "To": "room_CA1234567890abcdef",
        "conference_name": "room_CA1234567890abcdef"
    }
    
    response = client.post("/api/v1/twilio/agent-connect", data=form_data)
    
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/xml"
    assert "room_CA1234567890abcdef" in response.text
    assert "conference" in response.text.lower()


@patch("app.api.twilio.settings")
def test_handle_agent_connect_missing_conference_name(mock_settings):
    mock_settings.TWILIO_WEBHOOK_URL = "https://example.com"
    
    form_data = {}  # No conference name
    
    response = client.post("/api/v1/twilio/agent-connect", data=form_data)
    
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/xml"
    assert "error" in response.text.lower() or "no conference" in response.text.lower()

@patch("app.api.twilio.handle_participant_join")
def test_conference_status_participant_join(mock_handle_join):
    form_data = {
        "ConferenceSid": "CF1234567890",
        "FriendlyName": "room_CA1234567890abcdef",
        "StatusCallbackEvent": "participant-join",
        "CallSid": "CA1234567890abcdef"
    }
    
    response = client.post("/api/v1/twilio/conference-status", data=form_data)
    
    assert response.status_code == 200
    assert response.text == "OK"
    mock_handle_join.assert_called_once()


@patch("app.api.twilio.handle_participant_leave")
def test_conference_status_participant_leave(mock_handle_leave):
    form_data = {
        "ConferenceSid": "CF1234567890",
        "FriendlyName": "room_CA1234567890abcdef",
        "StatusCallbackEvent": "participant-leave"
    }
    
    response = client.post("/api/v1/twilio/conference-status", data=form_data)
    
    assert response.status_code == 200
    assert response.text == "OK"
    mock_handle_leave.assert_called_once()


@patch("app.api.twilio.handle_speech_start")
def test_conference_status_speech_start(mock_handle_speech):
    form_data = {
        "ConferenceSid": "CF1234567890",
        "FriendlyName": "room_CA1234567890abcdef",
        "StatusCallbackEvent": "participant-speech-start",
        "CallSid": "CA1234567890abcdef"
    }
    
    response = client.post("/api/v1/twilio/conference-status", data=form_data)
    
    assert response.status_code == 200
    assert response.text == "OK"
    mock_handle_speech.assert_called_once()


@patch("app.api.twilio.handle_speech_stop")
def test_conference_status_speech_stop(mock_handle_speech):
    form_data = {
        "ConferenceSid": "CF1234567890",
        "FriendlyName": "room_CA1234567890abcdef",
        "StatusCallbackEvent": "participant-speech-stop",
        "CallSid": "CA1234567890abcdef"
    }
    
    response = client.post("/api/v1/twilio/conference-status", data=form_data)
    
    assert response.status_code == 200
    assert response.text == "OK"
    mock_handle_speech.assert_called_once()


@patch("app.api.twilio.handle_conference_start")
def test_conference_status_conference_start(mock_handle_start):
    form_data = {
        "ConferenceSid": "CF1234567890",
        "FriendlyName": "room_CA1234567890abcdef",
        "StatusCallbackEvent": "conference-start"
    }
    
    response = client.post("/api/v1/twilio/conference-status", data=form_data)
    
    assert response.status_code == 200
    assert response.text == "OK"
    mock_handle_start.assert_called_once()


@patch("app.api.twilio.handle_conference_end")
def test_conference_status_conference_end(mock_handle_end):
    form_data = {
        "ConferenceSid": "CF1234567890",
        "FriendlyName": "room_CA1234567890abcdef",
        "StatusCallbackEvent": "conference-end"
    }
    
    response = client.post("/api/v1/twilio/conference-status", data=form_data)
    
    assert response.status_code == 200
    assert response.text == "OK"
    mock_handle_end.assert_called_once()


def test_conference_status_unknown_event():
    form_data = {
        "ConferenceSid": "CF1234567890",
        "FriendlyName": "room_CA1234567890abcdef",
        "StatusCallbackEvent": "unknown-event"
    }
    
    response = client.post("/api/v1/twilio/conference-status", data=form_data)
    
    # Should still return OK even for unknown events
    assert response.status_code == 200
    assert response.text == "OK"


@patch("app.api.twilio.handle_participant_join")
def test_conference_status_error(mock_handle_join):
    mock_handle_join.side_effect = Exception("Test error")
    
    form_data = {
        "ConferenceSid": "CF1234567890",
        "FriendlyName": "room_CA1234567890abcdef",
        "StatusCallbackEvent": "participant-join",
        "CallSid": "CA1234567890abcdef"
    }
    
    response = client.post("/api/v1/twilio/conference-status", data=form_data)
    
    assert response.status_code == 500
    assert response.text == "ERROR"


@patch("app.api.twilio.settings")
@patch("app.api.twilio.websocket_manager")
@patch("app.api.twilio.client")
def test_handle_participant_join_customer(mock_client, mock_ws_manager, mock_settings):
    from app.api.twilio import handle_participant_join
    import asyncio
    
    mock_settings.NGROK_HOST = "example.ngrok.io"
    
    mock_call = Mock()
    mock_call.from_ = "+61437545253"
    mock_client.calls.return_value.fetch = AsyncMock(return_value=mock_call)
    
    mock_stream = Mock()
    mock_stream.sid = "MZ123"
    mock_client.calls.return_value.streams.create = Mock(return_value=mock_stream)
    
    mock_participants = [Mock(call_sid="CA123")]
    mock_client.conferences.return_value.participants.list = Mock(return_value=mock_participants)
    
    mock_ws_manager.call_sessions = {}
    mock_ws_manager.register_call_session = Mock()
    mock_ws_manager.send_call_status = AsyncMock()
    
    asyncio.run(handle_participant_join(
        conference_sid="CF123",
        conference_name="room_CA123",
        participant_call_sid="CA123"
    ))
    
    mock_ws_manager.register_call_session.assert_called()
    calls = mock_ws_manager.register_call_session.call_args_list
    assert any("CA123" in str(call) for call in calls)


@patch("app.api.twilio.settings")
@patch("app.api.twilio.websocket_manager")
@patch("app.api.twilio.client")
def test_handle_participant_join_agent(mock_client, mock_ws_manager, mock_settings):
    from app.api.twilio import handle_participant_join
    import asyncio
    
    mock_settings.NGROK_HOST = "example.ngrok.io"
    
    mock_call = Mock()
    mock_call.from_ = "client:agent_callcenter"
    mock_client.calls.return_value.fetch = AsyncMock(return_value=mock_call)
    
    mock_stream = Mock()
    mock_stream.sid = "MZ123"
    mock_client.calls.return_value.streams.create = Mock(return_value=mock_stream)
    
    mock_participants = [Mock(call_sid="CA456")]
    mock_client.conferences.return_value.participants.list = Mock(return_value=mock_participants)
    
    mock_ws_manager.call_sessions = {}
    mock_ws_manager.register_call_session = Mock()
    mock_ws_manager.send_call_status = AsyncMock()
    
    asyncio.run(handle_participant_join(
        conference_sid="CF123",
        conference_name="room_CA123",
        participant_call_sid="CA456"
    ))
    
    mock_ws_manager.register_call_session.assert_called()
    calls = mock_ws_manager.register_call_session.call_args_list
    assert any("CA456" in str(call) for call in calls)


@patch("app.api.twilio.settings")
@patch("app.api.twilio.websocket_manager")
@patch("app.api.twilio.client")
def test_handle_participant_join_both_participants(mock_client, mock_ws_manager, mock_settings):
    from app.api.twilio import handle_participant_join
    import asyncio
    
    mock_settings.NGROK_HOST = None
    
    mock_call = Mock()
    mock_call.from_ = "+61437545253"
    mock_client.calls.return_value.fetch = AsyncMock(return_value=mock_call)
    
    mock_participant1 = Mock(call_sid="CA123")
    mock_participant2 = Mock(call_sid="CA456")
    mock_participants = [mock_participant1, mock_participant2]
    mock_client.conferences.return_value.participants.list = Mock(return_value=mock_participants)
    
    mock_ws_manager.call_sessions = {
        "CF123": {"customer_sid": "CA123", "agent_sid": "CA456"}
    }
    mock_ws_manager.register_call_session = Mock()
    mock_ws_manager.send_call_status = AsyncMock()
    
    asyncio.run(handle_participant_join(
        conference_sid="CF123",
        conference_name="room_CA123",
        participant_call_sid="CA123"
    ))
    
    mock_ws_manager.send_call_status.assert_called_with("agent_channel", "call_active", "CF123")


@patch("app.api.twilio.websocket_manager")
@patch("app.api.twilio.client")
def test_handle_participant_leave_empty_conference(mock_client, mock_ws_manager):
    from app.api.twilio import handle_participant_leave
    import asyncio
    
    mock_client.conferences.return_value.participants.list = Mock(return_value=[])
    mock_ws_manager.send_call_status = AsyncMock()
    
    asyncio.run(handle_participant_leave(conference_sid="CF123"))
    
    mock_ws_manager.send_call_status.assert_called_with("agent_channel", "call_ended", "CF123")


@patch("app.api.twilio.websocket_manager")
@patch("app.api.twilio.client")
def test_handle_participant_leave_non_empty_conference(mock_client, mock_ws_manager):
    from app.api.twilio import handle_participant_leave
    import asyncio
    
    mock_participant = Mock(call_sid="CA123")
    mock_client.conferences.return_value.participants.list = Mock(return_value=[mock_participant])
    mock_ws_manager.send_call_status = AsyncMock()
    
    asyncio.run(handle_participant_leave(conference_sid="CF123"))
    
    mock_ws_manager.send_call_status.assert_not_called()


@patch("app.api.twilio.websocket_manager")
def test_handle_speech_start(mock_ws_manager):
    from app.api.twilio import handle_speech_start
    import asyncio
    
    mock_ws_manager.get_speaker_role.return_value = "customer"
    mock_ws_manager.on_speaker_speech_start = Mock()
    mock_ws_manager.send_speaker_activity = AsyncMock()
    
    asyncio.run(handle_speech_start(
        conference_sid="CF123",
        conference_name="room_CA123",
        participant_call_sid="CA123"
    ))
    
    mock_ws_manager.send_speaker_activity.assert_called_with("agent_channel", "customer", "CF123")


@patch("app.api.twilio.websocket_manager")
def test_handle_speech_stop(mock_ws_manager):
    from app.api.twilio import handle_speech_stop
    import asyncio
    
    mock_ws_manager.get_speaker_role.return_value = "agent"
    mock_ws_manager.on_speaker_speech_stop = AsyncMock()
    
    asyncio.run(handle_speech_stop(
        conference_sid="CF123",
        conference_name="room_CA123",
        participant_call_sid="CA456"
    ))
    
    mock_ws_manager.on_speaker_speech_stop.assert_called_with("room_CA123", "agent")


@patch("app.api.twilio.websocket_manager")
def test_handle_conference_start(mock_ws_manager):
    from app.api.twilio import handle_conference_start
    import asyncio
    
    mock_ws_manager.send_call_status = AsyncMock()
    
    asyncio.run(handle_conference_start(conference_sid="CF123"))
    
    mock_ws_manager.send_call_status.assert_called_with("agent_channel", "call_active", "CF123")


@patch("app.api.twilio.websocket_manager")
def test_handle_conference_end(mock_ws_manager):
    from app.api.twilio import handle_conference_end
    import asyncio
    
    mock_ws_manager.call_sessions = {"CF123": {"customer_sid": "CA123", "agent_sid": "CA456"}}
    mock_ws_manager.send_call_status = AsyncMock()
    
    asyncio.run(handle_conference_end(conference_sid="CF123"))
    
    mock_ws_manager.send_call_status.assert_called_with("agent_channel", "call_ended", "CF123")
    assert "CF123" not in mock_ws_manager.call_sessions
