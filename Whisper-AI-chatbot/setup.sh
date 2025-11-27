#!/bin/bash

# Development setup script for Whisper-AI-chatbot

echo " Setting up Whisper-AI-chatbot Development Environment"

# Check if uv is installed
if ! command -v uv &> /dev/null; then
    echo "uv is not installed. Please install uv first:"
    echo "curl -LsSf https://astral.sh/uv/install.sh | sh"
    exit 1
fi

# Check if Node.js is installed
if ! command -v node &> /dev/null; then
    echo "Node.js is not installed. Please install Node.js v20+ first."
    exit 1
fi

# Check Node.js version
NODE_VERSION=$(node -v | cut -d'v' -f2 | cut -d'.' -f1)
if [ "$NODE_VERSION" -lt 20 ]; then
    echo "Node.js version 20+ is required. Current version: $(node -v)"
    exit 1
fi

echo "Prerequisites check passed"

# Setup backend
echo "Setting up backend..."
cd backend
uv sync
echo "Backend setup complete"

# Setup frontend
echo "Setting up frontend..."
cd ../frontend
npm install
echo "Frontend setup complete"

# Create environment files
echo "Creating environment files..."
cd ../backend
if [ ! -f .env ]; then
    cp env.example .env
    echo "Created backend/.env from template"
else
    echo "ℹbackend/.env already exists"
fi

cd ../frontend
if [ ! -f .env ]; then
    cp env.example .env
    echo "Created frontend/.env from template"
else
    echo "frontend/.env already exists"
fi

echo ""
echo "Setup complete!"
echo ""
echo "To start the development servers:"
echo "  Backend:  cd backend && uv run uvicorn app.main:app --reload"
echo "  Frontend: cd frontend && npm run dev"
