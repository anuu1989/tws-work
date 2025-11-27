# STT (Speech-to-Text) Service Usage Guide

This document explains how to use the STT service in your application for transcribing audio from customer and agent channels.

## Architecture Overview

The STT service follows the same abstract base class pattern as the LLM service:

```
STTService (Abstract Base Class)
├── OpenAISTTService (OpenAI Whisper API)
└── GroqSTTService (Groq Whisper API)
```

### Key Features

- **Dual-channel support**: Tracks whether audio is from "customer" or "agent" channel
- **Multi-provider support**: Choose between OpenAI Whisper or Groq Whisper
- **Factory pattern**: Easy instantiation with `STTServiceFactory`
- **Type-safe**: Full Pydantic model validation
- **Language support**: Optional language specification (ISO 639-1 codes)

## Configuration

Add these settings to your `.env` file:

```bash
# STT Configuration
STT_PROVIDER=openai  # or "groq"
OPENAI_WHISPER_MODEL=whisper-1
GROQ_WHISPER_MODEL=whisper-large-v3
STT_LANGUAGE=en  # Default language (optional)

# API Keys (already configured in your project)
OPENAI_API_KEY=your_openai_api_key
GROQ_API_KEY=your_groq_api_key
```

## Basic Usage

### 1. Using the Default Service

```python
from app.services.stt_service import get_default_stt_service

# Get the default STT service (based on STT_PROVIDER in settings)
stt_service = get_default_stt_service()

# Transcribe audio from customer channel
audio_data = b"...raw audio bytes..."
response = await stt_service.transcribe_audio(
    audio_data=audio_data,
    channel="customer",
    language="en"  # Optional
)

print(f"Customer said: {response.text}")
print(f"Channel: {response.channel}")
print(f"Provider: {response.provider}")
print(f"Duration: {response.duration_seconds}s")
```

### 2. Using a Specific Provider

```python
from app.services.stt_service import STTServiceFactory

# Create OpenAI service
openai_stt = STTServiceFactory.create_service("openai")

# Transcribe agent audio
response = await openai_stt.transcribe_audio(
    audio_data=agent_audio_bytes,
    channel="agent"
)

# Create Groq service
groq_stt = STTServiceFactory.create_service("groq")

# Transcribe customer audio
response = await groq_stt.transcribe_audio(
    audio_data=customer_audio_bytes,
    channel="customer",
    language="es"  # Spanish
)
```

## Audio Format Support

### OpenAI Whisper
Supported formats: `mp3`, `mp4`, `mpeg`, `mpga`, `m4a`, `wav`, `webm`
- Max file size: 25MB
- Recommended: 16kHz, 16-bit, mono WAV
- Uses `verbose_json` response format to get duration and language metadata

### Groq Whisper
Supported formats: `flac`, `mp3`, `mp4`, `mpeg`, `mpga`, `m4a`, `ogg`, `wav`, `webm`
- Faster inference than OpenAI
- Recommended: 16kHz, 16-bit, mono WAV
- Uses `verbose_json` response format to get duration and language metadata

## Integration with WebSocket Audio Buffer

Here's how to integrate the STT service with your WebSocket + audio buffer architecture:

```python
from fastapi import WebSocket
from app.services.stt_service import get_default_stt_service

class AudioBuffer:
    """Simple audio buffer that accumulates chunks"""
    def __init__(self, chunk_duration_ms: int = 2000):
        self.customer_buffer = bytearray()
        self.agent_buffer = bytearray()
        self.chunk_duration_ms = chunk_duration_ms

    def add_chunk(self, channel: str, audio_chunk: bytes):
        if channel == "customer":
            self.customer_buffer.extend(audio_chunk)
        else:
            self.agent_buffer.extend(audio_chunk)

    def get_and_clear_buffer(self, channel: str) -> bytes:
        if channel == "customer":
            data = bytes(self.customer_buffer)
            self.customer_buffer.clear()
        else:
            data = bytes(self.agent_buffer)
            self.agent_buffer.clear()
        return data

# WebSocket endpoint
@app.websocket("/ws/audio")
async def websocket_audio_endpoint(websocket: WebSocket):
    await websocket.accept()

    buffer = AudioBuffer(chunk_duration_ms=2000)  # 2 second chunks
    stt_service = get_default_stt_service()

    try:
        while True:
            # Receive audio chunk from WebSocket
            data = await websocket.receive_json()

            channel = data["channel"]  # "customer" or "agent"
            audio_chunk = bytes.fromhex(data["audio_hex"])  # Convert from hex string

            # Add to buffer
            buffer.add_chunk(channel, audio_chunk)

            # Check if we should process the buffer
            if data.get("flush", False):  # Client signals when to transcribe
                audio_data = buffer.get_and_clear_buffer(channel)

                if len(audio_data) > 0:
                    # Transcribe the buffered audio
                    response = await stt_service.transcribe_audio(
                        audio_data=audio_data,
                        channel=channel,
                        language="en"
                    )

                    # Send transcription back to client
                    await websocket.send_json({
                        "type": "transcription",
                        "channel": response.channel,
                        "text": response.text,
                        "provider": response.provider,
                        "timestamp": response.timestamp.isoformat()
                    })

    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        await websocket.close()
```


## Multi-Provider Comparison

You can transcribe the same audio with multiple providers for comparison:

```python
from app.services.stt_service import STTServiceFactory

audio_data = b"...audio bytes..."
channel = "customer"

# Create both services
openai_stt = STTServiceFactory.create_service("openai")
groq_stt = STTServiceFactory.create_service("groq")

# Transcribe with both
openai_result = await openai_stt.transcribe_audio(audio_data, channel)
groq_result = await groq_stt.transcribe_audio(audio_data, channel)

print(f"OpenAI: {openai_result.text}")
print(f"Groq: {groq_result.text}")

# Compare results
if openai_result.text == groq_result.text:
    print("Both providers returned the same transcription!")
```

## Performance Considerations

### Buffer Size
- **Too small** (< 1 second): May produce incomplete/inaccurate transcriptions
- **Too large** (> 10 seconds): Increases latency, may exceed size limits
- **Recommended**: 1-3 seconds per chunk for optimal balance