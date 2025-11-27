# Whisper AI Backend

A high-performance FastAPI backend for real-time call transcription and AI-powered conversation analysis. Handles WebSocket connections, audio processing, transcription, and LLM-based analysis for call center operations.

## Tech Stack

- **Framework**: FastAPI (Python 3.12+)
- **Package Manager**: uv (modern Python package manager)
- **ASGI Server**: Uvicorn
- **WebSocket**: Native FastAPI WebSocket support
- **AI/ML Services**:
  - Groq (Llama models for LLM analysis)
  - Anthropic Claude (alternative LLM provider)
  - OpenAI (GPT models and Whisper for STT)
- **Audio Processing**: NumPy, SciPy, audioop
- **Cloud Services**: AWS (boto3) for secrets management
- **Voice**: Twilio Voice API integration
- **Testing**: pytest with async support


## Setup

### Prerequisites

- **Python**: 3.12 or higher
- **uv**: Modern Python package manager ([Install uv](https://astral.sh/uv/install.sh))

### Installation

1. **Install dependencies**:
   ```bash
   cd backend
   uv sync
   ```

2. **Configure environment variables**:
   ```bash
   cp env.example .env
   ```

   Edit `.env` with your API keys:
   ```env
   # Groq API
   GROQ_API_KEY=your_groq_api_key_here
   GROQ_MODEL=meta-llama/llama-4-scout-17b-16e-instruct

   # Anthropic API (optional)
   ANTHROPIC_API_KEY=your_anthropic_key_here
   ANTHROPIC_MODEL=claude-3-5-sonnet-20241022

   # OpenAI API (optional)
   OPENAI_API_KEY=your_openai_key_here
   OPENAI_MODEL=gpt-4o

   # Twilio Configuration
   TWILIO_ACCOUNT_SID=your_account_sid
   TWILIO_AUTH_TOKEN=your_auth_token
   TWILIO_SANDBOX_NUMBER=your_sandbox_number

   # Transcription API URL (defaults to localhost for same-container calls)
   TRANSCRIBE_API_URL=http://localhost:8000/api/v1/transcribe

   # STT Provider
   STT_PROVIDER=groq  # or "openai"
   STT_LANGUAGE=en

   # Audio Debug (local testing only)
   SAVE_AUDIO_DEBUG=False
   ```

3. **Run the application**:
   ```bash
   uv run uvicorn app.main:app --reload
   ```

   The API will be available at `http://localhost:8000`

## Development

### Available Commands

```bash
# Run development server
uv run uvicorn app.main:app --reload

# Run tests
uv run pytest

# Run tests with coverage
uv run pytest --cov=app --cov-report=html

# Run specific test file
uv run pytest tests/services/test_websocket_manager.py -v

# Lint code (if configured)
uv run ruff check app/
```

### Development Workflow

1. **API Endpoints**: Add new routes in `app/api/`
2. **Business Logic**: Add services in `app/services/`
3. **Data Models**: Define Pydantic models in `app/models/`
4. **Domain Configs**: Add domain-specific logic in `app/domains/`

## API Endpoints

### Health & Status
- `GET /` - Root endpoint
- `GET /api/v1/health` - Health check

### Transcription
- `POST /api/v1/transcribe` - Single-channel transcription
- `POST /api/v1/transcribe/batch` - Dual-channel transcription (customer + agent)

### Chat & Analysis
- `POST /api/v1/chat` - Send conversation for LLM analysis
  - Returns: keywords, sentiment, emotions, intent, summary, recommended actions

### Twilio Integration
- `POST /api/v1/twilio/token` - Generate Twilio access token for agent
- `POST /api/v1/twilio/inbound-call` - Handle inbound call webhook
- `POST /api/v1/twilio/agent-connect` - Handle agent connection
- `POST /api/v1/twilio/conference-status` - Conference status callbacks

### WebSocket
- `WS /ws/agent` - Agent UI WebSocket connection
- `WS /ws/twilio/{conference_id}` - Twilio media stream WebSocket

## Architecture

### Service Layer

The backend follows a service-oriented architecture with clear separation of concerns:

#### Core Services

1. **WebSocketManager** (`websocket_manager.py`)
   - Main orchestrator for WebSocket connections
   - Delegates to specialized managers
   - Manages audio buffers and transcription queues

2. **TranscriptionManager** (`transcription_manager.py`)
   - Handles audio transcription processing
   - Manages transcription queues
   - Applies audio enhancement for customer audio

3. **AnalysisManager** (`analysis_manager.py`)
   - Processes LLM analysis requests
   - Manages domain-specific configurations
   - Coordinates with analysis orchestrator

4. **NotificationManager** (`notification_manager.py`)
   - Sends WebSocket notifications to frontend
   - Manages message formatting

5. **CallSessionManager** (`call_session_manager.py`)
   - Tracks call sessions (customer/agent mapping)
   - Manages stream-to-call mappings

6. **WebSocketConnectionManager** (`websocket_connections.py`)
   - Manages WebSocket connection lifecycle
   - Handles connection health monitoring

#### Audio Processing

- **AudioBuffer** (`audio_buffer.py`): Voice Activity Detection (VAD) and audio buffering
- **STT Service** (`stt_service.py`): Speech-to-text abstraction (Groq/OpenAI)
- **LLM Service** (`llm_service.py`): LLM provider abstraction (Groq/Anthropic/OpenAI)

### Domain System

The backend supports multiple domains (banking, public sector) with domain-specific:
- Keywords
- Intents
- Emotions
- Recommended actions

Configured in `app/domains/` with a base interface for extensibility.

### WebSocket Flow

1. **Agent Connection**: Agent connects via `/ws/agent`
2. **Inbound Call**: Twilio webhook triggers call creation
3. **Media Stream**: Twilio connects via `/ws/twilio/{conference_id}`
4. **Audio Processing**: 
   - Audio chunks received and buffered
   - VAD detects speech/silence
   - Transcription triggered on speech stop or speaker change
5. **Analysis**: Transcription sent to LLM for analysis
6. **Notifications**: Results sent to agent via WebSocket

## Testing

### Run All Tests
```bash
uv run pytest
```

### Run Specific Test Suite
```bash
# API tests
uv run pytest tests/api/ -v

# Service tests
uv run pytest tests/services/ -v

# Domain tests
uv run pytest tests/domains/ -v
```

### Test Coverage
```bash
uv run pytest --cov=app --cov-report=html
```

Coverage report will be generated in `htmlcov/` directory.

### Writing Tests

- Use `pytest` and `pytest-asyncio` for async tests
- Mock external services (Twilio, LLM APIs)
- Use `unittest.mock` for mocking
- Test files should follow `test_*.py` naming

## Docker

### Build Image
```bash
docker build -t whisper-ai-backend .
```

### Run Container
```bash
docker run -p 8000:8000 \
  -e GROQ_API_KEY=your_key \
  -e TWILIO_ACCOUNT_SID=your_sid \
  whisper-ai-backend
```

## Configuration

### Environment Variables

Key configuration options in `app/core/config.py`:

- **API Keys**: Groq, Anthropic, OpenAI
- **Twilio**: Account SID, Auth Token, Sandbox Number
- **STT Provider**: Choose between Groq or OpenAI for transcription
- **LLM Provider**: Choose between Groq, Anthropic, or OpenAI for analysis
- **Domain**: Default domain (bank/public)
- **Transcription URL**: Internal API URL for transcription calls

### Production Considerations

1. **Connection Pooling**: HTTP client is shared and reused for transcription calls
2. **Queue Processing**: Transcription queue prevents blocking and maintains order
3. **Timeout Protection**: 60-second timeout prevents queue from getting stuck
4. **Error Handling**: Robust error handling with graceful degradation

## Performance Optimizations

1. **Shared HTTP Client**: Reused across all transcription requests
2. **Connection Limits**: Prevents connection exhaustion (max 20 connections)
3. **Sequential Processing**: Transcription queue maintains conversation order
4. **Audio Buffering**: VAD reduces unnecessary transcription calls
5. **Dual-Channel Transcription**: Processes customer and agent audio simultaneously

## Troubleshooting

### Common Issues

1. **WebSocket Connection Fails**
   - Check CORS settings
   - Verify WebSocket endpoint is accessible
   - Check firewall/network settings

2. **Transcription Slowdown**
   - Check HTTP client connection limits
   - Verify transcription API URL is correct
   - Check queue processing logs

3. **LLM Analysis Errors**
   - Verify API keys are set correctly
   - Check API rate limits
   - Review error logs for specific provider issues

4. **Audio Processing Issues**
   - Ensure NumPy/SciPy are installed correctly
   - Check audio format compatibility
   - Verify sample rate (8kHz for Twilio)


