"""
Twilio API endpoints for handling voice calls, conferences, and WebRTC connections.

This module provides endpoints for:
- Generating access tokens for Twilio Voice SDK
- Handling inbound calls and conference setup
- Managing conference status callbacks (join, leave, speech events)
- Connecting agents to conferences via WebRTC
- Test endpoints for development
"""

import logging

from fastapi import APIRouter, Request, Response, BackgroundTasks
from pydantic import BaseModel
from twilio.jwt.access_token import AccessToken
from twilio.jwt.access_token.grants import VoiceGrant
from twilio.rest import Client
from twilio.twiml.voice_response import Dial, VoiceResponse

from app.core.config import settings
from app.services.websocket_manager import websocket_manager

logger = logging.getLogger(__name__)

router = APIRouter()

# Twilio client
client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)

AGENT_CLIENT_ID = "agent_callcenter"
CONFERENCE_NAME_PREFIX = "room_"
MAX_CONFERENCE_NAME_LENGTH = 30

class TokenResponse(BaseModel):
    token: str
    identity: str


def create_safe_conference_name(call_sid: str) -> str:
    safe_call_sid = ''.join(c for c in call_sid if c.isalnum() or c == '_')
    conference_name = f"{CONFERENCE_NAME_PREFIX}{safe_call_sid}"[:MAX_CONFERENCE_NAME_LENGTH]
    return conference_name


def create_error_twiml(message: str) -> str:
    response = VoiceResponse()
    response.say(message)
    response.hangup()
    return str(response)


def is_agent_participant(call_from: str) -> bool:
    """
    Identify if a participant is an agent based on their 'from' field.
    Agent can be identified by:
    1. Starting with "client:" (WebRTC)
    2. Being the agent identity directly (e.g., "agent_callcenter")
    3. Not being a phone number (phone numbers start with +)
    """
    if not call_from:
        logger.warning("is_agent_participant: call_from is empty/None, returning False")
        return False

    call_from_str = str(call_from).strip()
    logger.info(f"is_agent_participant: checking '{call_from_str}'")

    # WebRTC clients start with "client:"
    if call_from_str.startswith("client:"):
        logger.info(f"  → Identified as AGENT (WebRTC client)")
        return True

    # Agent identity without "client:" prefix
    if call_from_str == "agent_callcenter" or call_from_str.startswith("agent_"):
        logger.info(f"  → Identified as AGENT (agent identity)")
        return True

    # Phone numbers (customers) start with +
    if call_from_str.startswith("+"):
        logger.info(f"  → Identified as CUSTOMER (phone number)")
        return False

    # Default: if it doesn't look like a phone number, assume it's an agent
    # This is a fallback - log it as it might be unexpected
    logger.warning(f"  → Defaulting to AGENT (doesn't match known patterns: '{call_from_str}')")
    return not call_from_str.startswith("+")


