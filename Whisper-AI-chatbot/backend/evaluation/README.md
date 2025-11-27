# AI Model Evaluation Framework

Comprehensive evaluation framework for LLM keyword extraction, emotion/intent analysis, and STT transcription services across Groq, Anthropic, and OpenAI models.

---

## 🏆 Executive Summary

### 💰 Production Cost Estimates (10-Minute Call)

**Complete stack costs** with production-realistic estimates (chunk-based LLM + chunk-based STT):

| Stack | Cost | vs Cheapest |
|-------|------|-------------|
| **Groq Scout + Groq STT** | **$0.020** | Baseline |
| **Groq Maverick + Groq STT** | **$0.021** | +6% |
| GPT-4o-mini + OpenAI Whisper | $0.062 | +207% |
| Haiku 4.5 + OpenAI Whisper | $0.078 | +288% |
| GPT-4o + OpenAI Whisper | $0.088 | +339% |
| Sonnet 4.5 + OpenAI Whisper | $0.115 | +472% |

**Annual Savings (1,000 calls/month):**
- Groq Scout: **$241/year**
- Premium stacks: $889-$1,378/year
- **Save $600-1,100/year with Groq**

---

## 📊 Key Results

### Keyword Extraction (150 Conversations)

**Small Models:**
- **Groq Scout:** F1=0.723, $0.0008/conv (prod), 163ms/call
- Haiku 4.5: F1=0.665, $0.0090/conv (prod), 1,322ms/call
- GPT-4o-mini: F1=0.617, $0.0009/conv (prod), 2,318ms/call

**Large Models:**
- **Sonnet 4.5:** F1=0.732 (best quality), $0.0274/conv (prod), 3,213ms/call
- **Groq Maverick:** F1=0.715, $0.0014/conv (prod), 215ms/call (19x cheaper)
- GPT-4o: F1=0.698, $0.0141/conv (prod), 1,485ms/call

###  STT (10 Conversations, 102.5 Minutes Audio)

| Provider | Latency | Real-time | Cost |
|----------|---------|-----------|------|
| **Groq Whisper** | **473ms** | **99.9%** | **$0.0185/10-min** |
| OpenAI Whisper | 819ms | 98.6% | $0.0600/10-min |

**Groq is 1.7x faster and 3.2x cheaper**

---

## 🚀 Quick Start

### 1. Install Dependencies

```bash
# Core dependencies
pip install anthropic openai groq pydantic-settings

# For STT evaluation
brew install ffmpeg  # macOS
pip install pydub
```

### 2. Configure API Keys

Add to `.env`:
```bash
GROQ_API_KEY=your_groq_key
ANTHROPIC_API_KEY=your_anthropic_key  # optional
OPENAI_API_KEY=your_openai_key  # optional
```

### 3. Run Evaluations

**Small Models (Scout, Haiku, GPT-4o-mini):**
```bash
# Test with 1 conversation
uv run python evaluation/baseline/run_evaluation_small_models.py \
  --num-conversations 1 \
  --task keyword

# Full evaluation (150 conversations, ~$0.08, ~2 hours)
uv run python evaluation/baseline/run_evaluation_small_models.py \
  --num-conversations 150 \
  --task keyword
```

**Large Models (Maverick, Sonnet, GPT-4o):**
```bash
# Test with 1 conversation
uv run python evaluation/baseline/run_evaluation_large_models.py \
  --num-conversations 1 \
  --task keyword

# Full evaluation (150 conversations, ~$3.15, ~2.5 hours)
uv run python evaluation/baseline/run_evaluation_large_models.py \
  --num-conversations 150 \
  --task keyword
```

**STT Evaluation (Chunk-based):**
```bash
# Test with 1 conversation (~10 min audio)
uv run python evaluation/baseline/run_evaluation_stt_chunked.py \
  --max-conversations 1 \
  --chunk-duration 2000

# Full evaluation (10 conversations, ~100 min audio, ~$0.80)
uv run python evaluation/baseline/run_evaluation_stt_chunked.py \
  --chunk-duration 2000
```

---

## 📚 Documentation

- **[RESULTS.md](RESULTS.md)** - Complete evaluation results and analysis
- **[METHODOLOGY.md](METHODOLOGY.md)** - Evaluation methodology and best practices

---

## 🎯 Recommendations

### For Cost-Sensitive Applications
**Deploy:** Groq Scout + Groq STT
- Best cost-performance ratio ($0.020/call)
- Excellent quality (F1=0.723)
- Fast real-time performance (473ms latency)

### For Quality-Sensitive Applications
**Deploy:** Groq Maverick + Groq STT
- Competitive quality (F1=0.715, only 2% behind Sonnet)
- Still 71-81% cheaper than premium stacks
- Fast latency (688ms total)

### Hybrid Approach
- High-value conversations: Groq Maverick or Sonnet
- Standard conversations: Groq Scout
- All conversations: Groq STT (always best value)

---

## 📁 Repository Structure

```
evaluation/
├── README.md                              # This file - Executive summary
├── RESULTS.md                             # Complete evaluation results
├── METHODOLOGY.md                         # Evaluation methodology
│
├── baseline/
│   ├── run_evaluation_small_models.py     # Scout, Haiku, GPT-4o-mini
│   ├── run_evaluation_large_models.py     # Maverick, Sonnet, GPT-4o
│   ├── run_evaluation_stt_chunked.py      # STT chunk-based evaluation
│   └── metrics_calculator.py              # Metrics computation
│
├── utils/
│   ├── dataset_loader.py                  # Dataset loading
│   └── model_clients.py                   # API clients
│
└── results/                                # Evaluation outputs (JSON)
```

---

## 💡 Key Insights

1. **STT Dominates Costs:** 90%+ of total cost with Groq stacks
2. **Chunk-Based Processing:** Production uses 2x more LLM tokens than evaluation
3. **Groq's Dual Advantage:** 3.2x cheaper STT + 10-30x cheaper LLM
4. **Quality Trade-offs Minimal:** Scout only 1.2% behind Sonnet on F1
5. **Real-Time Performance:** Groq STT processes 99.9% of chunks in <2s

---

**Last Updated:** 2025-11-17
**Evaluation Status:** Complete (150 conversations + 10 STT)
**Total Evaluation Cost:** ~$8
**Recommendation:** Groq Scout + Groq STT for production
