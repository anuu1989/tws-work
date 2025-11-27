"""
Unit tests for WebSocketConnectionManager service.
"""

import pytest
import json
from unittest.mock import Mock, AsyncMock, patch
from fastapi import WebSocket
from app.services.websocket_connections import WebSocketConnectionManager


@pytest.fixture
def mock_websocket():
    """Create a mock WebSocket"""
    ws = Mock(spec=WebSocket)
    ws.accept = AsyncMock()
    ws.send_text = AsyncMock()
    ws.client_state = Mock()
    ws.client_state.name = "CONNECTED"
    return ws


@pytest.mark.asyncio
async def test_websocket_connection_manager_initialization():
    """Test WebSocketConnectionManager initialization"""
    manager = WebSocketConnectionManager()
    
    assert manager.active_connections == {}


@pytest.mark.asyncio
async def test_connect(mock_websocket):
    """Test connecting a WebSocket to a channel"""
    manager = WebSocketConnectionManager()
    
    await manager.connect(mock_websocket, "agent_channel")
    
    mock_websocket.accept.assert_called_once()
    assert "agent_channel" in manager.active_connections
    assert mock_websocket in manager.active_connections["agent_channel"]


@pytest.mark.asyncio
async def test_connect_multiple_channels(mock_websocket):
    """Test connecting WebSockets to multiple channels"""
    manager = WebSocketConnectionManager()
    
    ws1 = Mock(spec=WebSocket)
    ws1.accept = AsyncMock()
    ws2 = Mock(spec=WebSocket)
    ws2.accept = AsyncMock()
    
    await manager.connect(ws1, "agent_channel")
    await manager.connect(ws2, "twilio_channel")
    
    assert len(manager.active_connections["agent_channel"]) == 1
    assert len(manager.active_connections["twilio_channel"]) == 1


@pytest.mark.asyncio
async def test_connect_multiple_to_same_channel(mock_websocket):
    """Test connecting multiple WebSockets to the same channel"""
    manager = WebSocketConnectionManager()
    
    ws1 = Mock(spec=WebSocket)
    ws1.accept = AsyncMock()
    ws2 = Mock(spec=WebSocket)
    ws2.accept = AsyncMock()
    
    await manager.connect(ws1, "agent_channel")
    await manager.connect(ws2, "agent_channel")
    
    assert len(manager.active_connections["agent_channel"]) == 2


@pytest.mark.asyncio
async def test_disconnect(mock_websocket):
    """Test disconnecting a WebSocket"""
    manager = WebSocketConnectionManager()
    await manager.connect(mock_websocket, "agent_channel")
    
    assert len(manager.active_connections["agent_channel"]) == 1
    
    await manager.disconnect(mock_websocket, "agent_channel")
    
    assert "agent_channel" not in manager.active_connections


@pytest.mark.asyncio
async def test_disconnect_removes_empty_channel(mock_websocket):
    """Test that disconnecting removes empty channels"""
    manager = WebSocketConnectionManager()
    await manager.connect(mock_websocket, "agent_channel")
    await manager.disconnect(mock_websocket, "agent_channel")
    
    assert "agent_channel" not in manager.active_connections


@pytest.mark.asyncio
async def test_disconnect_not_in_channel(mock_websocket):
    """Test disconnecting a WebSocket not in the channel"""
    manager = WebSocketConnectionManager()
    
    # Should not raise error
    await manager.disconnect(mock_websocket, "agent_channel")


@pytest.mark.asyncio
async def test_send_to_channel_success(mock_websocket):
    """Test sending message to channel successfully"""
    manager = WebSocketConnectionManager()
    await manager.connect(mock_websocket, "agent_channel")
    
    message = {"type": "test", "data": "hello"}
    await manager.send_to_channel("agent_channel", message)
    
    mock_websocket.send_text.assert_called_once_with(json.dumps(message))


@pytest.mark.asyncio
async def test_send_to_channel_multiple_connections(mock_websocket):
    """Test sending message to channel with multiple connections"""
    manager = WebSocketConnectionManager()
    
    ws1 = Mock(spec=WebSocket)
    ws1.accept = AsyncMock()
    ws1.send_text = AsyncMock()
    ws1.client_state = Mock()
    ws1.client_state.name = "CONNECTED"
    
    ws2 = Mock(spec=WebSocket)
    ws2.accept = AsyncMock()
    ws2.send_text = AsyncMock()
    ws2.client_state = Mock()
    ws2.client_state.name = "CONNECTED"
    
    await manager.connect(ws1, "agent_channel")
    await manager.connect(ws2, "agent_channel")
    
    message = {"type": "test"}
    await manager.send_to_channel("agent_channel", message)
    
    ws1.send_text.assert_called_once()
    ws2.send_text.assert_called_once()


@pytest.mark.asyncio
async def test_send_to_channel_no_connections():
    """Test sending message to channel with no connections"""
    manager = WebSocketConnectionManager()
    
    message = {"type": "test"}
    await manager.send_to_channel("agent_channel", message)
    
    # Should not raise error, just log warning


@pytest.mark.asyncio
async def test_send_to_channel_removes_closed_connection(mock_websocket):
    """Test that closed connections are removed when sending"""
    manager = WebSocketConnectionManager()
    await manager.connect(mock_websocket, "agent_channel")
    
    # Simulate closed connection
    mock_websocket.send_text.side_effect = Exception("Connection closed")
    
    message = {"type": "test"}
    await manager.send_to_channel("agent_channel", message)
    
    # Channel should be removed after connection error
    assert "agent_channel" not in manager.active_connections


@pytest.mark.asyncio
async def test_send_to_channel_removes_non_connected_state(mock_websocket):
    """Test that non-CONNECTED state connections are removed"""
    manager = WebSocketConnectionManager()
    await manager.connect(mock_websocket, "agent_channel")
    
    # Change state to non-CONNECTED
    mock_websocket.client_state.name = "DISCONNECTED"
    
    message = {"type": "test"}
    await manager.send_to_channel("agent_channel", message)
    
    # Should not try to send and should remove connection
    mock_websocket.send_text.assert_not_called()


@pytest.mark.asyncio
async def test_get_connection_health_healthy(mock_websocket):
    """Test getting connection health for healthy channel"""
    manager = WebSocketConnectionManager()
    await manager.connect(mock_websocket, "agent_channel")
    
    health = manager.get_connection_health("agent_channel")
    
    assert health["status"] == "healthy"
    assert health["total_connections"] == 1
    assert health["healthy_connections"] == 1


@pytest.mark.asyncio
async def test_get_connection_health_unhealthy(mock_websocket):
    """Test getting connection health for unhealthy channel"""
    manager = WebSocketConnectionManager()
    await manager.connect(mock_websocket, "agent_channel")
    
    # Change to unhealthy state
    mock_websocket.client_state.name = "DISCONNECTED"
    
    health = manager.get_connection_health("agent_channel")
    
    assert health["status"] == "unhealthy"
    assert health["total_connections"] == 1
    assert health["healthy_connections"] == 0


@pytest.mark.asyncio
async def test_get_connection_health_no_channel():
    """Test getting connection health for non-existent channel"""
    manager = WebSocketConnectionManager()
    
    health = manager.get_connection_health("agent_channel")
    
    assert health["status"] == "no_channel"
    assert health["connections"] == 0