async def handle_participant_join(
    conference_sid: str,
    conference_name: str,
    participant_call_sid: str
):
    participants = client.conferences(conference_sid).participants.list()

    logger.info(f"PARTICIPANT JOIN - Conference: {conference_sid} / {conference_name}")
    logger.info(f"Participant CallSid: {participant_call_sid}")
    logger.info(f"Current participants count: {len(participants)}")

    if settings.NGROK_HOST and conference_name:
        stream_url = f"wss://{settings.NGROK_HOST}/ws/twilio/{conference_name}"
        try:
            stream = client.calls(participant_call_sid).streams.create(
                url=stream_url,
                track='inbound_track'
            )
            logger.info(f"Started media stream {stream.sid} on participant {participant_call_sid} (inbound_track)")
        except Exception as e:
            logger.error(f"Failed to start media stream on {participant_call_sid}: {e}")

    try:
        call = client.calls(participant_call_sid).fetch()

        # Try multiple ways to get the 'from' number (Twilio SDK variations)
        from_number = None
        if hasattr(call, 'from_'):
            from_number = call.from_
        elif hasattr(call, 'from_formatted'):
            from_number = call.from_formatted
        elif hasattr(call, '_properties') and 'from' in call._properties:
            from_number = call._properties['from']

        if not from_number:
            raise AttributeError("Could not extract 'from' number from call object")

        is_agent = is_agent_participant(from_number)

        logger.info(f"Participant details:")
        logger.info(f"CallSid: {participant_call_sid}")
        logger.info(f"From: {from_number}")
        logger.info(f"Is Agent: {is_agent}")

        session = websocket_manager.call_sessions.get(conference_sid, {})
        if is_agent:
            logger.info(f"Identified AGENT: {participant_call_sid}")
            # Preserve existing customer_sid if it exists
            customer_sid = session.get('customer_sid')
            websocket_manager.register_call_session(conference_sid, customer_sid=customer_sid, agent_sid=participant_call_sid)
            if conference_name:
                # Also register with conference_name, preserving existing customer_sid
                name_session = websocket_manager.call_sessions.get(conference_name, {})
                name_customer_sid = name_session.get('customer_sid') or customer_sid
                websocket_manager.register_call_session(conference_name, customer_sid=name_customer_sid, agent_sid=participant_call_sid)
        else:
            logger.info(f"Identified CUSTOMER: {participant_call_sid}")
            # Preserve existing agent_sid if it exists
            agent_sid = session.get('agent_sid')
            websocket_manager.register_call_session(conference_sid, customer_sid=participant_call_sid, agent_sid=agent_sid)
            if conference_name:
                # Also register with conference_name, preserving existing agent_sid
                name_session = websocket_manager.call_sessions.get(conference_name, {})
                name_agent_sid = name_session.get('agent_sid') or agent_sid
                websocket_manager.register_call_session(conference_name, customer_sid=participant_call_sid, agent_sid=name_agent_sid)

    except Exception as e:
        logger.warning(f"Could not fetch call details for {participant_call_sid}: {e}")
        logger.warning(f"Using fallback: checking participant 'from' field from conference")

        # FALLBACK: Try to get 'from' field from participant object in conference
        try:
            # Find the participant by call_sid
            participant = next((p for p in participants if p.call_sid == participant_call_sid), None)

            if participant:
                # Try to get 'from' field from participant
                from_number = None
                if hasattr(participant, 'from_'):
                    from_number = participant.from_
                elif hasattr(participant, '_properties') and 'from' in participant._properties:
                    from_number = participant._properties['from']

                if from_number:
                    is_agent = is_agent_participant(from_number)
                    logger.info(f"Fallback identified from participant: {from_number}, is_agent: {is_agent}")

                    session = websocket_manager.call_sessions.get(conference_sid, {})
                    if is_agent:
                        logger.info(f"Identified AGENT (fallback): {participant_call_sid}")
                        # Preserve existing customer_sid if it exists
                        customer_sid = session.get('customer_sid')
                        websocket_manager.register_call_session(conference_sid, customer_sid=customer_sid, agent_sid=participant_call_sid)
                        if conference_name:
                            # Also register with conference_name, preserving existing customer_sid
                            name_session = websocket_manager.call_sessions.get(conference_name, {})
                            name_customer_sid = name_session.get('customer_sid') or customer_sid
                            websocket_manager.register_call_session(conference_name, customer_sid=name_customer_sid, agent_sid=participant_call_sid)
                    else:
                        logger.info(f"Identified CUSTOMER (fallback): {participant_call_sid}")
                        # Preserve existing agent_sid if it exists
                        agent_sid = session.get('agent_sid')
                        websocket_manager.register_call_session(conference_sid, customer_sid=participant_call_sid, agent_sid=agent_sid)
                        if conference_name:
                            # Also register with conference_name, preserving existing agent_sid
                            name_session = websocket_manager.call_sessions.get(conference_name, {})
                            name_agent_sid = name_session.get('agent_sid') or agent_sid
                            websocket_manager.register_call_session(conference_name, customer_sid=participant_call_sid, agent_sid=name_agent_sid)
                else:
                    logger.error(f"Could not extract 'from' field from participant {participant_call_sid}")
            else:
                logger.error(f"Could not find participant {participant_call_sid} in conference participants list")
        except Exception as fallback_error:
            logger.error(f"Fallback logic failed: {fallback_error}")


    if len(participants) == 2:
        logger.info(f"Both participants joined conference {conference_sid}")
        
        # Validate session registration
        session = websocket_manager.call_sessions.get(conference_sid, {})
        customer_sid = session.get('customer_sid')
        agent_sid = session.get('agent_sid')
        
        if customer_sid and agent_sid:
            if customer_sid == agent_sid:
                logger.error(f"CRITICAL: customer_sid and agent_sid are the same! {customer_sid}")
            else:
                logger.info(f"✓ Session validated: Customer={customer_sid}, Agent={agent_sid}")
        else:
            logger.warning(f"⚠ Session incomplete: Customer={customer_sid}, Agent={agent_sid}")
        
        # Also check conference_name session
        if conference_name:
            name_session = websocket_manager.call_sessions.get(conference_name, {})
            name_customer_sid = name_session.get('customer_sid')
            name_agent_sid = name_session.get('agent_sid')
            if name_customer_sid and name_agent_sid:
                if name_customer_sid == name_agent_sid:
                    logger.error(f"CRITICAL: conference_name session has same SIDs! {name_customer_sid}")
                else:
                    logger.info(f"✓ Conference name session validated: Customer={name_customer_sid}, Agent={name_agent_sid}")
            else:
                logger.warning(f"⚠ Conference name session incomplete: Customer={name_customer_sid}, Agent={name_agent_sid}")
        
        await websocket_manager.send_call_status("agent_channel", "call_active", conference_sid)


