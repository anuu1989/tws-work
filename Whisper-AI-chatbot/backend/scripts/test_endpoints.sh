#!/bin/bash

echo "🧪 Testing Backend Endpoints"
echo "================================"
echo ""

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
BACKEND_URL="http://localhost:8000"
NGROK_URL="https://dina-unfalling-maura.ngrok-free.dev"
CLOUDFLARE_URL="https://paperback-cost-heating-pants.trycloudflare.com"

echo "📍 Testing local backend: $BACKEND_URL"
echo ""

# Test 1: Health Check
echo "1️⃣  Testing Health Endpoint"
response=$(curl -s -o /dev/null -w "%{http_code}" "$BACKEND_URL/api/v1/health")
if [ "$response" == "200" ]; then
    echo -e "   ${GREEN}✅ Health check passed (HTTP $response)${NC}"
else
    echo -e "   ${RED}❌ Health check failed (HTTP $response)${NC}"
fi
echo ""

# Test 2: Root Endpoint
echo "2️⃣  Testing Root Endpoint"
response=$(curl -s -o /dev/null -w "%{http_code}" "$BACKEND_URL/")
if [ "$response" == "200" ]; then
    echo -e "   ${GREEN}✅ Root endpoint passed (HTTP $response)${NC}"
else
    echo -e "   ${RED}❌ Root endpoint failed (HTTP $response)${NC}"
fi
echo ""

# Test 3: Docs Endpoint
echo "3️⃣  Testing Docs Endpoint"
response=$(curl -s -o /dev/null -w "%{http_code}" "$BACKEND_URL/docs")
if [ "$response" == "200" ]; then
    echo -e "   ${GREEN}✅ Docs endpoint passed (HTTP $response)${NC}"
else
    echo -e "   ${RED}❌ Docs endpoint failed (HTTP $response)${NC}"
fi
echo ""

# Test 4: WebSocket Agent Endpoint (using wscat if available)
echo "4️⃣  Testing WebSocket /ws/agent"
if command -v wscat &> /dev/null; then
    timeout 2 wscat -c "ws://localhost:8000/ws/agent" -x '{"type":"test"}' &> /dev/null
    if [ $? -eq 124 ]; then
        echo -e "   ${GREEN}✅ WebSocket /ws/agent is accessible${NC}"
    else
        echo -e "   ${RED}❌ WebSocket /ws/agent failed${NC}"
    fi
else
    echo -e "   ${YELLOW}⚠️  wscat not installed, skipping WebSocket test${NC}"
    echo -e "   ${YELLOW}   Install with: npm install -g wscat${NC}"
fi
echo ""

# Test 5: WebSocket Twilio Endpoint (using curl)
echo "5️⃣  Testing WebSocket /ws/twilio/test123 (curl)"
response=$(curl -s -o /dev/null -w "%{http_code}" \
    -H "Connection: Upgrade" \
    -H "Upgrade: websocket" \
    -H "Sec-WebSocket-Version: 13" \
    -H "Sec-WebSocket-Key: x3JJHMbDL1EzLkh9GBhXDw==" \
    "$BACKEND_URL/ws/twilio/test123")

if [ "$response" == "101" ]; then
    echo -e "   ${GREEN}✅ WebSocket /ws/twilio/test123 is accessible (HTTP $response)${NC}"
elif [ "$response" == "404" ]; then
    echo -e "   ${RED}❌ WebSocket endpoint not found (HTTP $response)${NC}"
else
    echo -e "   ${YELLOW}⚠️  Unexpected response (HTTP $response)${NC}"
fi
echo ""

# Test 6: Check if ngrok is running
echo "6️⃣  Checking ngrok status"
if pgrep -x "ngrok" > /dev/null; then
    echo -e "   ${GREEN}✅ ngrok process is running${NC}"
    
    # Try to access ngrok web interface
    if curl -s "http://localhost:4040/api/tunnels" > /dev/null 2>&1; then
        echo -e "   ${GREEN}✅ ngrok web interface is accessible${NC}"
        
        # Get tunnel URL
        tunnel_url=$(curl -s "http://localhost:4040/api/tunnels" | grep -o '"public_url":"https://[^"]*' | head -1 | cut -d'"' -f4)
        if [ -n "$tunnel_url" ]; then
            echo -e "   ${GREEN}✅ Tunnel URL: $tunnel_url${NC}"
        fi
    else
        echo -e "   ${RED}❌ ngrok web interface not accessible${NC}"
        echo -e "   ${RED}   ngrok might not be properly started${NC}"
    fi
else
    echo -e "   ${RED}❌ ngrok is not running${NC}"
fi
echo ""

# Test 7: Test transcription endpoint
echo "7️⃣  Testing Transcription Endpoint"
echo -e "   ${YELLOW}⚠️  Skipping (requires audio file)${NC}"
echo ""

# Summary
echo "================================"
echo "📊 Test Summary"
echo "================================"
echo ""
echo "✅ Backend should be accessible at: $BACKEND_URL"
echo "📚 API docs available at: $BACKEND_URL/docs"
echo ""

# Recommendations
echo "📝 Recommendations:"
echo ""
echo "1. If WebSocket tests failed:"
echo "   - Ensure backend is running: cd backend && uv run uvicorn app.main:app --reload"
echo "   - Check for port conflicts: lsof -i :8000"
echo ""
echo "2. If ngrok is not working:"
echo "   - Kill existing process: pkill ngrok"
echo "   - Start fresh: ngrok http 8000"
echo "   - Update .env with new URL"
echo ""
echo "3. To test WebSocket properly:"
echo "   - Install wscat: npm install -g wscat"
echo "   - Test agent: wscat -c ws://localhost:8000/ws/agent"
echo "   - Test twilio: wscat -c ws://localhost:8000/ws/twilio/test123"
echo ""
echo "4. To test full flow:"
echo "   - Run: python backend/scripts/test_websocket_connection.py"
echo ""

