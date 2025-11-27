from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from app.services.websocket_manager import handle_twilio_websocket, handle_agent_websocket
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

@router.websocket("/ws/twilio/{conference_name}") 
async def twilio_websocket_endpoint(websocket: WebSocket, conference_name: str):
    """
    WebSocket endpoint for Twilio conference audio streaming, identified by name.
    """
    # Pass the conference_name to the handler
    await handle_twilio_websocket(websocket, conference_name) 

@router.websocket("/ws/agent")
async def agent_websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for agent UI
    """
    await handle_agent_websocket(websocket)
