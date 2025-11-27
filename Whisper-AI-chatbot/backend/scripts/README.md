# Banking Conversations Processor

This script processes banking conversations from `TW Banking Samples.json`, sends them to the LLM chat API in 4-turn chunks, and stores the analyzed responses.

## Features

- 📁 Reads conversations from `data/TW Banking Samples.json`
- 📤 Sends conversations to chat API in 4-turn chunks (customer, agent, customer, agent)
- 🤖 Gets LLM analysis: keywords, intent, emotions, recommended actions
- 💾 Saves results to JSON with full API responses
- 📊 Shows progress and statistics
- 🔄 Auto-saves progress every 10 conversations

## Prerequisites

1. **Start the backend server:**
   ```bash
   cd /Users/jessie/Desktop/TW/Whisper-AI-chatbot/backend
   python -m uvicorn app.main:app --reload
   ```

2. **Ensure API is running:**
   - Server should be running on `http://localhost:8000`
   - Test with: `curl http://localhost:8000/health`

## Usage

### Basic Usage

```bash
cd /Users/jessie/Desktop/TW/Whisper-AI-chatbot/backend
python scripts/process_conversations.py
```

### Configuration

Edit the configuration variables in `process_conversations.py`:

```python
# Configuration
API_URL = "http://localhost:8000/api/v1/chat"  # API endpoint
MODEL_PROVIDER = "groq"  # Options: "groq", "anthropic", "openai"
```

### Change Model Provider

To use a different LLM provider, edit line 16:

```python
# For Groq (default)
MODEL_PROVIDER = "groq"

# For Anthropic Claude
MODEL_PROVIDER = "anthropic"

# For OpenAI
MODEL_PROVIDER = "openai"
```

## Output

### Output Location

Results are saved to:
```
data/processed_results/processed_conversations_YYYYMMDD_HHMMSS.json
```

### Output Format

```json
[
  {
    "id": "98263335-c280-4d60-90ec-7f2d6a1c4df0",
    "total_turns": 10,
    "traitmix_params": {...},
    "processed_at": "2025-01-22T10:30:45.123456",
    "chunks": [
      {
        "chunk_number": 1,
        "chunk_size": 4,
        "messages": [
          {"role": "customer", "content": "..."},
          {"role": "agent", "content": "..."},
          {"role": "customer", "content": "..."},
          {"role": "agent", "content": "..."}
        ],
        "api_response": {
          "conversation_id": "98263335-c280-4d60-90ec-7f2d6a1c4df0",
          "timestamp": "2025-01-22T10:30:46.789",
          "model": "groq/llama-3.3-70b-versatile",
          "response": "Analysis of conversation...",
          "keywords": ["fraud", "suspicious", "transaction"],
          "intent": "fraud investigation",
          "emotions": [
            {"detected_emotion": "anxious", "intensity": "high"},
            {"detected_emotion": "worried", "intensity": "medium"}
          ],
          "recommended_actions": [
            "verify customer identity",
            "assess severity of financial situation"
          ],
          "conversation_summary": "Customer reporting suspicious charge...",
          "usage": {...},
          "latency_ms": 1234.56
        }
      },
      {
        "chunk_number": 2,
        "chunk_size": 4,
        "messages": [...],
        "api_response": {...}
      }
    ]
  }
]
```

## Example Output

```
================================================================================
TW Banking Conversations Processor
================================================================================

Loading conversations from: .../data/TW Banking Samples.json
✓ Loaded 50 conversations
Processing 50 conversations...
Using model provider: groq
API URL: http://localhost:8000/api/v1/chat
--------------------------------------------------------------------------------

[1/50] Processing conversation 98263335-c280-4d60-90ec-7f2d6a1c4df0
  Total turns: 10
  Number of chunks: 3
  Processing chunk 1/3 (4 turns)...
    ✓ Success - Model: groq/llama-3.3-70b-versatile
      Keywords: fraud, suspicious, transaction, verify
      Intent: fraud investigation
      Emotions: anxious(high), worried(medium)
      Actions: 3 recommended
  Processing chunk 2/3 (4 turns)...
    ✓ Success - Model: groq/llama-3.3-70b-versatile
      Keywords: card, freeze, investigation
      Intent: card security
      Emotions: relieved(medium)
      Actions: 2 recommended
  Processing chunk 3/3 (2 turns)...
    ✓ Success - Model: groq/llama-3.3-70b-versatile
      Keywords: case number, reference
      Intent: confirmation request
      Emotions: grateful(low)
      Actions: 1 recommended

...

================================================================================
SUMMARY STATISTICS
================================================================================
Total conversations processed: 50
Total chunks processed: 125
Successful API calls: 125/125
Success rate: 100.0%

Results saved to: .../data/processed_results/processed_conversations_20250122_103045.json
================================================================================
```

## Features Detail

### 4-Turn Chunking

- Conversations are split into chunks of 4 turns (2 customer + 2 agent)
- Last chunk may have fewer than 4 turns if conversation length isn't divisible by 4
- Maintains conversation flow and context

### Role Conversion

The script automatically converts roles from dataset format to API format:
- `user` → `customer`
- `assistant` → `agent`

### Progress Saving

- Saves progress every 10 conversations
- Partial saves include `_partial` suffix
- Allows resumption if script is interrupted

### Error Handling

- Catches API errors and stores them in results
- Continues processing even if individual chunks fail
- Reports success rate at the end

## Troubleshooting

### API Connection Error

```
Error calling API: Connection refused
```

**Solution**: Make sure the backend server is running:
```bash
python -m uvicorn app.main:app --reload
```

### Import Error

```
ModuleNotFoundError: No module named 'requests'
```

**Solution**: Install requests:
```bash
pip install requests
```

### File Not Found

```
FileNotFoundError: [Errno 2] No such file or directory: '.../TW Banking Samples.json'
```

**Solution**: Make sure the data file exists at:
```
backend/data/TW Banking Samples.json
```

## Advanced Usage

### Process Specific Conversations

Edit the script to process only specific conversation IDs:

```python
# In main() function, after loading conversations:
conversations = [c for c in conversations if c["id"] in ["specific-id-1", "specific-id-2"]]
```

### Change Chunk Size

Edit the `chunk_conversation` call:

```python
# 6 turns per chunk instead of 4
chunks = chunk_conversation(conversation, chunk_size=6)
```

### Add Custom Processing

Modify the `process_all_conversations` function to add custom logic after each API response.