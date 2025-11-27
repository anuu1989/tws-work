# Whisper-AI-chatbot

An AI-powered Whisper-AI-chatbot built with React/TypeScript frontend and Python/FastAPI backend, designed to integrate with Groq Cloud and AWS Cloud services.


## Architecture

- **Frontend**: React 18 with TypeScript and Vite, modern UI components
- **Backend**: Python 3.12+ with FastAPI, using uv package manager
- **AI Integration**: Ready for Groq Cloud API integration
- **Cloud Services**: Prepared for AWS integration
- **Development**: Simple development setup

## Prerequisites

- **Python**: 3.12 or higher
- **Node.js**: v20 or higher
- **uv**: Python package manager ([Install uv](https://astral.sh/uv/install.sh))

## Quick Start

### Option 1: Automated Setup (Recommended)

Run the setup script to automatically configure everything:

```bash
./setup.sh
```

### Option 2: Manual Setup

#### Backend Setup

```bash
cd backend
uv sync
cp .env.example .env
# Edit .env with your API keys
```

#### Frontend Setup

```bash
cd frontend
npm install
cp env.example .env
# Edit .env if needed
```

## Running the Application

### Development Mode

#### Backend

```bash
cd backend
uv run uvicorn app.main:app --reload
```

Backend will be available at: http://localhost:8000

#### Frontend

```bash
cd frontend
npm run dev
```

Frontend will be available at: http://localhost:5174

````

## 🔒 IP Allowlisting (Optional)

Restrict access to your application to specific IP addresses via CircleCI.

**Note:** Twilio IPs are automatically included for webhook functionality.

### Quick Setup

```bash
# Get your current IP
curl ifconfig.me

# Set CircleCI environment variables
circleci env set TF_VAR_enable_ip_allowlisting true --project your-project --org your-org
circleci env set ALLOWED_IP_ADDRESSES "203.0.113.50/32,198.51.100.0/24" --project your-project --org your-org

# Deploy
git push origin main
```

**Or use the setup script:**
```bash
./scripts/setup-circleci-env.sh \
  --access-key AKIA... \
  --secret-key wJal... \
  --ecr-id 123456789012 \
  --enable-ip-allowlist \
  --allowed-ips "203.0.113.50/32,198.51.100.0/24" \
  --project your-project \
  --org your-org
```

**Documentation**:
- **Quick Start**: [docs/CIRCLECI_IP_ALLOWLIST_QUICKSTART.md](docs/CIRCLECI_IP_ALLOWLIST_QUICKSTART.md)
- **Full Guide**: [docs/CIRCLECI_IP_ALLOWLISTING.md](docs/CIRCLECI_IP_ALLOWLISTING.md)
- **Twilio Integration**: [docs/TWILIO_IP_ALLOWLISTING.md](docs/TWILIO_IP_ALLOWLISTING.md)

## 🔧 Configuration

### Backend Environment Variables

Create `backend/.env` from `backend/env.example`:

```env
# Groq API Configuration
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama3-8b-8192

# AWS Configuration
AWS_ACCESS_KEY_ID=your_aws_access_key_here
AWS_SECRET_ACCESS_KEY=your_aws_secret_key_here
AWS_REGION=us-east-1

# Database Configuration
DATABASE_URL=sqlite:///./chatbot.db

# CORS Configuration
ALLOWED_ORIGINS=[
        "http://localhost:5174",
        "http://127.0.0.1:5174"]
````

### Frontend Environment Variables

Create `frontend/.env` from `frontend/env.example`:

```env
BACKEND_URL=http://localhost:8000
VITE_ENV=development
```

## Development

### API Endpoints

- `GET /` - Root endpoint
- `GET /api/v1/health` - Health check
- `POST /api/v1/chat` - Send chat message
- `GET /api/v1/chat/history/{conversation_id}` - Get chat history

### Adding New Features

1. **Backend**: Add new routes in `app/api/`, models in `app/models/`, services in `app/services/`
2. **Frontend**: Add components in `src/components/`, services in `src/services/`, types in `src/types/`

### Dependencies

#### Backend Dependencies (managed by uv)

- FastAPI: Web framework
- Uvicorn: ASGI server
- Pydantic: Data validation
- Python-dotenv: Environment variables

#### Frontend Dependencies (managed by npm)

- React 18: UI framework
- TypeScript: Type safety
- Axios: HTTP client
- React Router DOM: Routing

## Testing

### Backend Testing

```bash
cd backend
uv run pytest
```

### Frontend Testing

```bash
cd frontend
npm test
```

## Deployment

### Production Build

#### Backend

```bash
cd backend
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
```

#### Frontend

```bash
cd frontend
npm run build
```
