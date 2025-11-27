"""
Speech-to-Text (STT) service implementations for Whisper models.

This service follows the abstract base class pattern used in llm_service.py,
providing a unified interface for multiple STT providers (OpenAI, Groq).
"""
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any
import asyncio
import logging
import io
import time
from datetime import datetime
from openai import OpenAI
from groq import Groq
from app.core.config import settings
from app.models.stt import TranscriptionResponse

logger = logging.getLogger(__name__)


class STTService(ABC):
    """Abstract base class for Speech-to-Text services"""

    @abstractmethod
    async def transcribe_audio(
        self,
        audio_data: bytes,
        channel: str,
        language: Optional[str] = None
    ) -> TranscriptionResponse:
        """
        Transcribe audio data to text.

        Args:
            audio_data: Raw audio bytes (WAV, MP3, WebM, etc.)
            channel: Audio channel identifier ("customer" or "agent")
            language: Optional ISO 639-1 language code (e.g., "en", "es")

        Returns:
            TranscriptionResponse with transcribed text and metadata
        """
        pass

    @abstractmethod
    def get_provider_name(self) -> str:
        """Return the provider name"""
        pass

    @abstractmethod
    def get_model_name(self) -> str:
        """Return the model name"""
        pass


class OpenAISTTService(STTService):
    """OpenAI Whisper service for speech-to-text"""

    def __init__(self) -> None:
        self.model_id = settings.OPENAI_WHISPER_MODEL
        try:
            self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
        except Exception as e:
            logger.error(f"Failed to initialize OpenAI client: {str(e)}")
            raise

    async def transcribe_audio(
        self,
        audio_data: bytes,
        channel: str,
        language: Optional[str] = None
    ) -> TranscriptionResponse:
        """
        Transcribe audio using OpenAI Whisper API.

        OpenAI Whisper supports various audio formats: mp3, mp4, mpeg, mpga, m4a, wav, webm
        Max file size: 25MB
        """
        try:
            # Create a file-like object from audio bytes
            # OpenAI API requires a file-like object with a name attribute
            audio_file = io.BytesIO(audio_data)
            audio_file.name = "audio.wav"  # Provide a default filename

            # Prepare transcription parameters
            transcribe_params = {
                "model": self.model_id,
                "file": audio_file,
                "response_format": "verbose_json",  # Get duration and other metadata
            }

            # Add language if specified
            if language:
                transcribe_params["language"] = language

            # Call OpenAI Whisper API with timing
            # Run in thread pool to avoid blocking the event loop
            logger.info(f"Transcribing audio for channel: {channel} using OpenAI Whisper")
            start_time = time.time()
            transcription = await asyncio.to_thread(
                self.client.audio.transcriptions.create,
                **transcribe_params
            )
            end_time = time.time()
            latency_ms = (end_time - start_time) * 1000

            # Extract text from response
            transcribed_text = transcription.text if hasattr(transcription, 'text') else str(transcription)

            # Calculate cost (OpenAI: $0.006 per minute, rounded to nearest second)
            audio_duration = transcription.duration if hasattr(transcription, 'duration') else None
            if audio_duration is not None:
                # Round to nearest second
                rounded_seconds = round(audio_duration)
                # Calculate cost: $0.006 per minute = $0.0001 per second
                cost_usd = rounded_seconds * 0.0001
                log_msg = f"in {latency_ms:.2f}ms (duration: {audio_duration:.2f}s, cost: ${cost_usd:.6f})"
            else:
                # No duration available, cost cannot be calculated
                cost_usd = 0.0
                log_msg = f"in {latency_ms:.2f}ms (duration unknown, cost: ${cost_usd:.6f})"

            # Build response
            response = TranscriptionResponse(
                text=transcribed_text,
                channel=channel,
                provider=self.get_provider_name(),
                model=self.model_id,
                duration_seconds=audio_duration,
                language=language or transcription.language if hasattr(transcription, 'language') else None,
                latency_ms=latency_ms,
                cost_usd=cost_usd,
                timestamp=datetime.now()
            )

            logger.info(
                f"Successfully transcribed {len(audio_data)} bytes for {channel} channel {log_msg}"
            )
            return response

        except Exception as e:
            logger.error(f"OpenAI Whisper transcription error for {channel}: {str(e)}")
            raise Exception(f"OpenAI Whisper transcription failed: {str(e)}")

    def get_provider_name(self) -> str:
        return "openai"

    def get_model_name(self) -> str:
        return f"openai/{self.model_id}"


