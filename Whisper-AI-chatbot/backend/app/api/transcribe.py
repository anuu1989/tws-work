"""
API endpoints for audio transcription using Speech-to-Text (STT) services.
"""
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from typing import Optional, Literal
import logging
from app.services.stt_service import STTServiceFactory, get_default_stt_service
from app.models.stt import TranscriptionResponse

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/transcribe", response_model=TranscriptionResponse)
async def transcribe_audio_file(
    file: UploadFile = File(..., description="Audio file to transcribe (WAV, MP3, WebM, etc.)"),
    channel: Literal["customer", "agent"] = Form(..., description="Audio channel (customer or agent)"),
    provider: Optional[Literal["openai", "groq"]] = Form(None, description="STT provider (defaults to config setting)"),
    language: Optional[str] = Form(None, description="Language code (e.g., 'en', 'es')")
):
    """
    Transcribe an audio file to text using Whisper STT.

    This endpoint accepts audio files and returns transcribed text along with metadata.
    The audio is tracked by channel (customer or agent) for proper context.

    Parameters:
    - **file**: Audio file upload (supports: WAV, MP3, MP4, WebM, M4A, MPEG, MPGA, OGG)
    - **channel**: Which audio channel this is from ("customer" or "agent")
    - **provider**: STT provider to use ("openai" or "groq", defaults to STT_PROVIDER config)
    - **language**: Optional ISO 639-1 language code (e.g., "en", "es", "fr")

    Returns:
    - Transcribed text with metadata including channel, provider, model, duration, etc.

    Example:
    ```bash
    curl -X POST "http://localhost:8000/api/v1/transcribe" \\
      -F "file=@customer_audio.wav" \\
      -F "channel=customer" \\
      -F "provider=openai" \\
      -F "language=en"
    ```
    """
    try:
        # Read audio file
        logger.info(f"Received transcription request for {channel} channel using {provider or 'default'} provider")
        audio_data = await file.read()

        if len(audio_data) == 0:
            raise HTTPException(status_code=400, detail="Empty audio file provided")

        # Get STT service
        if provider:
            stt_service = STTServiceFactory.create_service(provider)
        else:
            stt_service = get_default_stt_service()

        # Transcribe audio
        logger.info(f"Transcribing {len(audio_data)} bytes from {file.filename} ({channel} channel)")
        response = await stt_service.transcribe_audio(
            audio_data=audio_data,
            channel=channel,
            language=language
        )

        logger.info(f"Successfully transcribed {channel} audio: {len(response.text)} characters")
        return response

    except HTTPException:
        # Re-raise HTTPExceptions as-is
        raise

    except ValueError as e:
        # Invalid provider or channel
        logger.error(f"Validation error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))

    except Exception as e:
        # STT service errors or other issues
        logger.error(f"Transcription failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Transcription failed: {str(e)}"
        )


@router.post("/transcribe/batch", response_model=dict)
async def transcribe_audio_files_batch(
    customer_file: Optional[UploadFile] = File(None, description="Customer audio file"),
    agent_file: Optional[UploadFile] = File(None, description="Agent audio file"),
    provider: Optional[Literal["openai", "groq"]] = Form(None, description="STT provider"),
    language: Optional[str] = Form(None, description="Language code")
):
    """
    Transcribe multiple audio files in batch (customer and/or agent).

    This endpoint allows you to transcribe both customer and agent audio
    in a single request, which is useful for processing recorded conversations.

    Parameters:
    - **customer_file**: Optional audio file from customer channel
    - **agent_file**: Optional audio file from agent channel
    - **provider**: STT provider to use ("openai" or "groq")
    - **language**: Optional ISO 639-1 language code

    Returns:
    - Dictionary with transcriptions for each channel provided

    Example:
    ```bash
    curl -X POST "http://localhost:8000/api/v1/transcribe/batch" \\
      -F "customer_file=@customer.wav" \\
      -F "agent_file=@agent.wav" \\
      -F "provider=openai"
    ```
    """
    try:
        if not customer_file and not agent_file:
            raise HTTPException(
                status_code=400,
                detail="At least one audio file (customer or agent) must be provided"
            )

        # Get STT service
        if provider:
            stt_service = STTServiceFactory.create_service(provider)
        else:
            stt_service = get_default_stt_service()

        results = {}

        # Transcribe customer audio if provided
        if customer_file:
            logger.info(f"Transcribing customer audio: {customer_file.filename}")
            customer_data = await customer_file.read()
            if len(customer_data) > 0:
                customer_response = await stt_service.transcribe_audio(
                    audio_data=customer_data,
                    channel="customer",
                    language=language
                )
                results["customer"] = customer_response
                logger.info(f"Customer transcription: {len(customer_response.text)} characters")

        # Transcribe agent audio if provided
        if agent_file:
            logger.info(f"Transcribing agent audio: {agent_file.filename}")
            agent_data = await agent_file.read()
            if len(agent_data) > 0:
                agent_response = await stt_service.transcribe_audio(
                    audio_data=agent_data,
                    channel="agent",
                    language=language
                )
                results["agent"] = agent_response
                logger.info(f"Agent transcription: {len(agent_response.text)} characters")

        if not results:
            raise HTTPException(
                status_code=400,
                detail="All provided audio files were empty"
            )

        return results

    except HTTPException:
        # Re-raise HTTPExceptions as-is
        raise

    except ValueError as e:
        logger.error(f"Validation error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))

    except Exception as e:
        logger.error(f"Batch transcription failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Batch transcription failed: {str(e)}"
        )


@router.get("/transcribe/providers")
async def get_available_providers():
    """
    Get list of available STT providers and their configurations.

    Returns:
    - List of available providers with their models and capabilities

    Example:
    ```bash
    curl "http://localhost:8000/api/v1/transcribe/providers"
    ```
    """
    from app.core.config import settings

    return {
        "providers": [
            {
                "name": "openai",
                "model": settings.OPENAI_WHISPER_MODEL,
                "description": "OpenAI Whisper API - High accuracy, supports 98 languages",
                "supported_formats": ["mp3", "mp4", "mpeg", "mpga", "m4a", "wav", "webm"],
                "max_file_size_mb": 25,
                "cost_per_minute": 0.006
            },
            {
                "name": "groq",
                "model": settings.GROQ_WHISPER_MODEL,
                "description": "Groq Whisper - Fast inference, free tier available",
                "supported_formats": ["flac", "mp3", "mp4", "mpeg", "mpga", "m4a", "ogg", "wav", "webm"],
                "max_file_size_mb": None,  # Check Groq's limits
                "cost_per_minute": "Free tier available"
            }
        ],
        "default_provider": settings.STT_PROVIDER,
        "default_language": settings.STT_LANGUAGE
    }