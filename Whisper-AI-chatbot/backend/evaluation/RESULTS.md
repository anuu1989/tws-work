# AI Model Evaluation Results

Complete evaluation results for LLM keyword extraction, emotion/intent analysis, and STT transcription services.

**Evaluation Scope:**
- 150 conversations for keyword/emotion analysis (median: 22 turns, ~1,375 words, est. ~11 min duration*)
- 10 conversations for STT (102.5 minutes total audio, median: 12.2 min)
- Chunk-based processing simulating production environment

\* Duration estimated from word count assuming ~125 wpm speaking rate

---

## Table of Contents

- [Executive Summary](#executive-summary)
- [Production Cost Estimates](#production-cost-estimates)
- [Keyword Extraction Results](#keyword-extraction-results)
- [Emotion/Intent Analysis Results](#emotionintent-analysis-results)
- [STT Evaluation Results](#stt-evaluation-results)
- [Latency Analysis](#latency-analysis)
- [Cost Savings Breakdown](#cost-savings-breakdown)
- [Annual Projections](#annual-projections)

---

## Executive Summary

### Winner: Groq Scout + Groq STT

**Complete Stack Comparison (10-minute call):**

**Production Costs (chunk-based LLM processing + chunk-based STT):**

| Stack | Cost | STT Latency | LLM Quality (F1) |
|-------|------|-------------|------------------|
| **Groq Scout + Groq STT** | **$0.020** | **473ms** | **0.723** |
| **Groq Maverick + Groq STT** | **$0.021** | **473ms** | **0.715** |
| GPT-4o-mini + OpenAI Whisper | $0.062 | 819ms | 0.617 |
| Haiku 4.5 + OpenAI Whisper | $0.078 | 819ms | 0.665 |
| GPT-4o + OpenAI Whisper | $0.088 | 819ms | 0.698 |
| Sonnet 4.5 + OpenAI Whisper | $0.115 | 819ms | 0.732 |

**Evaluation Costs (batch LLM processing + chunk-based STT):**

| Stack | Cost | STT Latency | LLM Quality (F1) |
|-------|------|-------------|------------------|
| **Groq Scout + Groq STT** | **$0.019** | **473ms** | **0.723** |
| **Groq Maverick + Groq STT** | **$0.020** | **473ms** | **0.715** |
| GPT-4o-mini + OpenAI Whisper | $0.061 | 819ms | 0.617 |
| Haiku 4.5 + OpenAI Whisper | $0.069 | 819ms | 0.665 |
| GPT-4o + OpenAI Whisper | $0.074 | 819ms | 0.698 |
| Sonnet 4.5 + OpenAI Whisper | $0.087 | 819ms | 0.732 |

**Why Groq Scout + Groq STT wins:**
- ✅ **Cheapest:** $0.020/call (3.1x cheaper than GPT-4o-mini + OpenAI, 5.7x cheaper than Sonnet + OpenAI)
- ✅ **Fastest:** 1.7x faster STT than OpenAI Whisper (473ms vs 819ms)
- ✅ **Best quality among small models:** F1=0.723 (beats GPT-4o-mini, Haiku; only 1.2% behind Sonnet)

---

## Production Cost Estimates

### Understanding Evaluation vs Production

#### LLM Processing (Keyword Extraction + Emotion/Intent)

**Evaluation Approach:**
- Sent entire conversation in one API call (batch processing) to save on costs.
- Typical conversation: **22 turns (median)**, range: 8-50 turns
- Each message processed exactly once
- Cost: $0.000397 per conversation (Scout keyword-only)

**Production Reality:**
- Chunk-based processing: Analyzes last 4 messages after every 2 new messages
- Typical conversation (22 turns): ~11 API calls with overlapping context
- Each message processed ~2x on average due to sliding window overlap
- Cost multiplier: **2.0x** due to repeated processing
- Production cost: $0.000794 per conversation (Scout keyword-only)

**Example (8-turn conversation):**
```
Evaluation:  [Turn 1,2,3,4,5,6,7,8] → 1 API call (8 messages)

Production:
  Call 1: [Turn 1,2]           → 2 messages
  Call 2: [Turn 1,2,3,4]       → 4 messages (overlap!)
  Call 3: [Turn 3,4,5,6]       → 4 messages (overlap!)
  Call 4: [Turn 5,6,7,8]       → 4 messages (overlap!)
  Total: 14 messages / 8 unique = 1.75x ≈ 2x
```

**Why chunk-based?** Real-time insights require incremental analysis as conversation progresses.

#### STT Processing (Speech-to-Text)

**Both Evaluation AND Production:**
- Chunk-based processing with 2-second audio chunks
- 10-minute call = ~300 chunks (600 seconds ÷ 2 seconds per chunk)
- Each chunk sent as separate API call (simulates real-time streaming)
- Cost: $0.0185 per 10-min (Groq), $0.0600 per 10-min (OpenAI)
- **No multiplier needed** - evaluation already production-realistic

**Why chunk-based?** Real-time transcription requires processing audio as it arrives incrementally.

### Complete Stack Costs (10-Minute Call)

**Production-realistic estimates** (includes 2x multiplier for chunk-based LLM processing):

| Rank | Stack | STT | LLM (Kw+Em) | **Total** | vs Cheapest |
|------|-------|-----|-------------|-----------|-------------|
| 1 | **Groq Scout + Groq STT** | $0.0185 | $0.0016 | **$0.0201** | Baseline |
| 2 | GPT-4o-mini + Groq STT | $0.0185 | $0.0018 | $0.0203 | +1.1% |
| 3 | Groq Maverick + Groq STT | $0.0185 | $0.0029 | $0.0214 | +6.3% |
| 4 | Haiku 4.5 + Groq STT | $0.0185 | $0.0180 | $0.0365 | +81.7% |
| 5 | GPT-4o + Groq STT | $0.0185 | $0.0282 | $0.0467 | +132.6% |
| 6 | GPT-4o-mini + OpenAI STT | $0.0600 | $0.0018 | $0.0618 | +207.7% |
| 7 | Sonnet 4.5 + Groq STT | $0.0185 | $0.0548 | $0.0733 | +265.1% |
| 8 | Haiku 4.5 + OpenAI STT | $0.0600 | $0.0180 | $0.0780 | +288.3% |
| 9 | GPT-4o + OpenAI STT | $0.0600 | $0.0282 | $0.0882 | +339.2% |
| 10 | Sonnet 4.5 + OpenAI STT | $0.0600 | $0.0548 | $0.1148 | +471.7% |

**Key Insight:** STT represents 90%+ of total cost for Groq stacks. Groq's STT advantage (3.2x cheaper) drives massive savings.

---

## Keyword Extraction Results

### Small Models (150 Conversations)

| Model | F1 Score | Cost/Conv (Eval) | Cost/Conv (Prod) | Latency (Eval) | Latency (Prod Est.) |
|-------|----------|------------------|------------------|----------------|---------------------|
| **Groq Llama-4 Scout 17B** | **0.723** | $0.000398 | **$0.000796** | 905ms | **163ms/call** |
| Anthropic Claude Haiku 4.5 | 0.665 | $0.004501 | $0.009002 | 7,347ms | 1,322ms/call |
| OpenAI GPT-4o-mini | 0.617 | $0.000452 | $0.000904 | 12,876ms | 2,318ms/call |

**Winner:** Groq Scout
- Best F1 score (0.723)
- 11x cheaper than Haiku in production
- 8.1x faster than Haiku per API call

**Note:** Production latency estimated by dividing evaluation latency by median turns (22). In production, each chunk-based call processes 4 messages, so actual latency varies by context size.

### Large Models (150 Conversations)

| Model | F1 Score | Cost/Conv (Eval) | Cost/Conv (Prod) | Latency (Eval) | Latency (Prod Est.) |
|-------|----------|------------------|------------------|----------------|---------------------|
| Anthropic Claude Sonnet 4.5 | **0.732** | $0.013710 | $0.027420 | 17,850ms | 3,213ms/call |
| Groq Llama-4 Maverick | 0.715 | $0.000715 | **$0.001430** | 1,193ms | **215ms/call** |
| OpenAI GPT-4o | 0.698 | $0.007058 | $0.014116 | 8,251ms | 1,485ms/call |

**Winner (Quality):** Sonnet 4.5 (F1=0.732)
**Winner (Cost/Speed):** Groq Maverick
- 19x cheaper than Sonnet
- 15x faster than Sonnet per API call
- Only 2.3% lower F1 score

---

## Emotion/Intent Analysis Results

### Small Models

| Model | Accuracy | Cost/Conv (Prod) |
|-------|----------|------------------|
| **Groq Llama-4 Scout 17B** | Good | **$0.000794** |
| Anthropic Claude Haiku 4.5 | Good | $0.009002 |
| OpenAI GPT-4o-mini | Good | $0.000904 |

### Large Models

| Model | Accuracy | Cost/Conv (Prod) |
|-------|----------|------------------|
| **Groq Llama-4 Maverick** | Excellent | **$0.001430** |
| Anthropic Claude Sonnet 4.5 | Excellent | $0.027420 |
| OpenAI GPT-4o | Excellent | $0.014116 |

**Note:** Emotion/intent costs same as keyword extraction (same model, similar token usage).

---

## STT Evaluation Results

### Groq Whisper vs OpenAI Whisper

**Evaluation:** 10 conversations, 102.5 minutes total audio, 3,082 chunks (2-second chunks)

| Metric | Groq Whisper | OpenAI Whisper | Winner |
|--------|--------------|----------------|--------|
| **Real-time (<2s)** | **99.9%** | 98.6% | Groq |
| **Median Latency** | **473ms** | 819ms | Groq (1.7x faster) |
| **Mean Latency** | **523ms** | 1,918ms | Groq (3.7x faster) |
| **P95 Latency** | 552ms | 1,535ms | Groq |
| **Cost (per min)** | **$0.00185** | $0.00600 | Groq (3.2x cheaper) |
| **Success Rate** | 100% | 100% | Tie |

**Recommendation:** ⭐ **Deploy Groq Whisper for production real-time STT**
- 99.9% of chunks process in <2s (perfect for real-time!)
- 3.7x faster average latency
- 3.2x lower cost
- Consistent performance (P95: 552ms)

### STT Cost Breakdown (10-minute call)

| Provider | Cost |
|----------|------|
| Groq Whisper | $0.0185 |
| OpenAI Whisper | $0.0600 |
| **Savings with Groq** | **$0.0415 (69% cheaper)** |

---

## Latency Analysis

### User-Perceived Latency (10-Minute Call)

**What matters:** How responsive transcription feels = **STT per-chunk latency**

| Stack | STT Latency | LLM Latency | User Experience |
|-------|-------------|-------------|-----------------|
| **Groq Scout + Groq STT** | **473ms** | 163ms (bg) | ⭐ Most responsive |
| Groq Maverick + Groq STT | 473ms | 215ms (bg) | Excellent |
| GPT-4o-mini + Groq STT | 473ms | 2,318ms (bg) | Good (slow analysis) |
| Sonnet 4.5 + Groq STT | 473ms | 3,213ms (bg) | Good (slow analysis) |
| GPT-4o + OpenAI STT | 819ms | 1,485ms (bg) | Slower |
| Sonnet 4.5 + OpenAI STT | 819ms | 3,213ms (bg) | Slowest |

**Key Points:**
- **STT runs continuously** (300 chunks for 10-min call)
  - User sees transcription with per-chunk latency
  - Groq: 473ms lag per utterance
  - OpenAI: 819ms lag per utterance

- **LLM runs in background** (11 times total)
  - Doesn't block transcription
  - Fast LLM = fresher insights

**Cumulative time saved with Groq Scout (vs Sonnet + OpenAI):**
- STT: 104 seconds faster (346ms × 300 chunks)
- LLM: 34 seconds faster analysis
- **Total: 137 seconds saved per 10-min call**

---

## Cost Savings Breakdown

### Groq Scout vs Premium Stacks

| Comparison | Groq Scout | Premium | Savings |
|------------|------------|---------|---------|
| vs Sonnet + Groq STT | $0.0201 | $0.0733 | **72.6% cheaper** |
| vs GPT-4o + OpenAI STT | $0.0201 | $0.0882 | **77.2% cheaper** |
| vs Sonnet + OpenAI STT | $0.0201 | $0.1148 | **82.5% cheaper** |

### Groq Maverick vs Premium Stacks

| Comparison | Groq Maverick | Premium | Savings |
|------------|---------------|---------|---------|
| vs Sonnet + Groq STT | $0.0214 | $0.0733 | **70.9% cheaper** |
| vs GPT-4o + OpenAI STT | $0.0214 | $0.0882 | **75.8% cheaper** |
| vs Sonnet + OpenAI STT | $0.0214 | $0.1148 | **81.4% cheaper** |

**Key Insight:** Groq delivers **70-82% cost savings** across both small and large model tiers.

---

## Annual Projections

### Top 3 Most Cost-Effective Stacks (1,000 calls/month)

| Stack | Per Call | Monthly | Annual |
|-------|----------|---------|--------|
| **Groq Scout + Groq STT** | $0.0201 | $20.09 | **$241** |
| GPT-4o-mini + Groq STT | $0.0203 | $20.31 | $244 |
| Groq Maverick + Groq STT | $0.0214 | $21.36 | $256 |

### Annual Savings vs Premium Stacks

**Groq Scout vs:**
- GPT-4o + OpenAI STT ($889/year): **Save $648/year**
- Sonnet + OpenAI STT ($1,378/year): **Save $1,137/year**

**Groq Maverick vs:**
- GPT-4o + OpenAI STT ($889/year): **Save $633/year**
- Sonnet + OpenAI STT ($1,378/year): **Save $1,122/year**

**For 10,000 calls/month:** Savings scale to **$6,000-11,000 per year**

---

## Key Takeaways

### 1. Groq Scout = Triple Win
- ✅ **Cheapest:** $0.020/call
- ✅ **Fastest:** 473ms STT latency (1.7x faster)
- ✅ **Best Quality:** F1=0.723 (best among small models)

### 2. Cost Savings: 70-82% Cheaper
- Save $600-1,100/year per 1,000 calls/month
- Savings scale linearly with volume

### 3. Latency Advantage
- STT: 1.7x faster than OpenAI (473ms vs 819ms)
- LLM: 8-15x faster than competitors
- Critical for real-time call center scenarios

### 4. Quality Trade-offs Are Minimal
- Scout beats GPT-4o and Haiku on F1 score
- Only 1.2% behind Sonnet (0.723 vs 0.732)
- Negligible quality difference for massive cost/speed gains

### 5. Production Reality Matters
- Chunk-based processing = 2x more LLM tokens
- But LLM is only 8% of total cost with Groq
- STT dominates costs → Groq's STT advantage is key

---

## Recommendations

### For Cost-Sensitive Applications
**Deploy:** Groq Scout + Groq STT
- Best cost-performance ratio
- Excellent quality (F1=0.723)
- Fast real-time performance

### For Quality-Sensitive Applications
**Deploy:** Groq Maverick + Groq STT
- Competitive with premium models (F1=0.715)
- Still 71-81% cheaper than premium stacks
- Fast latency (688ms total)

### Hybrid Approach
**Strategy:** Route by conversation value
- High-value: Groq Maverick or even Sonnet
- Standard: Groq Scout
- All conversations: Groq STT (always best value)

---

**Last Updated:** 2025-11-17
**Evaluation Status:** Complete (150 conversations + 10 STT)
**Total Evaluation Cost:** ~$8
**Recommendation:** Groq Scout for cost-sensitive, Groq Maverick for quality-sensitive applications
