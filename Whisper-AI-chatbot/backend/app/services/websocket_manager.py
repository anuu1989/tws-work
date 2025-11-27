"""
WebSocket Manager for handling real-time call transcription and audio processing.

This module manages:
- WebSocket connections between frontend and backend
- Audio buffering with Voice Activity Detection (VAD)
- Transcription queue management and processing
- Media stream handling from Twilio
- Call session tracking and participant management
"""

import asyncio
import audioop
import base64
import io
import json
import logging
import time
import wave
import os
from pathlib import Path
from typing import Dict, List, Optional
import random
import traceback


import httpx
import numpy as np
from fastapi import WebSocket, WebSocketDisconnect
from scipy import signal
from twilio.rest import Client
from app.core.config import settings
from app.services.audio_buffer import AudioBuffer
from app.services.websocket_connections import WebSocketConnectionManager
from app.services.notification_manager import NotificationManager
from app.services.call_session_manager import CallSessionManager
from app.services.transcription_manager import TranscriptionManager
from app.services.analysis_manager import AnalysisManager

logger = logging.getLogger(__name__)


def _get_analysis_orchestrator():
    from app.services.analysis_orchestrator import process_transcription_analysis
    return process_transcription_analysis

class WebSocketManager:
    def __init__(self):
        # Initialize service managers
        self.connection_manager = WebSocketConnectionManager()
        self.call_session_manager = CallSessionManager()
        
        # Audio buffers are managed here (not in a separate service)
        self.audio_buffers: Dict[str, AudioBuffer] = {}  # key: f"{conference_id}_{speaker}"
        self.last_active_speaker: Dict[str, str] = {}  # Tracks current speaker per conference
        self.speaker_change_timestamps: Dict[str, float] = {}  # For speaker change debouncing
        self.pending_speaker: Dict[str, str] = {}  # Tracks pending speaker changes

        # Initialize analysis manager first (needed for notification manager)
        self.analysis_manager = AnalysisManager(
            llm_model_provider="groq",
            domain="bank",
            send_analysis_callback=self._send_analysis_callback
        )
        
        # Initialize notification manager with connection manager and analysis callback
        self.notification_manager = NotificationManager(
            send_to_channel_callback=self._send_to_channel_wrapper,
            analysis_callback=self._trigger_llm_analysis
        )

        self.transcription_tasks: Dict[str, List[asyncio.Task]] = {}  # Legacy task tracking
        self.cleanup_locks: Dict[str, asyncio.Lock] = {}  # Prevent duplicate cleanup

        # Store these as private attributes initially (will be synced to transcription_manager after init)
        self._enable_customer_audio_enhancement: bool = False  # Disabled by default
        self._customer_audio_speed_factor: float = 1.0  # No speed adjustment needed
        
        # Shared HTTP client for transcription API calls (reused across all requests)
        # Limits prevent connection exhaustion in production
        # MUST be created before transcription_manager initialization
        self.http_client = httpx.AsyncClient(
            timeout=httpx.Timeout(30.0, connect=10.0),
            limits=httpx.Limits(max_keepalive_connections=10, max_connections=20)
        )
        
        # Use transcription API URL from settings
        # In production (ECS), defaults to localhost since we're calling the same service
        # Can be overridden with TRANSCRIBE_API_URL environment variable if needed
        self.transcribe_url = settings.TRANSCRIBE_API_URL
        logger.info(f"Transcription API URL: {self.transcribe_url}")
        
        # Initialize transcription manager with audio buffers, notification manager, and shared HTTP client
        self.transcription_manager = TranscriptionManager(
            audio_buffers=self.audio_buffers,
            notification_manager=self.notification_manager,
            transcription_provider="groq",
            enable_customer_audio_enhancement=self._enable_customer_audio_enhancement,
            customer_audio_speed_factor=self._customer_audio_speed_factor,
            http_client=self.http_client,  # Pass shared HTTP client
            transcribe_url=self.transcribe_url  # Pass transcription URL
        )
    
    async def _send_to_channel_wrapper(self, channel: str, message: dict):
        """Wrapper to delegate to connection manager."""
        await self.connection_manager.send_to_channel(channel, message)
    
    async def _trigger_llm_analysis(self, conversation_id: str, speaker: str, text: str, channel: str):
        """Callback to trigger LLM analysis when transcription is sent."""
        await self.analysis_manager.process_llm_analysis(conversation_id, speaker, text, channel)
    
    async def _send_analysis_callback(self, channel: str, analysis_data: dict, conversation_id: str):
        """Callback for analysis manager to send analysis results."""
        await self.send_analysis(channel, analysis_data, conversation_id)
    
    # Expose service properties for backward compatibility
    @property
    def active_connections(self):
        return self.connection_manager.active_connections
    
    @property
    def call_sessions(self):
        return self.call_session_manager.call_sessions
    
    @property
    def stream_to_call_mapping(self):
        return self.call_session_manager.stream_to_call_mapping
    
    @property
    def transcription_queues(self):
        return self.transcription_manager.transcription_queues
    
    @property
    def transcription_processors(self):
        return self.transcription_manager.transcription_processors
    
    @property
    def transcription_provider(self):
        return self.transcription_manager.transcription_provider
    
    @transcription_provider.setter
    def transcription_provider(self, value: str):
        self.transcription_manager.transcription_provider = value
    
    @property
    def llm_model_provider(self):
        return self.analysis_manager.llm_model_provider
    
    @llm_model_provider.setter
    def llm_model_provider(self, value: str):
        self.analysis_manager.llm_model_provider = value
    
    @property
    def domain(self):
        return self.analysis_manager.domain
    
    @domain.setter
    def domain(self, value: str):
        self.analysis_manager.domain = value
    
    @property
    def enable_customer_audio_enhancement(self):
        if hasattr(self, 'transcription_manager'):
            return self.transcription_manager.enable_customer_audio_enhancement
        return self._enable_customer_audio_enhancement
    
    @enable_customer_audio_enhancement.setter
    def enable_customer_audio_enhancement(self, value: bool):
        self._enable_customer_audio_enhancement = value
        if hasattr(self, 'transcription_manager'):
            self.transcription_manager.enable_customer_audio_enhancement = value
    
    @property
    def customer_audio_speed_factor(self):
        if hasattr(self, 'transcription_manager'):
            return self.transcription_manager.customer_audio_speed_factor
        return self._customer_audio_speed_factor
    
    @customer_audio_speed_factor.setter
    def customer_audio_speed_factor(self, value: float):
        self._customer_audio_speed_factor = value
        if hasattr(self, 'transcription_manager'):
            self.transcription_manager.customer_audio_speed_factor = value

   
    async def connect(self, websocket: WebSocket, channel: str):
        """Connect a WebSocket client to a channel."""
        await self.connection_manager.connect(websocket, channel)

    async def disconnect(self, websocket: WebSocket, channel: str):
        """Disconnect a WebSocket client from a channel."""
        await self.connection_manager.disconnect(websocket, channel)

    async def send_to_channel(self, channel: str, message: dict):
        """Send a message to all WebSocket connections in a channel."""
        await self.connection_manager.send_to_channel(channel, message)

    
    async def notify_agent_of_inbound_call(self, conference_name: str, customer_from: str):
        """Sends a notification to the agent's UI about a new call."""
        await self.notification_manager.notify_agent_of_inbound_call(conference_name, customer_from)

    async def send_speaker_activity(self, channel: str, speaker: str, call_sid: str):
        """Send speaker activity notification."""
        await self.notification_manager.send_speaker_activity(channel, speaker, call_sid)
    
    async def send_transcription_queued(self, channel: str, speaker: str, conference_id: str, transcription_id: str):
        """Send a message to create a loading bubble in the UI."""
        await self.notification_manager.send_transcription_queued(channel, speaker, conference_id, transcription_id)
    
    async def send_transcription_cancelled(self, channel: str, speaker: str, conference_id: str, transcription_id: str):
        """Send a message to remove a loading bubble (silent audio detected)."""
        await self.notification_manager.send_transcription_cancelled(channel, speaker, conference_id, transcription_id)

    def get_connection_health(self, channel: str) -> dict:
        """Get health information about connections in a channel."""
        return self.connection_manager.get_connection_health(channel)

    async def send_call_status(self, channel: str, status: str, call_sid: Optional[str] = None):
        """Send call status update to the specified channel."""
        await self.notification_manager.send_call_status(channel, status, call_sid)

    async def end_call(self, conference_name: str):
        """End a Twilio conference call by ending all participants."""
        await self.call_session_manager.end_call(
            conference_name,
            self.notification_manager.send_call_status
        )

    def register_call_session(self, conference_id: str, customer_sid: Optional[str], agent_sid: Optional[str]):
        """Register or update a call session with participant SIDs."""
        self.call_session_manager.register_call_session(conference_id, customer_sid, agent_sid)

    def get_speaker_role(self, conference_id: str, call_sid: str) -> str:
        """Get speaker role (customer/agent) for a call_sid in a conference."""
        return self.call_session_manager.get_speaker_role(conference_id, call_sid)
    
    def register_stream_mapping(self, stream_sid: str, call_sid: str):
        """Register a mapping between Twilio stream SID and call SID."""
        self.call_session_manager.register_stream_mapping(stream_sid, call_sid)
    
    def get_call_sid_from_stream(self, stream_sid: str) -> Optional[str]:
        """Get call SID from stream SID."""
        return self.call_session_manager.get_call_sid_from_stream(stream_sid)

    def on_speaker_speech_start(self, conference_id: str, speaker: str):
        """Called when Twilio detects speech - trigger recording."""
        self.transcription_manager.on_speaker_speech_start(conference_id, speaker)
    
    async def on_speaker_speech_stop(self, conference_id: str, speaker: str):
        """Called when Twilio detects speech has stopped. Queue transcription to maintain conversation order."""
        await self.transcription_manager.on_speaker_speech_stop(conference_id, speaker)
    
    async def _process_transcription_queue(self, conference_id: str):
        """Process transcription queue - delegates to transcription_manager."""
        # This method is kept for backward compatibility with handle_twilio_websocket
        # Delegate to transcription_manager's queue processor
        await self.transcription_manager._process_transcription_queue(conference_id)
        # This is a no-op wrapper since transcription_manager handles the queue internally
        pass

   
    

   
      
    async def send_transcription(self, channel: str, speaker: str, text: str, call_sid: str, transcription_id: str = None):
        """Send transcription result to frontend immediately and trigger LLM analysis."""
        await self.notification_manager.send_transcription(
            channel,
            speaker,
            text,
            call_sid,
            transcription_id,
            trigger_analysis_callback=self._trigger_llm_analysis
        )

    async def _process_llm_analysis(self, conversation_id: str, speaker: str, text: str, channel: str):
        """Process LLM analysis in background after transcription is sent - delegates to analysis_manager."""
        await self.analysis_manager.process_llm_analysis(conversation_id, speaker, text, channel)

    async def send_analysis(self, channel: str, analysis_data: dict,
                           conversation_id: str):
        """
        Send LLM analysis results to frontend via WebSocket.

        Args:
            channel: WebSocket channel to send to (typically "agent_channel")
            analysis_data: Analysis results from orchestrator service
            conversation_id: Conversation ID for frontend correlation
        """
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
            "latency_ms": analysis_data.get("latency_ms", 0)
        }

        logger.info(f"Sending analysis to {channel}: "
                   f"{len(message.get('keywords', []))} keywords, "
                   f"{len(message.get('emotions', []))} emotions, "
                   f"sentiment={message.get('sentiment')}, "
                   f"model={message.get('model')}, "
                   f"{len(message.get('recommended_actions', []))} recommendations")
        await self.send_to_channel(channel, message)