async def handle_participant_leave(conference_sid: str):
   
    participants = client.conferences(conference_sid).participants.list()
    logger.info(f"Participant left conference {conference_sid}")

    if len(participants) == 0:
        logger.info(f"Conference {conference_sid} is empty, ending call")
        await websocket_manager.send_call_status("agent_channel", "call_ended", conference_sid)


async def handle_speech_start(conference_sid: str, conference_name: str, participant_call_sid: str):

    # Try both conference_name and conference_sid for speaker role lookup
    speaker = websocket_manager.get_speaker_role(conference_name or conference_sid, participant_call_sid)
    if speaker == "unknown":
        speaker = websocket_manager.get_speaker_role(conference_sid, participant_call_sid)

    if speaker != "unknown":
        logger.info(f"{speaker} started speaking in conference {conference_sid}")
        # Trigger recording start for this speaker
        if conference_name:
            websocket_manager.on_speaker_speech_start(conference_name, speaker)
        await websocket_manager.send_speaker_activity("agent_channel", speaker, conference_sid)


async def handle_speech_stop(conference_sid: str, conference_name: str, participant_call_sid: str):
   
    speaker = websocket_manager.get_speaker_role(conference_sid, participant_call_sid)
    logger.info(f"{speaker} stopped speaking in conference {conference_sid}")

    if speaker != "unknown" and conference_name:
        await websocket_manager.on_speaker_speech_stop(conference_name, speaker)


async def handle_conference_start(conference_sid: str):
    logger.info(f"Conference {conference_sid} started")
    await websocket_manager.send_call_status("agent_channel", "call_active", conference_sid)


async def handle_conference_end(conference_sid: str):
    logger.info(f"Conference {conference_sid} ended")
    await websocket_manager.send_call_status("agent_channel", "call_ended", conference_sid)
    if conference_sid in websocket_manager.call_sessions:
        del websocket_manager.call_sessions[conference_sid]


@router.post("/twilio/token")
async def get_twilio_token():
    """
    Generate a Twilio access token for the agent to connect via Twilio Voice SDK.

    Returns:
        TokenResponse: Contains the JWT token and identity for the agent
    """
    try:
        access_token = AccessToken(
            settings.TWILIO_ACCOUNT_SID,
            settings.TWILIO_API_KEY,
            settings.TWILIO_API_SECRET,
            identity=AGENT_CLIENT_ID
        )
        voice_grant = VoiceGrant(
            outgoing_application_sid=settings.TWILIO_TWIML_APP_SID,
            incoming_allow=True
        )
        access_token.add_grant(voice_grant)

        logger.info(f"Generated Twilio token for agent: {AGENT_CLIENT_ID}")
        return TokenResponse(token=access_token.to_jwt(), identity=AGENT_CLIENT_ID)
    except Exception as e:
        logger.error(f"Failed to generate Twilio token: {e}")
        return Response(status_code=500, content="Failed to generate token")


