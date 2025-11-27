import logging
from typing import Dict, Optional
from twilio.rest import Client
from app.core.config import settings

logger = logging.getLogger(__name__)


class CallSessionManager:    
    def __init__(self):
        self.call_sessions: Dict[str, Dict[str, Optional[str]]] = {}  # Maps conference_id to {customer_sid, agent_sid}
        self.stream_to_call_mapping: Dict[str, str] = {}  # Maps Twilio streamSid to callSid
    
    def register_call_session(self, conference_id: str, customer_sid: Optional[str], agent_sid: Optional[str]):
        if conference_id not in self.call_sessions:
            self.call_sessions[conference_id] = {"customer_sid": None, "agent_sid": None}
        if customer_sid:
            self.call_sessions[conference_id]["customer_sid"] = customer_sid
        if agent_sid:
            self.call_sessions[conference_id]["agent_sid"] = agent_sid
        logger.info(f"Session updated for {conference_id}:")
        logger.info(f" Customer: {self.call_sessions[conference_id].get('customer_sid')}")
        logger.info(f" Agent: {self.call_sessions[conference_id].get('agent_sid')}")

    def get_speaker_role(self, conference_id: str, call_sid: str) -> str:
        session = self.call_sessions.get(conference_id)

        if session:
            customer_sid = session.get("customer_sid")
            agent_sid = session.get("agent_sid")

            if call_sid == customer_sid:
                return "customer"
            if call_sid == agent_sid:
                return "agent"
        
        logger.warning(f"  No direct session found for conference {conference_id}, searching all sessions...")
        logger.warning(f"  Available sessions: {list(self.call_sessions.keys())}")
        
        for session_id, session_data in self.call_sessions.items():
            customer_sid = session_data.get("customer_sid")
            agent_sid = session_data.get("agent_sid")
            
            if call_sid == customer_sid:
                logger.info(f"  → Found CUSTOMER in session {session_id}")
                return "customer"
            if call_sid == agent_sid:
                logger.info(f"  → Found AGENT in session {session_id}")
                return "agent"

        logger.warning(f"  → Returning UNKNOWN for call_sid {call_sid} (not found in any session)")
        return "unknown"
    
    def register_stream_mapping(self, stream_sid: str, call_sid: str):
        self.stream_to_call_mapping[stream_sid] = call_sid
    
    def get_call_sid_from_stream(self, stream_sid: str) -> Optional[str]:
        return self.stream_to_call_mapping.get(stream_sid)
    
    def cleanup_session(self, conference_id: str):
        if conference_id in self.call_sessions:
            del self.call_sessions[conference_id]
            logger.info(f"Cleaned up session for {conference_id}")
    
    async def end_call(self, conference_name: str, send_call_status_callback):
        try:
            client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)

            print(f"Ending call for conference: {conference_name}")

            # Find the conference by friendly name
            conferences = client.conferences.list(friendly_name=conference_name, status='in-progress')

            if not conferences:
                print(f"No active conference found with name: {conference_name}")
                # Still send call_ended status to update UI
                await send_call_status_callback("agent_channel", "call_ended", conference_name)
                return

            conference = conferences[0]
            conference_sid = conference.sid
            print(f"Found conference SID: {conference_sid}")

            # Get all participants
            participants = client.conferences(conference_sid).participants.list()
            print(f"Found {len(participants)} participants")

            # Disconnect all participants
            for participant in participants:
                try:
                    # Delete the participant to disconnect them from the conference
                    client.conferences(conference_sid).participants(participant.call_sid).delete()
                    print(f"Disconnected participant: {participant.call_sid}")
                except Exception as e:
                    print(f"Failed to disconnect participant {participant.call_sid}: {e}")

            # Send call_ended status to agent channel
            await send_call_status_callback("agent_channel", "call_ended", conference_name)
            print(f"Conference {conference_name} ended successfully")

        except Exception as e:
            logger.error(f"Error ending call: {e}", exc_info=True)