class GroqSTTService(STTService):
    """Groq Whisper service for speech-to-text"""

    def __init__(self) -> None:
        self.model_id = settings.GROQ_WHISPER_MODEL
        try:
            self.client = Groq(api_key=settings.GROQ_API_KEY)
        except Exception as e:
            logger.error(f"Failed to initialize Groq client: {str(e)}")
            raise

    async def transcribe_audio(
        self,
        audio_data: bytes,
        channel: str,
        language: Optional[str] = None
    ) -> TranscriptionResponse:
        """
        Transcribe audio using Groq Whisper API.

        Groq Whisper supports: flac, mp3, mp4, mpeg, mpga, m4a, ogg, wav, webm
        """
        try:
            # Create a file-like object from audio bytes
            audio_file = io.BytesIO(audio_data)
            audio_file.name = "audio.wav"  # Provide a default filename

            # Prepare transcription parameters
            # Note: Groq uses similar API to OpenAI (Whisper standard)
            transcribe_params = {
                "model": self.model_id,
                "file": audio_file,
            }

            # Add language if specified
            if language:
                transcribe_params["language"] = language

            # Add response format for more detailed output
            transcribe_params["response_format"] = "verbose_json"  # Get more metadata

            # Call Groq Whisper API with timing
            # Run in thread pool to avoid blocking the event loop
            logger.info(f"Transcribing audio for channel: {channel} using Groq Whisper")
            start_time = time.time()
            transcription = await asyncio.to_thread(
                self.client.audio.transcriptions.create,
                **transcribe_params
            )
            end_time = time.time()
            latency_ms = (end_time - start_time) * 1000

            # Extract text from response
            transcribed_text = transcription.text if hasattr(transcription, 'text') else str(transcription)

            # Calculate cost (Groq: $0.111 per hour, minimum 10s, rounded to nearest second)
            audio_duration = transcription.duration if hasattr(transcription, 'duration') else None
            if audio_duration is not None:
                # Round to nearest second
                rounded_seconds = round(audio_duration)
                # Apply minimum of 10 seconds
                billable_seconds = max(rounded_seconds, 10)
                # Calculate cost: $0.111 per hour = $0.0000308333... per second
                cost_usd = billable_seconds * (0.111 / 3600)
                log_msg = f"in {latency_ms:.2f}ms (duration: {audio_duration:.2f}s, billable: {billable_seconds}s, cost: ${cost_usd:.6f})"
            else:
                cost_usd = 0.0
                log_msg = f"in {latency_ms:.2f}ms (duration unknown, cost: ${cost_usd:.6f})"

            # Build response with metadata
            response = TranscriptionResponse(
                text=transcribed_text,
                channel=channel,
                provider=self.get_provider_name(),
                model=self.model_id,
                duration_seconds=audio_duration,
                language=language or transcription.language if hasattr(transcription, 'language') else None,
                latency_ms=latency_ms,
                cost_usd=cost_usd,
                timestamp=datetime.now()
            )

            logger.info(
                f"Successfully transcribed {len(audio_data)} bytes for {channel} channel using Groq {log_msg}"
            )
            return response

        except Exception as e:
            logger.error(f"Groq Whisper transcription error for {channel}: {str(e)}")
            raise Exception(f"Groq Whisper transcription failed: {str(e)}")

    def get_provider_name(self) -> str:
        return "groq"

    def get_model_name(self) -> str:
        return f"groq/{self.model_id}"


class STTServiceFactory:
    """Factory class to create STT service instances based on provider name"""

    @staticmethod
    def create_service(provider: str) -> STTService:
        """
        Create an STT service instance based on provider name.

        Args:
            provider: Provider name ("openai" or "groq")

        Returns:
            STTService instance

        Raises:
            ValueError: If provider is not supported
        """
        provider = provider.lower()

        if provider == "openai":
            return OpenAISTTService()
        elif provider == "groq":
            return GroqSTTService()
        else:
            raise ValueError(
                f"Unsupported STT provider: {provider}. "
                f"Valid providers are: openai, groq"
            )


# Convenience function for getting the default STT service
def get_default_stt_service() -> STTService:
    """Get the default STT service based on configuration"""
    provider = settings.STT_PROVIDER
    logger.info(f"Creating default STT service with provider: {provider}")
    return STTServiceFactory.create_service(provider)