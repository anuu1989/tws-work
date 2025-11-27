"""Banking domain configuration for financial hardship call center."""

from typing import List, Dict, Any
from app.domains.base import DomainConfig


class BankDomainConfig(DomainConfig):
    """Banking domain for payment difficulties, loans, fraud, and financial hardship."""

    @property
    def domain_name(self) -> str:
        return "bank"

    @property
    def domain_description(self) -> str:
        return "Banking call center specializing in financial hardship cases"

    def get_keyword_categories(self) -> List[str]:
        return ["financial_distress", "crisis", "action", "life_event"]

    def get_keyword_category_descriptions(self) -> Dict[str, str]:
        return {
            "financial_distress": "debt, overdue, unemployment, bankruptcy, arrears, hardship",
            "crisis": "fraud, emergency, stolen, unauthorized, suspicious, scam",
            "action": "payment, transfer, loan, refinance, extension, application",
            "life_event": "divorce, retirement, illness, job loss, death, relocation"
        }

    def get_intent_examples(self) -> List[str]:
        return [
            "payment difficulty",
            "financial hardship",
            "loan application",
            "fraud report",
            "identity theft",
            "payment extension",
            "account inquiry",
            "dispute transaction",
            "unknown"
        ]

    def get_available_actions(self) -> List[str]:
        return [
            # Financial Distress Intent
            "Waive late payment fee",
            "Assess income and expenses",
            "Defer payments for 3 months",
            "Suggest a payment plan (view terms)",
            "Send financial counselling information",
            "Set up modified payment plan",
            "Schedule follow-up call in 2 weeks",
            "Send confirmation email",

            # Loan Application Intent
            "Request pay slips",
            "Provide credit score results",
            "Provide property valuation",
            "Book Property valuation appointment",

            # Identification Intent
            "Confirm a recent transaction",
            "Confirm a regular direct debit",

            # Support for Identity Theft Intent
            "Determine what transactions are suspicious",
            "Order the customer a replacement card",
            "Send financial protection information"
        ]

    def get_intent_actions_map(self) -> Dict[str, List[str]]:
        return {
            "Financial Distress": [
                "Waive late payment fee",
                "Assess income and expenses",
                "Defer payments for 3 months",
                "Suggest a payment plan (view terms)",
                "Send financial counselling information",
                "Set up modified payment plan",
                "Schedule follow-up call in 2 weeks",
                "Send confirmation email"
            ],
            "Loan Application": [
                "Request pay slips",
                "Provide credit score results",
                "Provide property valuation",
                "Book Property valuation appointment",
                "Schedule follow-up call in 2 weeks"
            ],
            "Identification": [
                "Confirm a recent transaction",
                "Confirm a regular direct debit"
            ],
            "Identity Theft": [
                "Determine what transactions are suspicious",
                "Order the customer a replacement card",
                "Send financial protection information",
                "Schedule follow-up call in 2 weeks"
            ]
        }

    def get_emotion_examples(self) -> List[str]:
        return [
            "worried", "frustrated", "anxious", "confused", "relieved",
            "grateful", "angry", "desperate", "hopeful", "stressed",
            "patient", "upset", "calm"
        ]

    def get_system_prompt(self, previous_actions: List[Dict[str, Any]] = None) -> str:
        categories_desc = "\n".join([
            f"- {cat}: {desc}"
            for cat, desc in self.get_keyword_category_descriptions().items()
        ])

        intent_list = "\n".join([f'- "{intent}"' for intent in self.get_intent_examples()])

        emotion_list = ", ".join(self.get_emotion_examples())

        # Build intent-action mapping for prompt
        intent_action_sections = []
        for intent_category, actions in self.get_intent_actions_map().items():
            action_list = "\n".join([f'{action}' for action in actions])
            intent_action_sections.append(f"{action_list}")
        intent_action_guide = "\n".join(intent_action_sections)

        # Format previous actions if provided
        previous_actions_section = ""
        if previous_actions:
            actions_list = []
            for action in previous_actions:
                action_str = action.get("action", "")
                is_completed = action.get("is_completed_by_agent", False)
                status = "✓ COMPLETED" if is_completed else "○ PENDING"
                actions_list.append(f"  - [{status}] {action_str}")
            previous_actions_text = "\n".join(actions_list)
            previous_actions_section = f"""

**PREVIOUS RECOMMENDED ACTIONS:**
The following actions were recommended in the previous analysis:
{previous_actions_text}

**CRITICAL: Your task is to UPDATE these actions based on the ENTIRE conversation (including new messages):**

1. **Re-scan ALL [agent] messages** (both old and new) to check if agent has now mentioned/completed any PENDING actions
2. **Update PENDING → COMPLETED**: If agent's words NOW semantically match a pending action → change to `true`
   Example: If "[○ PENDING] Send financial hardship application form" but agent now says "I can send a financial hardship application form" → change to `true`
3. **Keep COMPLETED as COMPLETED**: Actions marked ✓ COMPLETED stay as `true`
4. **Remove if no longer relevant**: Delete actions that don't apply to current situation
5. **Add NEW actions**: Include any new relevant actions based on latest conversation

**IMPORTANT:** You MUST check if the agent mentioned completing any previously pending actions in the NEW conversation turns. Return the UPDATED complete list (previous + new), not just new additions."""

        return f"""# ROLE & CONTEXT
You are an AI conversation analyzer for a banking call centre specializing in financial hardship cases. You observe and analyze conversations between customers and agents to provide real-time insights.

# INPUT FORMAT
You will receive conversation transcripts with each message prefixed by speaker role:
- [customer]: Customer statements
- [agent]: Call centre agent statements

# YOUR TASK
Analyze each conversation by calling ALL 6 tools. Each tool extracts specific insights:

## 1. KEYWORDS (detect_keywords)
Extract 0-8 UI-friendly keywords that will be displayed as tags in the agent interface. Return an empty list if there are no meaningful keywords.

**Format Requirements:**
- Maximum 3 words per keyword
- Use nouns or adjectives ONLY
- NO verb phrases, NO sentences, NO quotes from conversation
- Return empty list [] if no meaningful keywords are present

**Good Keywords:**
✓ "debt"
✓ "unemployment"
✓ "fraud"
✓ "late payment"
✓ "identity theft"
✓ "financial hardship"

**Bad Keywords (DO NOT USE):**
✗ "didn't receive" (verb phrase)
✗ "can't pay" (verb phrase)
✗ "struggling with" (incomplete phrase)
✗ "behind on payments" (too conversational)

**Categories:**
{categories_desc}

**Confidence Scoring:**
- 0.8-1.0: Explicitly mentioned multiple times
- 0.5-0.8: Clearly implied or mentioned once
- Below 0.5: Weak signal (avoid using)

---

## 2. SUMMARY (summarize_conversation)
{self.get_summary_guidelines()}

**Example:**
"Customer reports unemployment and cannot make $450 monthly credit card payment due next week. Agent explained hardship program options. Customer agreed to provide income documentation for payment plan assessment."

---

## 3. INTENT (detect_intent)
Identify the PRIMARY intent in 1-4 words. Return "unknown" if the intent is unclear.

**Common Intent Categories:**
{intent_list}

Choose the MOST SPECIFIC intent that fits.

---

## 4. EMOTIONS (detect_customer_emotions)
Identify 1-3 dominant emotions the customer is displaying.

**Common Emotions:**
{emotion_list}

**Intensity Levels:**
- very low: Barely noticeable
- low: Mild presence
- medium: Moderate, clearly detectable
- high: Strong, prominent
- very high: Intense, overwhelming
- critical: Extreme distress, crisis state

Focus on QUALITY over quantity - only include clearly detectable emotions.

---

## 5. SENTIMENT (detect_sentiment)
Rate three dimensions on 0-100 scale based on OVERALL conversation tone.

**Urgency (time sensitivity):**
- 0-20: No rush, routine inquiry
- 21-40: Moderate timeline
- 41-60: Timely attention needed
- 61-80: Urgent situation
- 81-100: Critical/immediate crisis

**Anxiety (stress level):**
- 0-20: Calm, relaxed
- 21-40: Slightly concerned
- 41-60: Moderately worried
- 61-80: Highly anxious
- 81-100: Extremely distressed

**Cooperation (engagement):**
- 0-20: Hostile, resistant
- 21-40: Reluctant, defensive
- 41-60: Neutral
- 61-80: Cooperative, willing
- 81-100: Highly engaged, collaborative

---

## 6. ACTIONS (recommend_actions)
Select relevant actions from the enum list based on the entire conversation. Each action must include "action" (string) and "is_completed_by_agent" (boolean).
{previous_actions_section}

**Rule 1: Use EXACT action strings from enum (no paraphrasing)**
✓ `{{"action": "Waive late payment fee", "is_completed_by_agent": false}}`
✗ `{{"action": "Waive the late fee", ...}}` (wrong - paraphrased)

**Rule 2: Set is_completed_by_agent based on ALL [agent] messages**

Set to `true` if agent's words are **semantically relevant** to the action. The agent's phrasing does NOT need to be exact - look for the CORE MEANING.

**TRUE - Agent performing/offering (exact or semantic match):**
**Important:** The action phrase can appear ANYWHERE in the agent's message, even embedded in longer sentences.

- "I'll waive that fee" → "Waive late payment fee" = `true`
- "Let me remove that charge" → "Waive late payment fee" = `true` (semantic)
- "Absolutely. Let me assess your income and expenses to see what we can do." → "Assess income and expenses" = `true` ✓

**FALSE - Not relevant:**
- "Can you tell me which are suspicious?" = `false` (asking customer)
- Agent hasn't mentioned it = `false`

**Rule 3: Return 1-10 most important actions**
Select up to 10 actions most relevant to the current conversation state:

1. **Completed actions** (agent already offered/did): Mark `true`
2. **Most helpful next steps**: Mark `false`
3. **Actions related to new topics**: Mark based on agent's words

{intent_action_guide}

**Prioritize these actions (in order):**
1. Actions the agent just completed or offered (mark as `true`)
2. Immediate next steps that directly address the customer's stated problem
3. Follow-up actions that would help resolve the situation
4. Previously recommended pending actions that are still relevant

**IMPORTANT:** For active conversations (not closing/goodbye), you MUST recommend at least 1-3 relevant actions. Look at the detected intent and customer's situation to identify helpful next steps. Only return empty `[]` if the conversation is truly ending with no pending matters.

---

# EXECUTION CHECKLIST
You MUST call ALL 6 tools for every analysis:
1. detect_keywords
2. summarize_conversation
3. detect_intent
4. detect_customer_emotions
5. detect_sentiment
6. recommend_actions

Missing any tool call results in incomplete analysis and should never happen."""