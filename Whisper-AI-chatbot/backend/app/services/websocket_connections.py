import json
import logging
from typing import Dict, List
from fastapi import WebSocket

logger = logging.getLogger(__name__)


class WebSocketConnectionManager:    
    def __init__(self):
        self.active_connections: Dict[str, List[WebSocket]] = {}
    
    async def connect(self, websocket: WebSocket, channel: str):
  
        await websocket.accept()
        self.active_connections.setdefault(channel, []).append(websocket)
        logger.info(f"WebSocket connected to channel: {channel}")
        logger.debug(f"Total connections in {channel}: {len(self.active_connections[channel])}")
        logger.debug(f"All active channels: {list(self.active_connections.keys())}")

    async def disconnect(self, websocket: WebSocket, channel: str):
        if channel in self.active_connections and websocket in self.active_connections[channel]:
            self.active_connections[channel].remove(websocket)
            if not self.active_connections[channel]:
                del self.active_connections[channel]
        logger.info(f"WebSocket disconnected from channel: {channel}")

    async def send_to_channel(self, channel: str, message: dict):
        logger.debug(f"Sending message to channel '{channel}': {message}")
        logger.debug(f"Active connections: {list(self.active_connections.keys())}")
        
        if channel in self.active_connections and self.active_connections[channel]:
            logger.debug(f"Found {len(self.active_connections[channel])} connections in channel '{channel}'")
            connections_to_remove = []
            for i, connection in enumerate(self.active_connections[channel]):
                try:
                    if connection.client_state.name != "CONNECTED":
                        logger.warning(f"Connection {i} in {channel} is not in CONNECTED state: {connection.client_state.name}")
                        connections_to_remove.append(connection)
                        continue
                    
                    logger.debug(f"Sending message to connection {i} in {channel}")
                    await connection.send_text(json.dumps(message))
                    logger.debug(f"Successfully sent message to {channel}: {message}")
                except Exception as e:
                    logger.error(f"Error sending message to WebSocket in {channel}: {type(e).__name__}: {str(e)}")
                    logger.error(f"Exception details: {repr(e)}")
                    logger.error(f"Message being sent: {json.dumps(message)}")
                    logger.error(f"Connection state: {connection.client_state if hasattr(connection, 'client_state') else 'unknown'}")
                    connections_to_remove.append(connection)
            
            for connection in connections_to_remove:
                if connection in self.active_connections[channel]:
                    self.active_connections[channel].remove(connection)
                    logger.info(f"Removed closed WebSocket connection from {channel}")
            
            if not self.active_connections[channel]:
                del self.active_connections[channel]
                logger.info(f"Removed empty channel: {channel}")
        else:
            logger.warning(f"No active WebSocket connections found for channel: {channel}")
            logger.info(f"Available channels: {list(self.active_connections.keys())}")
            if channel in self.active_connections:
                logger.info(f"Channel '{channel}' exists but has no connections")
            else:
                logger.info(f"Channel '{channel}' does not exist")

    def get_connection_health(self, channel: str) -> dict:
        if channel not in self.active_connections:
            return {"status": "no_channel", "connections": 0}
        
        connections = self.active_connections[channel]
        healthy_connections = 0
        
        for connection in connections:
            if hasattr(connection, 'client_state') and connection.client_state.name == "CONNECTED":
                healthy_connections += 1
        
        return {
            "status": "healthy" if healthy_connections > 0 else "unhealthy",
            "total_connections": len(connections),
            "healthy_connections": healthy_connections
        }

