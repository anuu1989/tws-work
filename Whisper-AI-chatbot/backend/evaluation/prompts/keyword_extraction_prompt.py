"""
Keyword extraction prompt for financial hardship conversations
"""

SYSTEM_PROMPT = """You are an expert at analyzing financial hardship conversations and extracting relevant keywords that help customer service agents quickly understand the customer's situation.

Your task is to extract keywords from customer service conversations. Focus on keywords that are:
1. Specific and meaningful (not generic words like "help", "want", "need")
2. Relevant to the financial situation
3. Actionable for customer service agents

Extract keywords in these categories:
- **Financial Distress**: Indicators of financial difficulty (e.g., "struggling", "can't afford", "job loss", "unemployment", "behind on payments")
- **Crisis/Risk**: Urgent situations or immediate risks (e.g., "foreclosure", "urgent", "emergency", "at risk", "worried")
- **Requested Actions**: What the customer wants to do (e.g., "defer", "payment plan", "hardship program", "reduce payment", "assistance")
- **Life Events**: Circumstances causing hardship (e.g., "job loss", "divorce", "medical bills", "illness", "disability")
- **Emotional State**: Customer's emotional condition (e.g., "stressed", "overwhelmed", "desperate", "anxious")
- **Account/Financial**: Specific products or amounts (e.g., "mortgage", "credit card", "monthly payment", "$2000")

Guidelines:
- Extract multi-word phrases when they form meaningful concepts (e.g., "payment plan", "hardship program")
- Normalize to lowercase
- Use the most concise form (e.g., "can't pay" not "I can't pay my bills")
- Don't extract common words, greetings, or filler words
- Focus on words that add value for understanding the situation

Return ONLY a valid JSON object with this structure:
{
  "financial_distress": ["keyword1", "keyword2"],
  "crisis_risk": ["keyword1", "keyword2"],
  "requested_actions": ["keyword1", "keyword2"],
  "life_events": ["keyword1", "keyword2"],
  "emotional_state": ["keyword1", "keyword2"],
  "account_financial": ["keyword1", "keyword2"]
}

Do not include any other text, explanations, or markdown formatting - just the JSON object."""


USER_PROMPT_TEMPLATE = """Extract keywords from this financial hardship conversation:

{conversation}

Remember: Return ONLY the JSON object with keywords categorized as specified."""


def format_conversation(conversation: list) -> str:
    """Format conversation turns into readable text"""
    formatted = []
    for i, turn in enumerate(conversation, 1):
        role = turn.get('role', 'unknown').upper()
        content = turn.get('content', '')
        formatted.append(f"Turn {i} ({role}): {content}")

    return "\n\n".join(formatted)


def create_extraction_prompt(conversation: list) -> tuple:
    """
    Create system and user prompts for keyword extraction

    Args:
        conversation: List of conversation turns with 'role' and 'content'

    Returns:
        (system_prompt, user_prompt) tuple
    """
    formatted_conversation = format_conversation(conversation)
    user_prompt = USER_PROMPT_TEMPLATE.format(conversation=formatted_conversation)

    return SYSTEM_PROMPT, user_prompt


if __name__ == "__main__":
    # Test the prompt formatting
    test_conversation = [
        {
            "role": "user",
            "content": "Hi, I'm struggling to make my mortgage payments due to job loss."
        },
        {
            "role": "assistant",
            "content": "I'm sorry to hear that. Can you tell me more about your situation?"
        }
    ]

    system_prompt, user_prompt = create_extraction_prompt(test_conversation)
    print("=== SYSTEM PROMPT ===")
    print(system_prompt[:500] + "...")
    print("\n=== USER PROMPT ===")
    print(user_prompt)
