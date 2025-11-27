import asyncio
import logging
import time
from typing import Optional

logger = logging.getLogger(__name__)


class NotificationManager:    
    def __init__(self, send_to_channel_callback, analysis_callback=None):
        self.send_to_channel = send_to_channel_callback
        self._analysis_callback = analysis_callback
    
    async def notify_agent_of_inbound_call(self, conference_name: str, customer_from: str):
        message = {
            "type": "inbound_call",
            "conference_name": conference_name,
            "customer_from": customer_from,
        }
        
        max_retries = 3
        for attempt in range(max_retries):
            try:
                await self.send_to_channel("agent_channel", message)
                logger.info(f"Sent inbound call notification for conference {conference_name} to agent channel.")
                return
            except Exception as e:
                logger.warning(f"Failed to send inbound call notification (attempt {attempt + 1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(0.5 * (2 ** attempt))  # Exponential backoff
                else:
                    logger.error(f"Failed to send inbound call notification after {max_retries} attempts")

    async def send_speaker_activity(self, channel: str, speaker: str, call_sid: str):
        message = {"type": "speaker_activity", "speaker": speaker, "call_sid": call_sid}
        logger.debug(f"Sending speaker activity: {speaker} speaking in call {call_sid}")
        await self.send_to_channel(channel, message)
    
    async def send_transcription_queued(self, channel: str, speaker: str, conference_id: str, transcription_id: str):
        message = {
            "type": "transcription_queued",
            "speaker": speaker,
            "conference_id": conference_id,
            "transcription_id": transcription_id
        }
        print(f"Sending transcription_queued for {speaker} (ID: {transcription_id})")
        await self.send_to_channel(channel, message)
    
    async def send_transcription_cancelled(self, channel: str, speaker: str, conference_id: str, transcription_id: str):
        message = {
            "type": "transcription_cancelled",
            "speaker": speaker,
            "conference_id": conference_id,
            "transcription_id": transcription_id
        }
        print(f"Sending transcription_cancelled for {speaker} (ID: {transcription_id}) - silence detected")
        await self.send_to_channel(channel, message)

    async def send_call_status(self, channel: str, status: str, call_sid: Optional[str] = None):
        message = {"type": "call_status", "status": status, "call_sid": call_sid}
        await self.send_to_channel(channel, message)
    
    async def send_transcription(self, channel: str, speaker: str, text: str, call_sid: str, transcription_id: str = None, trigger_analysis_callback=None):
        message = {
            "type": "transcription",
            "speaker": speaker,
            "text": text,
            "call_sid": call_sid,
            "timestamp": time.time()
        }
        if transcription_id:
            message["transcription_id"] = transcription_id

        logger.info(f"Sending transcription to {channel}: {speaker} - {text}")
        await self.send_to_channel(channel, message)
        
        # Trigger LLM analysis in background (non-blocking)
        if trigger_analysis_callback:
            import asyncio
            asyncio.create_task(trigger_analysis_callback(call_sid, speaker, text, channel))
    
    async def send_analysis(self, channel: str, analysis_data: dict, conversation_id: str):
        message = {
            "type": "analysis",
            "conversation_id": conversation_id,
            "model": analysis_data.get("model"),
            "keywords": analysis_data.get("keywords", []),
            "emotions": analysis_data.get("emotions", []),
            "sentiment": analysis_data.get("sentiment"),
            "intent": analysis_data.get("intent"),
            "conversation_summary": analysis_data.get("conversation_summary"),
            "recommended_actions": analysis_data.get("recommended_actions", []),
        }
        
        logger.info(f"Sending analysis to {channel} for conversation {conversation_id}")
        await self.send_to_channel(channel, message)