websocket_manager = WebSocketManager()


async def handle_twilio_websocket(websocket: WebSocket, conference_id: str):
    """
    Handle Twilio media stream WebSocket connections.

    Receives audio data from Twilio conference calls, manages audio buffering,
    and triggers transcription based on Voice Activity Detection (VAD).
    """
    logger.info("Twilio WebSocket handler started for conference: %s", conference_id)
    await websocket.accept()
    channel = f"twilio_{conference_id}"
    websocket_manager.active_connections.setdefault(channel, []).append(websocket)
    print(f"Twilio WebSocket connected for conference: {conference_id}")

    try:
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            event = message.get("event")

            # Only log non-media events to reduce verbosity
            if event != "media":
                print(f"Received WebSocket event: {event}")

            if event == "connected":
                print(f"Twilio stream connected")

            elif event == "start":
                print(f"Twilio stream started")
                start_data = message.get("start", {})
                stream_sid = start_data.get("streamSid")
                call_sid = start_data.get("callSid")
                print(f"   Stream SID: {stream_sid}")
                print(f"   Call SID: {call_sid}")

                # Map the streamSid to callSid for future media packets
                if stream_sid and call_sid:
                    websocket_manager.stream_to_call_mapping[stream_sid] = call_sid
                    print(f"Mapped stream {stream_sid} to call {call_sid}")

            elif event == "media":
                # TIMING: Track when audio packet arrives from Twilio
                media_receive_time = time.time()

                # Get streamSid from top level to lookup the callSid
                stream_sid = message.get("streamSid")
                participant_call_sid = websocket_manager.stream_to_call_mapping.get(stream_sid)

                media_data = message.get("media", {})
                payload = media_data.get("payload")

                # Store receive time for this stream (for timing analysis)
                if not hasattr(websocket_manager, '_media_receive_times'):
                    websocket_manager._media_receive_times = {}
                websocket_manager._media_receive_times[stream_sid] = media_receive_time

                # Debug: Print what we got (only once)
                if not hasattr(websocket_manager, '_first_media_logged'):
                    websocket_manager._first_media_logged = True
                    print(f"First media message:")
                    print(f"Stream SID: {stream_sid}")
                    print(f"Looked up Call SID: {participant_call_sid}")
                    print(f"Payload length: {len(payload) if payload else 0}")
                    print(f"Stream mappings: {websocket_manager.stream_to_call_mapping}")

                if participant_call_sid and payload:
                    speaker = websocket_manager.get_speaker_role(conference_id, participant_call_sid)

                    # Debug: Print first media packet details
                    if not hasattr(websocket_manager, '_media_debug_printed'):
                        websocket_manager._media_debug_printed = set()

                    if conference_id not in websocket_manager._media_debug_printed:
                        print(f"First media packet for conference {conference_id}:")
                        print(f"CallSid from media: {participant_call_sid}")
                        print(f"Detected speaker: {speaker}")
                        print(f"Registered sessions: {websocket_manager.call_sessions}")
                        websocket_manager._media_debug_printed.add(conference_id)

                    if speaker != "unknown":
                        # Decode audio payload (base64 encoded mulaw)
                        audio_data = base64.b64decode(payload)
                        audio_size = len(audio_data)
                        
                        # VAD: Calculate RMS energy to detect speech vs silence
                        pcm_audio = audioop.ulaw2lin(audio_data, 2)  # Decode to PCM
                        pcm_array = np.frombuffer(pcm_audio, dtype=np.int16)
                        rms_energy = np.sqrt(np.mean(pcm_array.astype(np.float32)**2))

                        # Determine if this chunk contains speech (RMS > 200 is speech)
                        is_speech = rms_energy > 200

                        logger.debug(f"Media event: call_sid={participant_call_sid}, speaker={speaker}, audio_size={audio_size}, rms={rms_energy:.1f}, is_speech={is_speech}")

                        # Check for speaker change with debouncing (require 1 second of consistent speech from new speaker)
                        last_speaker = websocket_manager.last_active_speaker.get(conference_id)
                        current_time = time.time()
                        speaker_change_debounce = 1.0  # seconds
                        speaker_changed = False  # Initialize to False by default

                        # Track pending speaker change
                        if last_speaker is not None and last_speaker != speaker and is_speech:
                            # New speaker detected
                            pending = websocket_manager.pending_speaker.get(conference_id)

                            if pending != speaker:
                                # First time seeing this new speaker, start debounce timer
                                websocket_manager.pending_speaker[conference_id] = speaker
                                websocket_manager.speaker_change_timestamps[conference_id] = current_time
                            else:
                                # Check if enough time has passed to confirm speaker change
                                change_start = websocket_manager.speaker_change_timestamps.get(conference_id, current_time)
                                elapsed = current_time - change_start

                                if elapsed >= speaker_change_debounce:
                                    # Speaker change confirmed!
                                    speaker_changed = True
                                    print(f"Speaker changed: {last_speaker} → {speaker} (confirmed after {elapsed:.1f}s)")
                                else:
                                    speaker_changed = False
                        else:
                            # Same speaker or silence, reset pending
                            if is_speech and last_speaker == speaker:
                                websocket_manager.pending_speaker[conference_id] = None
                        
                        if speaker_changed:
                            
                            # Flush the PREVIOUS speaker's buffer (force transcription)
                            prev_buffer_key = f"{conference_id}_{last_speaker}"
                            if prev_buffer_key in websocket_manager.audio_buffers:
                                prev_buffer = websocket_manager.audio_buffers[prev_buffer_key]
                                
                                # Calculate current buffer duration
                                total_bytes = sum(len(chunk) for chunk in prev_buffer.audio_chunks)
                                audio_duration = total_bytes / prev_buffer.sample_rate
                                
                                # Only flush if we have at least 2 seconds of audio (prevent tiny chunks)
                                if audio_duration >= 1.0 and prev_buffer.first_speech_detected:
                                    queue_time = time.time()
                                    buffered_audio = prev_buffer.get_audio_data()

                                    # Calculate timing since last speech
                                    speaker_change_delay = queue_time - prev_buffer.last_speech_time if prev_buffer.last_speech_time else 0

                                    print(f"⏱️  TIMING - Speaker change flush for {last_speaker}:")
                                    print(f"   Audio duration: {audio_duration:.1f}s")
                                    print(f"   Speaker change delay: {speaker_change_delay:.2f}s")
                                    print(f"   Queue time: {time.strftime('%H:%M:%S', time.localtime(queue_time))}.{int((queue_time % 1) * 1000):03d}")

                                    prev_buffer.is_processing = True

                                    # Store queue time for later timing analysis
                                    if not hasattr(websocket_manager, '_transcription_queue_times'):
                                        websocket_manager._transcription_queue_times = {}
                                    websocket_manager._transcription_queue_times[f"{conference_id}_{last_speaker}_{int(queue_time * 1000)}"] = queue_time
                                    
                                    # Initialize queue and processor if needed
                                    if conference_id not in websocket_manager.transcription_queues:
                                        websocket_manager.transcription_queues[conference_id] = asyncio.Queue()
                                        processor_task = asyncio.create_task(
                                            websocket_manager._process_transcription_queue(conference_id)
                                        )
                                        websocket_manager.transcription_processors[conference_id] = processor_task
                                        print(f"Created transcription queue for conference {conference_id}")

                                    # Generate unique timestamp
                                    timestamp = f"{int(time.time())}_{random.randint(1000, 9999)}"
                                    
                                    # Add to queue (maintains order)
                                    await websocket_manager.transcription_queues[conference_id].put(
                                        (last_speaker, buffered_audio, timestamp)
                                    )
                                    print(f"📥 Queued {last_speaker} transcription (speaker-change, queue size: {websocket_manager.transcription_queues[conference_id].qsize()})")
                                    
                                    # Send transcription_queued message to create loading bubble
                                    await websocket_manager.send_transcription_queued("agent_channel", last_speaker, conference_id, timestamp)
                                    
                                    prev_buffer.reset()
                                else:
                                    print(f"Skipping speaker-change flush for {last_speaker} (only {audio_duration:.1f}s buffered, need >= 2.0s)")
                        
                        # Update last active speaker (only for speech, not silence)
                        if is_speech:
                            websocket_manager.last_active_speaker[conference_id] = speaker

                        # Get or create audio buffer for CURRENT speaker
                        buffer_key = f"{conference_id}_{speaker}"
                        if buffer_key not in websocket_manager.audio_buffers:
                            websocket_manager.audio_buffers[buffer_key] = AudioBuffer(conference_id, speaker)
                            print(f"✨ Created audio buffer for {speaker} in conference {conference_id}")

                        audio_buffer = websocket_manager.audio_buffers[buffer_key]
                        # Add chunk with VAD flag
                        audio_buffer.add_chunk(audio_data, is_speech=is_speech)

                        if is_speech:
                            # Send speaker activity notification only for actual speech
                            await websocket_manager.send_speaker_activity("agent_channel", speaker, conference_id)

                        # Check for silence-based transcription (3 seconds of silence)
                        if audio_buffer.should_transcribe_on_silence():
                            queue_time = time.time()
                            buffered_audio = audio_buffer.get_audio_data()
                            audio_duration = len(buffered_audio) / audio_buffer.sample_rate

                            # Calculate delay from last speech to queue decision
                            silence_detection_delay = queue_time - audio_buffer.last_speech_time if audio_buffer.last_speech_time else 0

                            print(f"⏱️  TIMING - Silence-based transcription trigger for {speaker}:")
                            print(f"   Audio duration: {audio_duration:.1f}s")
                            print(f"   Silence detection delay: {silence_detection_delay:.2f}s")
                            print(f"   Queue time: {time.strftime('%H:%M:%S', time.localtime(queue_time))}.{int((queue_time % 1) * 1000):03d}")

                            audio_buffer.is_processing = True

                            # Store queue time for later timing analysis
                            if not hasattr(websocket_manager, '_transcription_queue_times'):
                                websocket_manager._transcription_queue_times = {}
                            websocket_manager._transcription_queue_times[f"{conference_id}_{speaker}_{int(queue_time * 1000)}"] = queue_time
                            
                            # Initialize queue and processor if needed
                            if conference_id not in websocket_manager.transcription_queues:
                                websocket_manager.transcription_queues[conference_id] = asyncio.Queue()
                                processor_task = asyncio.create_task(
                                    websocket_manager._process_transcription_queue(conference_id)
                                )
                                websocket_manager.transcription_processors[conference_id] = processor_task
                                print(f"Created transcription queue for conference {conference_id}")

                            # Generate unique timestamp
                            timestamp = f"{int(time.time())}_{random.randint(1000, 9999)}"
                            
                            # Add to queue
                            await websocket_manager.transcription_queues[conference_id].put(
                                (speaker, buffered_audio, timestamp)
                            )
                            print(f"Queued {speaker} transcription (silence-based, queue size: {websocket_manager.transcription_queues[conference_id].qsize()})")
                            
                            # Send transcription_queued message
                            await websocket_manager.send_transcription_queued("agent_channel", speaker, conference_id, timestamp)
                            
                            audio_buffer.reset()

                        # Check if buffer is ready for transcription (max duration reached as fallback)
                        elif audio_buffer.should_transcribe():
                            buffered_audio = audio_buffer.get_audio_data()
                            audio_duration = len(buffered_audio) / audio_buffer.sample_rate
                            print(f"Max buffer duration reached for {speaker}, queueing {audio_duration:.1f}s")
                            audio_buffer.is_processing = True

                            # Initialize queue and processor if needed
                            if conference_id not in websocket_manager.transcription_queues:
                                websocket_manager.transcription_queues[conference_id] = asyncio.Queue()
                                # Start queue processor
                                processor_task = asyncio.create_task(
                                    websocket_manager._process_transcription_queue(conference_id)
                                )
                                websocket_manager.transcription_processors[conference_id] = processor_task
                                print(f"Created transcription queue for conference {conference_id}")

                            # Generate unique timestamp for this transcription
                            timestamp = f"{int(time.time())}_{random.randint(1000, 9999)}"
                            
                            # Add to queue (will be processed in order)
                            await websocket_manager.transcription_queues[conference_id].put(
                                (speaker, buffered_audio, timestamp)
                            )
                            print(f"Queued {speaker} transcription from max buffer (queue size: {websocket_manager.transcription_queues[conference_id].qsize()})")
                            
                            # Send transcription_queued message to create loading bubble in UI
                            await websocket_manager.send_transcription_queued("agent_channel", speaker, conference_id, timestamp)

                            audio_buffer.reset()
                    else:
                        # Log why speaker is unknown for debugging
                        if not hasattr(websocket_manager, '_unknown_speaker_logged'):
                            websocket_manager._unknown_speaker_logged = set()
                        
                        if participant_call_sid not in websocket_manager._unknown_speaker_logged:
                            print(f"Unknown speaker detected!")
                            print(f"CallSid from media: {participant_call_sid}")
                            print(f"Conference: {conference_id}")
                            print(f"Registered sessions: {websocket_manager.call_sessions}")
                            print(f"This audio will NOT be transcribed")
                            websocket_manager._unknown_speaker_logged.add(participant_call_sid)

            elif event == "stop":
                print(f"Stream stopped for conference {conference_id}")

                # Create lock if it doesn't exist
                if conference_id not in websocket_manager.cleanup_locks:
                    websocket_manager.cleanup_locks[conference_id] = asyncio.Lock()
                
                # Use lock to ensure only ONE WebSocket connection does cleanup
                async with websocket_manager.cleanup_locks[conference_id]:
                    # Check if cleanup already done
                    buffers_exist = any(
                        key.startswith(conference_id) 
                        for key in websocket_manager.audio_buffers.keys()
                    )
                    
                    if not buffers_exist:
                        print(f"Cleanup already completed by another connection")
                        break

                    # Wait a moment for any in-flight transcriptions to complete
                    await asyncio.sleep(0.5)

                    # Transcribe any remaining buffered audio before cleanup
                    for buffer_key in list(websocket_manager.audio_buffers.keys()):
                        if buffer_key.startswith(conference_id):
                            # Check if buffer still exists (race condition protection)
                            if buffer_key not in websocket_manager.audio_buffers:
                                print(f"⚠️  Buffer {buffer_key} already deleted")
                                continue
                                
                            audio_buffer = websocket_manager.audio_buffers[buffer_key]

                            # Calculate if we have enough audio to transcribe
                            total_audio_bytes = sum(len(chunk) for chunk in audio_buffer.audio_chunks)
                            audio_duration_seconds = total_audio_bytes / audio_buffer.sample_rate

                            # IMPROVED: Very low threshold to catch final short words like "bye"
                            # Changed from 2.0s → 0.8s → 0.5s minimum
                            if audio_duration_seconds >= 0.5 and audio_buffer.first_speech_detected:
                                print(f"Transcribing remaining {audio_duration_seconds:.1f}s of audio for {audio_buffer.speaker}")
                                buffered_audio = audio_buffer.get_audio_data()
                                
                                # Generate timestamp and create loading bubble for UI
                                timestamp = f"{int(time.time())}_{random.randint(1000, 9999)}"
                                await websocket_manager.send_transcription_queued("agent_channel", audio_buffer.speaker, conference_id, timestamp)
                                
                                # Transcribe synchronously to ensure it completes before cleanup
                                await websocket_manager.transcription_manager.transcribe_audio_buffer(
                                    conference_id, audio_buffer.speaker, buffered_audio, timestamp
                                )
                            else:
                                print(f"Discarding {audio_duration_seconds:.1f}s of buffered audio for {audio_buffer.speaker} (too short or no speech detected)")

                            # Safely delete buffer - may have been deleted by another connection
                            if buffer_key in websocket_manager.audio_buffers:
                                del websocket_manager.audio_buffers[buffer_key]

                    # Now cancel any background transcription tasks that might still be running
                    if conference_id in websocket_manager.transcription_tasks:
                        # Wait a bit more for any tasks to finish
                        await asyncio.sleep(1.0)

                        tasks_to_cancel = websocket_manager.transcription_tasks.get(conference_id, [])
                        unfinished_tasks = [task for task in tasks_to_cancel if not task.done()]
                        if unfinished_tasks:
                            print(f"Cancelling {len(unfinished_tasks)} unfinished transcription tasks")
                            for task in unfinished_tasks:
                                task.cancel()
                        
                        # Safely remove tasks
                        if conference_id in websocket_manager.transcription_tasks:
                            del websocket_manager.transcription_tasks[conference_id]

                    await websocket_manager.send_call_status("agent_channel", "call_ended", conference_id)

                # Clean up the lock after use
                if conference_id in websocket_manager.cleanup_locks:
                    del websocket_manager.cleanup_locks[conference_id]
                    
                break

    except WebSocketDisconnect:
        logger.info(f"Twilio WebSocket disconnected for conference: {conference_id}")
    finally:
        print(f"Cleaning up WebSocket resources for conference {conference_id}")

        # Cancel any pending transcription tasks
        if conference_id in websocket_manager.transcription_tasks:
            tasks_to_cancel = websocket_manager.transcription_tasks.get(conference_id, [])
            if tasks_to_cancel:
                print(f"Cancelling {len(tasks_to_cancel)} pending transcription tasks (finally block)")
                for task in tasks_to_cancel:
                    if not task.done():
                        task.cancel()
            
            # Safely remove
            if conference_id in websocket_manager.transcription_tasks:
                del websocket_manager.transcription_tasks[conference_id]

        # Stop transcription queue processor
        if conference_id in websocket_manager.transcription_queues:
            # Send stop signal to queue processor
            await websocket_manager.transcription_queues[conference_id].put((None, None, None))
            print(f"Sent stop signal to transcription queue for {conference_id}")
            
            # Wait for queue to finish processing
            if conference_id in websocket_manager.transcription_processors:
                processor_task = websocket_manager.transcription_processors[conference_id]
                try:
                    await asyncio.wait_for(processor_task, timeout=5.0)
                except asyncio.TimeoutError:
                    print(f"Transcription queue processor timeout, cancelling...")
                    processor_task.cancel()
                # Safely delete (may have been deleted by another connection)
                if conference_id in websocket_manager.transcription_processors:
                    del websocket_manager.transcription_processors[conference_id]
            
            # Safely delete queue (may have been deleted by another connection)
            if conference_id in websocket_manager.transcription_queues:
                del websocket_manager.transcription_queues[conference_id]
            print(f"Cleaned up transcription queue for {conference_id}")

        # Clean up buffers for this conference
        for buffer_key in list(websocket_manager.audio_buffers.keys()):
            if buffer_key.startswith(conference_id):
                # Safely delete - may have been deleted by another connection
                if buffer_key in websocket_manager.audio_buffers:
                    del websocket_manager.audio_buffers[buffer_key]

        # Clean up stream mappings
        streams_to_remove = [sid for sid, cid in websocket_manager.stream_to_call_mapping.items()
                            if cid in websocket_manager.call_sessions.get(conference_id, {}).values()]
        for stream_sid in streams_to_remove:
            del websocket_manager.stream_to_call_mapping[stream_sid]

        await websocket_manager.disconnect(websocket, channel)