@router.post("/twilio/inbound-call")
async def handle_inbound_call(request: Request, background_tasks: BackgroundTasks):
    """
    Handle inbound customer calls and create a conference.

    This endpoint:
    1. Creates a unique conference name from the CallSid
    2. Notifies the agent UI of the incoming call
    3. Returns TwiML to connect the customer to a conference room

    The customer will hear hold music until the agent joins.
    """
    form_data = await request.form()
    customer_call_sid = form_data.get('CallSid')
    customer_from = form_data.get('From')

   
    conference_name = create_safe_conference_name(customer_call_sid)

    logger.info(f"Inbound call from {customer_from} (CallSid: {customer_call_sid})")
    logger.info(f"Conference name: {conference_name}")
    logger.debug(f"Webhook URL: {settings.TWILIO_WEBHOOK_URL}")

    try:
        # Notify agent UI asynchronously
        background_tasks.add_task(
            websocket_manager.notify_agent_of_inbound_call,
            conference_name=conference_name,
            customer_from=customer_from
        )

        # Build TwiML response
        response = VoiceResponse()
        response.say("Thank you for calling. Please wait while we connect you to an agent.")

        # Configure conference for customer
        dial = Dial()
        dial.conference(
            conference_name,
            start_conference_on_enter=False,  # Customer waits for agent
            end_conference_on_exit=True,      # Conference ends when customer leaves
            status_callback=f"{settings.TWILIO_WEBHOOK_URL}/api/v1/twilio/conference-status",
            status_callback_event="start end join leave participant-join participant-leave speaker",
            wait_url="http://twimlets.com/holdmusic?Bucket=com.twilio.music.ambient",
            wait_method="GET"
        )
        response.append(dial)

        logger.info(f"Conference created. Media stream will start on participant-join event")

        return Response(content=str(response), media_type="application/xml")

    except Exception as e:
        logger.error(f"Error handling inbound call: {e}", exc_info=True)
        return Response(
            content=create_error_twiml("We're sorry, there was an error connecting your call. Please try again later."),
            media_type="application/xml"
        )

@router.post("/twilio/agent-connect")
async def handle_agent_connect(request: Request):
    """
    Connect the agent to a conference via Twilio Voice SDK.

    This endpoint is called when the agent accepts a call from the UI.
    It returns TwiML to connect the agent's WebRTC session to the conference.
    """
    form_data = await request.form()
    conference_name = form_data.get('To') or form_data.get('conference_name')

    logger.info(f"Agent connecting to conference: {conference_name}")
    logger.debug(f"Agent connect form data: {dict(form_data)}")

    if not conference_name:
        logger.error("No conference name provided in agent-connect request")
        return Response(
            content=create_error_twiml("Error: No conference name provided"),
            media_type="application/xml"
        )

    response = VoiceResponse()
    dial = Dial()
    dial.conference(
        name=conference_name,
        start_conference_on_enter=True,   # Agent starts the conference
        end_conference_on_exit=True,      # Conference ends when agent leaves
        status_callback=f"{settings.TWILIO_WEBHOOK_URL}/api/v1/twilio/conference-status",
        status_callback_event="start end join leave participant-join participant-leave speaker"
    )
    response.append(dial)

    return Response(content=str(response), media_type="application/xml")


@router.post("/twilio/conference-status")
async def handle_conference_status(request: Request):
    """
    Handle conference status callbacks from Twilio.

    This endpoint receives events for:
    - participant-join/leave: When participants enter or exit the conference
    - participant-speech-start/stop: Voice activity detection events
    - conference-start/end: Overall conference lifecycle events

    These events are used to:
    - Start media streams for transcription
    - Track participant roles (agent vs customer)
    - Manage transcription triggers
    - Update the UI with call status
    """
    form_data = await request.form()
    conference_sid = form_data.get("ConferenceSid")
    conference_name = form_data.get("FriendlyName")
    status = form_data.get("StatusCallbackEvent")

    logger.info(f"Conference callback - SID={conference_sid}, Name={conference_name}, Event={status}")
    logger.debug(f"Callback form data: {dict(form_data)}")

    try:
        if status in ("participant-join", "join"):
            participant_call_sid = form_data.get("CallSid")
            await handle_participant_join(conference_sid, conference_name, participant_call_sid)

        elif status in ("participant-leave", "leave"):
            await handle_participant_leave(conference_sid)

        elif status == "participant-speech-start":
            participant_call_sid = form_data.get("CallSid")
            await handle_speech_start(conference_sid, conference_name, participant_call_sid)

        elif status == "participant-speech-stop":
            participant_call_sid = form_data.get("CallSid")
            await handle_speech_stop(conference_sid, conference_name, participant_call_sid)

        elif status in ("conference-start", "start"):
            await handle_conference_start(conference_sid)

        elif status in ("conference-end", "end"):
            await handle_conference_end(conference_sid)

        return Response(content="OK", media_type="text/plain")

    except Exception as e:
        logger.error(f"Error handling conference status: {e}", exc_info=True)
        return Response(content="ERROR", media_type="text/plain", status_code=500)
