# Evaluation Methodology

Complete technical guide for LLM keyword extraction evaluation using inter-model consensus.

## Table of Contents

- [Approach](#approach)
- [Evaluation Types](#evaluation-types)
- [Metrics Reference](#metrics-reference)
- [Running Evaluations](#running-evaluations)
- [Interpreting Results](#interpreting-results)
- [Best Practices](#best-practices)
- [Troubleshooting](#troubleshooting)

---

## Approach

### Inter-Model Consensus

We use the same 3 models as both annotators AND evaluation targets. This measures **relative performance** and **inter-model agreement**, not absolute correctness.

**Why?**
- ✅ Cost-effective (no manual annotation needed)
- ✅ Scalable to large datasets
- ✅ Provides actionable model selection insights
- ❌ No independent ground truth (requires manual validation of sample)

### Evaluation Workflow

```
1. Extract Keywords
   For each conversation:
   ├─ Claude 4.5 Sonnet → keywords → Set C
   ├─ GPT-4o → keywords → Set O
   └─ Groq Llama 4 Scout → keywords → Set G

2. Calculate Pairwise Agreement
   ├─ Claude ↔ OpenAI (Jaccard, F1, overlap)
   ├─ Claude ↔ Groq
   └─ OpenAI ↔ Groq

3. Build Consensus
   Consensus = keywords appearing in ≥2 models
   ├─ Strong (3/3): High confidence
   ├─ Moderate (2/3): Medium confidence
   └─ Unique (1/3): Needs validation

4. Evaluate Models vs Consensus
   For each model:
   ├─ Precision = |Model ∩ Consensus| / |Model|
   ├─ Recall = |Model ∩ Consensus| / |Consensus|
   └─ F1 = 2 × (P × R) / (P + R)

5. Analyze Unique Keywords
   ├─ Are they valuable insights or noise?
   ├─ Category-specific patterns?
   └─ Model-specific strengths?

6. Manual Validation (25-33% sample)
   ├─ Review consensus quality
   ├─ Validate unique keywords
   └─ Calculate confidence bounds
```

---

## Evaluation Types

### 1. Integrated Evaluation ⭐ Recommended

**Purpose:** Test production LLMService classes

```bash
python evaluation/baseline/run_evaluation_integrated.py \
  --num-conversations 20 \
  --phase phase1
```

**Characteristics:**
- Uses production `LLMServiceFactory` and service classes
- Async API calls matching production behavior
- Tool calling for structured outputs
- Validates actual production code path

**When to Use:**
- Model selection for production
- Pre-deployment testing
- Baseline metrics
- CI/CD validation

**Cost:** ~$0.021/conversation (3 models)

---

### 2. Standalone Evaluation

**Purpose:** Rapid prototyping and testing

```bash
python evaluation/baseline/run_evaluation.py \
  --num-conversations 20 \
  --phase phase1
```

**Characteristics:**
- Direct API clients (not production code)
- Synchronous calls
- Fast iteration
- Easy debugging

**When to Use:**
- Framework development
- Quick smoke tests
- Prompt experimentation

**Cost:** ~$0.021/conversation (3 models)

---

### 3. Chunked Evaluation

**Purpose:** Analyze keyword evolution in streaming scenarios

```bash
python evaluation/baseline/run_evaluation_chunked.py \
  --num-conversations 10 \
  --phase chunked_test \
  --chunk-size 4
```

**Characteristics:**
- Processes conversations in 4-turn chunks (configurable)
- Cumulative analysis (each chunk includes previous turns)
- Tracks stability, false positives, convergence

**When to Use:**
- Understanding keyword evolution
- Testing incremental extraction
- Measuring stability and convergence

**Cost:** ~$0.27/conversation (13x more expensive due to cumulative processing)

**Key Metrics:**
- **Stability Rate**: % final keywords that persist
- **False Positive Rate**: % early keywords that disappear
- **Late Discovery Rate**: % final keywords only found late
- **Convergence Chunk**: When keywords stabilize

---

## Metrics Reference

### Pairwise Agreement

**Jaccard Similarity**
- Formula: |A ∩ B| / |A ∪ B|
- Range: 0.0 to 1.0
- Interpretation:
  - \> 0.7: High agreement
  - 0.5-0.7: Moderate agreement
  - < 0.5: Low agreement

**F1 Score (Pairwise)**
- Formula: 2 × (Precision × Recall) / (Precision + Recall)
- Treats one model as gold standard
- Symmetric (average both directions)

### Consensus Metrics

**Strong Consensus (3/3 models)**
- All models agree
- High confidence keywords
- Safe for production use

**Moderate Consensus (2/3 models)**
- Two models agree
- Medium confidence
- Consider with validation

**Unique Keywords (1/3 models)**
- Only one model extracts
- Could be insights OR noise
- Requires manual validation

### Model vs Consensus

**Precision**
- Formula: |Model ∩ Consensus| / |Model|
- High = Conservative extraction (sticks to agreed keywords)
- Low = Over-extraction (many unique keywords)

**Recall**
- Formula: |Model ∩ Consensus| / |Consensus|
- High = Comprehensive (catches most consensus)
- Low = Misses important keywords

**F1 Score**
- Formula: 2 × (Precision × Recall) / (Precision + Recall)
- Balanced performance measure
- Primary metric for model selection

### Cost-Performance

**F1/Dollar**
- Quality per unit cost
- Higher is better
- Identifies best value

**F1/Second**
- Quality per unit time
- Higher is better
- Important for real-time apps

**Keywords/Dollar**
- Extraction efficiency
- Context-dependent (more isn't always better)

---

## Running Evaluations

### Quick Test (1 conversation)

```bash
python evaluation/baseline/run_evaluation_integrated.py \
  --num-conversations 1 \
  --phase test
```

**Purpose:** Verify setup, test prompts
**Time:** 30 seconds
**Cost:** ~$0.02

### Phase 1: Small Sample (20 conversations)

```bash
python evaluation/baseline/run_evaluation_integrated.py \
  --num-conversations 20 \
  --phase phase1
```

**Purpose:** Validate methodology, estimate costs
**Time:** 5-10 minutes
**Cost:** ~$0.33

**Next Step:** Manual validation of 5-7 conversations (25%)

### Phase 2: Medium Sample (50 conversations)

```bash
python evaluation/baseline/run_evaluation_integrated.py \
  --num-conversations 50 \
  --phase phase2
```

**Purpose:** Statistical validation, model comparison
**Time:** 15-25 minutes
**Cost:** ~$0.82

**Next Step:** Review metrics, make preliminary decision

### Phase 3: Full Dataset (150 conversations)

```bash
python evaluation/baseline/run_evaluation_integrated.py \
  --num-conversations 150 \
  --phase phase3
```

**Purpose:** Comprehensive baseline, final decision
**Time:** 45-75 minutes
**Cost:** ~$2.46

**Next Step:** Document decision, deploy chosen model

### Generate Reports

```bash
python evaluation/baseline/generate_detailed_report.py --phase phase1
```

**Report Sections:**
- Executive Summary Dashboard
- Quality Analysis per Model
- Inter-Model Agreement
- Consensus Analysis
- Cost-Performance Analysis
- Recommendations

---

## Interpreting Results

### Agreement Levels

**High Agreement (> 0.70 pairwise F1)**
- ✅ Models converge on similar keywords
- ✅ Consensus likely high quality
- → Choose model based on cost/speed

**Medium Agreement (0.50-0.70 pairwise F1)**
- ⚠️ Different extraction strategies
- → Investigate divergences
- → Consider ensemble or deeper analysis

**Low Agreement (< 0.50 pairwise F1)**
- ❌ Significant divergence
- → Manual validation required
- → Refine prompts before choosing

### Model Performance Patterns

**High Precision, Low Recall (Conservative)**
- Extracts fewer keywords
- Rarely wrong, but misses some
- Good for high-confidence use cases

**Low Precision, High Recall (Comprehensive)**
- Extracts many keywords
- Catches most but may over-extract
- Good for comprehensive coverage

**Balanced F1**
- Good all-around performance
- Recommended for production

### Unique Keywords Analysis

```
If unique keywords are:
├─ Mostly valid → Model has valuable perspective
├─ Mostly noise → Model over-extracts
└─ Category-specific → Domain strength/weakness
```

### Chunked Evaluation Patterns

**Quick Convergence (Chunks 1-5)**
- Quickly identifies stable keywords
- Good for streaming scenarios

**Late Convergence (Chunks 8+)**
- Needs substantial context
- Not ideal for real-time updates

**High False Positive Rate (> 50%)**
- Makes premature conclusions
- Needs full context for accuracy

---

## Best Practices

### 1. Evaluation Workflow

```
Step 1: Quick Test (1 conversation)
   ↓ verify setup
Step 2: Phase 1 (20 conversations)
   ↓ validate approach
Step 3: Manual Validation (25-33% sample)
   ↓ check quality
Step 4: Refine if needed
   ↓ adjust prompts
Step 5: Phase 2 (50 conversations)
   ↓ statistical validation
Step 6: Final Decision & Documentation
   ↓ deploy
Production Monitoring
```

### 2. When to Use Each Type

| Scenario | Recommended |
|----------|-------------|
| Production validation | Integrated |
| Quick prototyping | Standalone |
| Model selection | Integrated + Report |
| Keyword evolution | Chunked |
| CI/CD pipeline | Integrated (small sample) |
| Prompt refinement | Standalone |

### 3. Manual Validation Steps

**Sample:** 25-33% of evaluated conversations

**For each sample:**
1. Review original conversation
2. Check consensus keywords:
   - Correct extractions?
   - Missing important keywords?
   - Wrong/irrelevant keywords?
3. Check unique keywords:
   - Valuable insights?
   - Noise/hallucinations?
4. Rate overall quality (1-5)

**Calculate:**
- Consensus accuracy rate
- Unique keyword validity rate
- Overall confidence in results

### 4. Model Selection Criteria

**Consider:**
- ✓ F1 score (quality)
- ✓ Cost per conversation
- ✓ Latency (real-time requirements)
- ✓ Stability rate (chunked)
- ✓ Unique keyword quality (manual validation)

**Don't rely solely on:**
- ❌ Consensus agreement (can be wrong)
- ❌ Lowest cost (may sacrifice quality)
- ❌ Highest F1 (may overfit to other models)

### 5. Continuous Monitoring

**Track over time:**
- Pairwise agreement trends
- Cost per conversation
- Latency trends
- Consensus rate
- False positive rate

**Set alerts for:**
- Agreement drops below 0.5
- Cost increases > 20%
- Latency increases > 50%

---

## Troubleshooting

### API Key Errors

```
✗ Anthropic client failed: ANTHROPIC_API_KEY not found
```

**Solution:** Add API keys to `.env`:
```bash
ANTHROPIC_API_KEY=your_key
ANTHROPIC_MODEL=claude-sonnet-4-5-20250929

OPENAI_API_KEY=your_key
OPENAI_MODEL=gpt-4o

GROQ_API_KEY=your_key
GROQ_MODEL=meta-llama/llama-4-scout-17b-16e-instruct
```

### Dataset Not Found

```
FileNotFoundError: tests/TW Financial Hardship Batch.json
```

**Solution:** Ensure dataset exists in `backend/tests/` directory

### Import Errors

```
ModuleNotFoundError: No module named 'pydantic_settings'
```

**Solution:**
```bash
pip install anthropic openai groq pydantic-settings fastapi uvicorn boto3 numpy
```

### JSON Serialization Errors

```
TypeError: Object of type int64 is not JSON serializable
```

**Solution:** Already handled by `NumpyEncoder` in integrated/chunked evaluations

### Memory Issues

```
MemoryError: Unable to allocate array
```

**Solution:** Reduce `--num-conversations` or run in batches

### Rate Limits

If you hit rate limits, evaluation will show errors. Wait a few minutes and re-run.

---

## Limitations

### 1. No Independent Ground Truth
**Impact:** Can't measure absolute correctness
**Mitigation:** Manual validation of 25-33% sample provides confidence bounds

### 2. Circular Reference
**Impact:** Evaluating models against themselves
**Mitigation:** Focus on relative performance, not absolute accuracy

### 3. Consensus Bias
**Impact:** Majority agreement doesn't guarantee correctness
**Mitigation:** Analyze unique keywords separately, validate manually

### 4. Prompt Sensitivity
**Impact:** Results depend heavily on prompt quality
**Mitigation:** Use consistent prompts, iterate based on Phase 1

### 5. Model Size Inequality
**Impact:** Not apples-to-apples comparison
- Groq: 17B parameters
- Claude: 200B+ parameters
- GPT-4o: 1.7T parameters

**Mitigation:** Recognize that smaller model winning is impressive, not a bug

---

## File Structure

```
evaluation/
├── README.md                           # Quick start with results
├── METHODOLOGY.md                      # This document
│
├── baseline/
│   ├── run_evaluation_integrated.py    # Production evaluation ⭐
│   ├── run_evaluation.py               # Standalone evaluation
│   ├── run_evaluation_chunked.py       # Chunked evaluation
│   ├── generate_detailed_report.py     # Report generator
│   └── metrics_calculator.py           # Metrics computation
│
├── prompts/
│   └── keyword_extraction_prompt.py    # Consistent prompts
│
├── utils/
│   ├── dataset_loader.py               # Load conversations
│   └── model_clients.py                # API clients
│
└── results/
    ├── phase1_results.json             # 20 conversations
    ├── phase2_results.json             # 50 conversations
    └── phase3_results.json             # 150 conversations
```

---

**Last Updated:** 2025-10-28
**Version:** 1.0
**Framework:** Inter-Model Consensus Evaluation