async def handle_agent_websocket(websocket: WebSocket):
    """
    Handle agent UI WebSocket connections.

    Manages real-time communication with the agent interface including:
    - Call status updates
    - Transcription results
    - Speaker activity notifications
    - Provider configuration changes
    - End call requests
    """
    channel = "agent_channel"
    await websocket_manager.connect(websocket, channel)
    
    # Check if there's an active call and sync state with the newly connected agent
    try:
        client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
        
        # Check for any in-progress conferences
        active_conferences = client.conferences.list(status='in-progress', limit=10)
        
        if active_conferences:
            # If we have active conferences, check if they have 2 participants (both joined)
            for conf in active_conferences:
                participants = client.conferences(conf.sid).participants.list()
                if len(participants) == 2:
                    # Both participants are in the call - send call_active
                    print(f"Syncing state: Found active conference {conf.sid} with 2 participants on agent reconnect")
                    await websocket_manager.send_call_status("agent_channel", "call_active", conf.sid)
                    break  # Only sync the most recent active call
    except Exception as e:
        print(f"Could not sync call state on agent connect: {e}")
    
    try:
        # Keep the connection alive by waiting for messages or disconnection
        while True:
            try:
                # Wait for a message from the client (with timeout)
                message_text = await asyncio.wait_for(websocket.receive_text(), timeout=30.0)
                logger.debug(f"Received message from agent: {message_text}")
                
                # Process the message if needed
                try:
                    message = json.loads(message_text)
                    message_type = message.get("type")
                    
                    # Handle provider change
                    if message_type == "set_provider":
                        provider = message.get("provider", "groq")
                        websocket_manager.transcription_provider = provider
                        print(f"Transcription provider changed to: {provider}")
                        # Send confirmation
                        await websocket.send_text(json.dumps({
                            "type": "provider_updated",
                            "provider": provider
                        }))

                    # Handle domain change
                    elif message_type == "set_domain":
                        domain = message.get("domain", "bank")
                        websocket_manager.domain = domain
                        logger.info(f"Domain changed to: {domain}")
                        # Send confirmation
                        await websocket.send_text(json.dumps({
                            "type": "domain_updated",
                            "domain": domain
                        }))

                    # Handle end call request
                    elif message_type == "end_call":
                        conference_name = message.get("conference_name")
                        if conference_name:
                            print(f"Received end_call request for conference: {conference_name}")
                            await websocket_manager.end_call(conference_name)
                        else:
                            print(f"end_call request missing conference_name")
                            # Try to find active conference from call_sessions
                            if websocket_manager.call_sessions:
                                # Get the first active conference (assuming single call at a time)
                                for conf_id in websocket_manager.call_sessions.keys():
                                    print(f"Found active conference: {conf_id}, attempting to end")
                                    await websocket_manager.end_call(conf_id)
                                    break
                except json.JSONDecodeError:
                    logger.warning(f"Received non-JSON message: {message_text}")
                    
            except asyncio.TimeoutError:
                # Send a ping to keep connection alive
                try:
                    await websocket.send_text(json.dumps({"type": "ping"}))
                except:
                    break
            except WebSocketDisconnect:
                break
    except WebSocketDisconnect:
        logger.info("Agent WebSocket disconnected")
    except Exception as e:
        logger.error(f"Error in agent WebSocket handler: {e}")
    finally:
        await websocket_manager.disconnect(websocket, channel)