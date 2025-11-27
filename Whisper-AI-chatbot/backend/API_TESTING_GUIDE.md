# STT API Testing Guide

This guide shows how to test the transcription API endpoints.

## Starting the Server

```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

## API Endpoints

### 1. Single File Transcription

**Endpoint**: `POST /api/v1/transcribe`

Transcribe a single audio file with channel tracking.

#### Example with cURL

```bash
# Transcribe customer audio (using default provider from config)
curl -X POST "http://localhost:8000/api/v1/transcribe" \
  -F "file=@path/to/customer_audio.wav" \
  -F "channel=customer" \
  -F "language=en"

# Transcribe agent audio with specific provider
curl -X POST "http://localhost:8000/api/v1/transcribe" \
  -F "file=@path/to/agent_audio.wav" \
  -F "channel=agent" \
  -F "provider=openai" \
  -F "language=en"

# Using Groq provider
curl -X POST "http://localhost:8000/api/v1/transcribe" \
  -F "file=@path/to/audio.mp3" \
  -F "channel=customer" \
  -F "provider=groq"
```

#### Example Response

```json
{
  "text": "Hello, I need help with my order",
  "channel": "customer",
  "provider": "openai",
  "model": "whisper-1",
  "duration_seconds": 3.5,
  "language": "en",
  "latency_ms": 1234.56,
  "cost_usd": 0.0004,
  "timestamp": "2025-10-22T10:30:45.123456"
}
```

#### Next steps

1. **Implement WebSocket endpoint** for real-time audio streaming
2. **Create audio buffer service** to accumulate chunks before transcription
3. **Frontend integration** using Web Audio API to capture microphone input
4. **Connect to chat flow** - send transcriptions to the existing chat endpoint

For more details, see `STT_SERVICE_USAGE.md`.