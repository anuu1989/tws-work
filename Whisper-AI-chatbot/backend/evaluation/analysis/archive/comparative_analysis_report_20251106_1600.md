# LLM Model Evaluation - Comparative Analysis Report
**Generated**: 2025-11-06 16:00:03

**Evaluation Dataset**: 150 conversations (stratified sample)

## Executive Summary

This report compares the performance of small and large language models across three key tasks:
1. **Keyword Extraction** - Identifying key concepts from financial hardship conversations
2. **Emotion & Intent Detection** - Detecting customer emotions and conversation intent
3. **Speech-to-Text** - Transcribing voice recordings

**Models Evaluated:**
- Small Models: Claude Haiku 4.5, GPT-4o mini, Llama 4 Scout
- Large Models: Claude Sonnet 4.5, GPT-4o, Llama 4 Maverick
- STT: OpenAI Whisper vs Groq Whisper

## Keyword Extraction Performance

### Small Models

| Model | Total Cost | Avg Latency | Consensus F1 |
|-------|-----------|-------------|--------------|
| Haiku 4.5 | $0.6751 | 7347ms | 0.692 |
| Scout | $0.0596 | 905ms | 0.747 |
| GPT-4o mini | $0.0679 | 12876ms | 0.568 |

### Large Models

| Model | Total Cost | Avg Latency | Consensus F1 |
|-------|-----------|-------------|--------------|
| Sonnet 4.5 | $2.0565 | 17850ms | 0.697 |
| Maverick | $0.1072 | 1193ms | 0.680 |
| GPT-4o | $1.0587 | 8251ms | 0.584 |

### Key Insights - Keyword Extraction

- **Most Cost-Effective Small Model**: Scout ($0.0596)
- **Most Cost-Effective Large Model**: Maverick ($0.1072)
- **Fastest Small Model**: Scout (905ms)
- **Fastest Large Model**: Maverick (1193ms)
- **Best Agreement Small Model**: Scout (F1: 0.747)
- **Best Agreement Large Model**: Sonnet 4.5 (F1: 0.697)

## Emotion & Intent Detection Performance

### Small Models

| Model | Total Cost | Avg Latency | Success Rate | Intents Detected | Avg Emotions/Conv |
|-------|-----------|-------------|--------------|------------------|-------------------|
| Haiku 4.5 | $0.6490 | 10582ms | 100.0% | 150 | 5.6 |
| Scout | $0.0586 | 837ms | 100.0% | 150 | 3.1 |
| GPT-4o mini | $0.0626 | 6887ms | 100.0% | 150 | 2.7 |

### Large Models

| Model | Total Cost | Avg Latency | Success Rate | Intents Detected | Avg Emotions/Conv |
|-------|-----------|-------------|--------------|------------------|-------------------|
| Sonnet 4.5 | $1.8626 | 12374ms | 100.0% | 150 | 6.1 |
| Maverick | $0.1077 | 1569ms | 100.0% | 150 | 3.5 |
| GPT-4o | $1.0598 | 7489ms | 100.0% | 150 | 3.5 |

### Key Insights - Emotion & Intent Detection

- **Most Cost-Effective Small Model**: Scout ($0.0586)
- **Most Cost-Effective Large Model**: Maverick ($0.1077)
- **Best Success Rate Small Model**: Haiku 4.5 (100.0%)
- **Best Success Rate Large Model**: Sonnet 4.5 (100.0%)

## Speech-to-Text (STT) Performance

| Provider | Files Processed | Success Rate | Total Cost | Avg Latency | Avg Cost/File |
|----------|----------------|--------------|------------|-------------|---------------|
| Openai Whisper | 18 | 100.0% | $0.6147 | 63212ms | $0.03415 |
| Groq Whisper | 18 | 100.0% | $0.1895 | 5623ms | $0.01053 |

### Key Insights - STT

- **Speed**: Groq Whisper is 11.2x faster (5623ms vs 63212ms)
- **Cost**: Groq Whisper is 3.2x cheaper ($0.1895 vs $0.6147)
- **Winner**: Groq Whisper dominates with both superior speed AND lower cost
- **Files evaluated**: 18 files from 9 conversations
- **Note**: 1 conversation skipped due to 26MB file size exceeding 25MB API limit

## Overall Recommendations

### For Keyword Extraction:
- **Budget-conscious**: Scout ($0.0596 total)
- **Speed priority**: Scout (905ms avg latency)
- **Quality priority**: Scout (F1: 0.747)

### For Emotion & Intent Detection:
- **Budget-conscious**: Scout ($0.0586 total)
- **Speed priority**: Scout (837ms avg latency)
- **Reliability priority**: Haiku 4.5 (100.0% success rate)

### For Speech-to-Text:
- **Speed priority**: Groq Whisper (5623ms avg) - 11.2x faster than OpenAI
- **Cost priority**: Groq Whisper ($0.1895 total) - 3.2x cheaper than OpenAI ($0.6147)
- **Winner**: Groq Whisper offers both superior speed (11x faster) AND lower cost (3x cheaper)

---
*End of Report*