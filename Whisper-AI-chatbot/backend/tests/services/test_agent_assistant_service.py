import pytest
from app.services.agent_assistant_service import (
    _get_canonical_tools,
    _convert_to_anthropic_format,
    _convert_to_openai_compatible_format,
    get_agent_assistant_tools_anthropic,
    get_agent_assistant_tools_groq,
    get_agent_assistant_tools_openai,
    get_system_prompt,
    format_tool_results,
)


# Canonical Tools Tests


def test_canonical_tools_structure():
    """Test that canonical tools have the expected structure"""
    tools = _get_canonical_tools(domain="bank")

    assert isinstance(tools, list)
    assert len(tools) > 0

    # Check first tool structure
    tool = tools[0]
    assert "name" in tool
    assert "description" in tool
    assert "parameters" in tool

    # Check parameters structure
    params = tool["parameters"]
    assert params["type"] == "object"
    assert "properties" in params
    assert "required" in params


def test_detect_keywords_tool_exists():
    """Test that detect_keywords tool is defined"""
    tools = _get_canonical_tools()
    tool_names = [tool["name"] for tool in tools]

    assert "detect_keywords" in tool_names


def test_detect_keywords_has_required_fields():
    """Test that detect_keywords has keywords field"""
    tools = _get_canonical_tools()
    detect_keywords = next(t for t in tools if t["name"] == "detect_keywords")

    properties = detect_keywords["parameters"]["properties"]
    assert "keywords" in properties

    # Check required fields
    required = detect_keywords["parameters"]["required"]
    assert "keywords" in required


def test_summarize_conversation_tool_exists():
    """Test that summarize_conversation tool is defined"""
    tools = _get_canonical_tools()
    tool_names = [tool["name"] for tool in tools]

    assert "summarize_conversation" in tool_names


def test_summarize_conversation_has_required_fields():
    """Test that summarize_conversation has conversation_summary field"""
    tools = _get_canonical_tools()
    summarize_conv = next(t for t in tools if t["name"] == "summarize_conversation")

    properties = summarize_conv["parameters"]["properties"]
    assert "conversation_summary" in properties

    # Check required fields
    required = summarize_conv["parameters"]["required"]
    assert "conversation_summary" in required


def test_canonical_tools_count():
    """Test that we have exactly 6 tools defined"""
    tools = _get_canonical_tools()
    assert len(tools) == 6


# Anthropic Format Tests


def test_anthropic_format_structure():
    """Test that Anthropic format has correct structure"""
    canonical = _get_canonical_tools()
    anthropic = _convert_to_anthropic_format(canonical)

    assert isinstance(anthropic, list)
    assert len(anthropic) == len(canonical)

    # Check first tool
    tool = anthropic[0]
    assert "name" in tool
    assert "description" in tool
    assert "input_schema" in tool
    assert "parameters" not in tool  # Should be renamed to input_schema


def test_anthropic_input_schema_matches_parameters():
    """Test that input_schema contains the same data as parameters"""
    canonical = _get_canonical_tools()
    anthropic = _convert_to_anthropic_format(canonical)

    for canon_tool, anthropic_tool in zip(canonical, anthropic):
        assert anthropic_tool["name"] == canon_tool["name"]
        assert anthropic_tool["description"] == canon_tool["description"]
        assert anthropic_tool["input_schema"] == canon_tool["parameters"]


def test_get_agent_assistant_tools_anthropic():
    """Test the public Anthropic function"""
    tools = get_agent_assistant_tools_anthropic()

    assert isinstance(tools, list)
    assert len(tools) > 0
    assert "input_schema" in tools[0]
    assert "detect_keywords" == tools[0]["name"]


# OpenAI-Compatible Format Tests (Groq and OpenAI)


def test_openai_compatible_format_structure():
    """Test that OpenAI-compatible format has correct structure"""
    canonical = _get_canonical_tools()
    openai_format = _convert_to_openai_compatible_format(canonical)

    assert isinstance(openai_format, list)
    assert len(openai_format) == len(canonical)

    # Check first tool
    tool = openai_format[0]
    assert "type" in tool
    assert tool["type"] == "function"
    assert "function" in tool

    # Check function wrapper
    func = tool["function"]
    assert "name" in func
    assert "description" in func
    assert "parameters" in func


def test_openai_compatible_function_matches_canonical():
    """Test that function wrapper contains canonical data"""
    canonical = _get_canonical_tools()
    openai_format = _convert_to_openai_compatible_format(canonical)

    for canon_tool, formatted_tool in zip(canonical, openai_format):
        func = formatted_tool["function"]
        assert func["name"] == canon_tool["name"]
        assert func["description"] == canon_tool["description"]
        assert func["parameters"] == canon_tool["parameters"]


def test_get_agent_assistant_tools_groq():
    """Test the public Groq function"""
    tools = get_agent_assistant_tools_groq()

    assert isinstance(tools, list)
    assert len(tools) > 0
    assert tools[0]["type"] == "function"
    assert "detect_keywords" == tools[0]["function"]["name"]


# Format Consistency Tests


def test_both_formats_have_same_tool_count():
    """Test that both formats have the same number of tools"""
    anthropic = get_agent_assistant_tools_anthropic()
    groq = get_agent_assistant_tools_groq()

    assert len(anthropic) == len(groq)


def test_both_formats_have_same_tool_names():
    """Test that both formats have the same tool names"""
    anthropic = get_agent_assistant_tools_anthropic()
    groq = get_agent_assistant_tools_groq()

    anthropic_names = {tool["name"] for tool in anthropic}
    groq_names = {tool["function"]["name"] for tool in groq}

    assert anthropic_names == groq_names


def test_both_formats_have_same_parameters():
    """Test that parameters are identical across formats"""
    anthropic = get_agent_assistant_tools_anthropic()
    groq = get_agent_assistant_tools_groq()

    for a_tool, g_tool in zip(anthropic, groq):
        # Extract parameters from both formats
        anthropic_params = a_tool["input_schema"]
        groq_params = g_tool["function"]["parameters"]

        assert anthropic_params == groq_params


# System Prompt Tests


def test_system_prompt_not_empty():
    """Test that system prompt is not empty"""
    prompt = get_system_prompt()

    assert isinstance(prompt, str)
    assert len(prompt) > 0


def test_system_prompt_contains_key_sections():
    """Test that system prompt contains expected sections"""
    prompt = get_system_prompt()

    # Check for new structure sections
    assert "ROLE & CONTEXT" in prompt
    assert "INPUT FORMAT" in prompt
    assert "YOUR TASK" in prompt
    assert "EXECUTION CHECKLIST" in prompt

    # Check for all 6 tool names
    assert "detect_keywords" in prompt
    assert "summarize_conversation" in prompt
    assert "detect_intent" in prompt
    assert "detect_customer_emotions" in prompt
    assert "detect_sentiment" in prompt
    assert "recommend_actions" in prompt

    # Check for key content sections
    assert "KEYWORDS" in prompt
    assert "SUMMARY" in prompt
    assert "INTENT" in prompt
    assert "EMOTIONS" in prompt
    assert "SENTIMENT" in prompt
    assert "ACTIONS" in prompt


# Format Tool Results Tests


def test_format_empty_tool_calls():
    """Test formatting with no tool calls"""
    result = format_tool_results([])

    assert result == {
        "keywords": [],
        "conversation_summary": "",
        "intent": None,
        "emotions": [],
        "sentiment": None,
        "recommended_actions": []
    }


def test_format_valid_detect_keywords_call():
    """Test formatting with valid detect_keywords call"""
    tool_calls = [
        {
            "function": {
                "name": "detect_keywords",
                "arguments": '{"keywords": ["debt", "overdue"]}'
            }
        }
    ]

    result = format_tool_results(tool_calls)

    assert result["keywords"] == ["debt", "overdue"]
    assert result["conversation_summary"] == ""


def test_format_valid_summarize_conversation_call():
    """Test formatting with valid summarize_conversation call"""
    tool_calls = [
        {
            "function": {
                "name": "summarize_conversation",
                "arguments": '{"conversation_summary": "Customer is struggling with payments"}'
            }
        }
    ]

    result = format_tool_results(tool_calls)

    assert result["keywords"] == []
    assert result["conversation_summary"] == "Customer is struggling with payments"


def test_format_both_tools():
    """Test formatting with both detect_keywords and summarize_conversation"""
    tool_calls = [
        {
            "function": {
                "name": "detect_keywords",
                "arguments": '{"keywords": ["debt", "overdue"]}'
            }
        },
        {
            "function": {
                "name": "summarize_conversation",
                "arguments": '{"conversation_summary": "Customer is struggling with payments"}'
            }
        }
    ]

    result = format_tool_results(tool_calls)

    assert result["keywords"] == ["debt", "overdue"]
    assert result["conversation_summary"] == "Customer is struggling with payments"


def test_format_ignores_unknown_tools():
    """Test that unknown tools don't break the result structure"""
    tool_calls = [
        {
            "function": {
                "name": "unknown_tool",
                "arguments": '{"data": "something"}'
            }
        }
    ]

    result = format_tool_results(tool_calls)

    # Should return default structure even with unknown tools
    assert "keywords" in result
    assert "conversation_summary" in result
    assert "intent" in result
    assert "emotions" in result
    assert "sentiment" in result
    assert "recommended_actions" in result


def test_format_multiple_detect_keywords_calls():
    """Test formatting with multiple detect_keywords calls (takes last one)"""
    tool_calls = [
        {
            "function": {
                "name": "detect_keywords",
                "arguments": '{"keywords": ["debt"]}'
            }
        },
        {
            "function": {
                "name": "detect_keywords",
                "arguments": '{"keywords": ["fraud", "emergency"]}'
            }
        }
    ]

    result = format_tool_results(tool_calls)

    # Should have the last call's data
    assert result["keywords"] == ["fraud", "emergency"]


def test_format_multiple_summarize_calls():
    """Test formatting with multiple summarize_conversation calls (takes last one)"""
    tool_calls = [
        {
            "function": {
                "name": "summarize_conversation",
                "arguments": '{"conversation_summary": "First summary"}'
            }
        },
        {
            "function": {
                "name": "summarize_conversation",
                "arguments": '{"conversation_summary": "Second summary"}'
            }
        }
    ]

    result = format_tool_results(tool_calls)

    # Should have the last call's data
    assert result["conversation_summary"] == "Second summary"


# Tests for New Tools (Intent, Emotions, Sentiment, Actions)


def test_detect_intent_tool_exists():
    """Test that detect_intent tool is defined"""
    tools = _get_canonical_tools()
    tool_names = [tool["name"] for tool in tools]
    assert "detect_intent" in tool_names


def test_detect_customer_emotions_tool_exists():
    """Test that detect_customer_emotions tool is defined"""
    tools = _get_canonical_tools()
    tool_names = [tool["name"] for tool in tools]
    assert "detect_customer_emotions" in tool_names


def test_detect_sentiment_tool_exists():
    """Test that detect_sentiment tool is defined"""
    tools = _get_canonical_tools()
    tool_names = [tool["name"] for tool in tools]
    assert "detect_sentiment" in tool_names


def test_recommend_actions_tool_exists():
    """Test that recommend_actions tool is defined"""
    tools = _get_canonical_tools()
    tool_names = [tool["name"] for tool in tools]
    assert "recommend_actions" in tool_names


def test_format_detect_intent_call():
    """Test formatting with detect_intent tool call"""
    tool_calls = [
        {
            "function": {
                "name": "detect_intent",
                "arguments": '{"intent": "payment difficulty"}'
            }
        }
    ]

    result = format_tool_results(tool_calls)

    assert result["intent"] == "payment difficulty"
    assert result["keywords"] == []
    assert result["emotions"] == []


def test_format_detect_customer_emotions_call():
    """Test formatting with detect_customer_emotions tool call"""
    tool_calls = [
        {
            "function": {
                "name": "detect_customer_emotions",
                "arguments": '{"emotions": [{"detected_emotion": "anxious", "intensity": "high"}]}'
            }
        }
    ]

    result = format_tool_results(tool_calls)

    assert result["emotions"] == [{"detected_emotion": "anxious", "intensity": "high"}]
    assert result["keywords"] == []
    assert result["intent"] is None


def test_format_detect_sentiment_call():
    """Test formatting with detect_sentiment tool call"""
    tool_calls = [
        {
            "function": {
                "name": "detect_sentiment",
                "arguments": '{"urgency": 75, "anxiety": 60, "cooperation": 80}'
            }
        }
    ]

    result = format_tool_results(tool_calls)

    assert result["sentiment"] == {"urgency": 75, "anxiety": 60, "cooperation": 80}
    assert result["keywords"] == []


def test_format_recommend_actions_call():
    """Test formatting with recommend_actions tool call"""
    tool_calls = [
        {
            "function": {
                "name": "recommend_actions",
                "arguments": '{"actions": [{"action": "Waive late payment fee", "is_completed_by_agent": false}, {"action": "Defer payments for 3 months", "is_completed_by_agent": false}]}'
            }
        }
    ]

    result = format_tool_results(tool_calls)

    assert result["recommended_actions"] == [
        {"action": "Waive late payment fee", "is_completed_by_agent": False},
        {"action": "Defer payments for 3 months", "is_completed_by_agent": False}
    ]
    assert result["keywords"] == []


def test_format_all_six_tools():
    """Test formatting with all 6 tools called"""
    tool_calls = [
        {
            "function": {
                "name": "detect_keywords",
                "arguments": '{"keywords": [{"keyword": "debt", "confidence": 0.9, "category": "financial_distress"}]}'
            }
        },
        {
            "function": {
                "name": "summarize_conversation",
                "arguments": '{"conversation_summary": "Customer struggling with credit card payments due to job loss."}'
            }
        },
        {
            "function": {
                "name": "detect_intent",
                "arguments": '{"intent": "financial hardship"}'
            }
        },
        {
            "function": {
                "name": "detect_customer_emotions",
                "arguments": '{"emotions": [{"detected_emotion": "worried", "intensity": "high"}]}'
            }
        },
        {
            "function": {
                "name": "detect_sentiment",
                "arguments": '{"urgency": 70, "anxiety": 65, "cooperation": 85}'
            }
        },
        {
            "function": {
                "name": "recommend_actions",
                "arguments": '{"actions": [{"action": "Assess income and expenses", "is_completed_by_agent": false}, {"action": "Send financial counselling information", "is_completed_by_agent": false}]}'
            }
        }
    ]

    result = format_tool_results(tool_calls)

    # Verify all fields are populated
    assert result["keywords"] == [{"keyword": "debt", "confidence": 0.9, "category": "financial_distress"}]
    assert result["conversation_summary"] == "Customer struggling with credit card payments due to job loss."
    assert result["intent"] == "financial hardship"
    assert result["emotions"] == [{"detected_emotion": "worried", "intensity": "high"}]
    assert result["sentiment"] == {"urgency": 70, "anxiety": 65, "cooperation": 85}
    assert result["recommended_actions"] == [
        {"action": "Assess income and expenses", "is_completed_by_agent": False},
        {"action": "Send financial counselling information", "is_completed_by_agent": False}
    ]


def test_all_tools_have_name_and_description():
    """Test that all 6 tools have required fields"""
    tools = _get_canonical_tools()

    for tool in tools:
        assert "name" in tool, f"Tool missing name: {tool}"
        assert "description" in tool, f"Tool missing description: {tool['name']}"
        assert "parameters" in tool, f"Tool missing parameters: {tool['name']}"
        assert len(tool["description"]) > 0, f"Empty description for: {tool['name']}"


# Domain-Specific Tests


def test_canonical_tools_bank_domain():
    """Test that bank domain tools are generated correctly"""
    tools = _get_canonical_tools(domain="bank")

    assert len(tools) == 6
    tool_names = [tool["name"] for tool in tools]
    assert "detect_keywords" in tool_names
    assert "recommend_actions" in tool_names


def test_canonical_tools_public_domain():
    """Test that public domain tools are generated correctly"""
    tools = _get_canonical_tools(domain="public")

    assert len(tools) == 6
    tool_names = [tool["name"] for tool in tools]
    assert "detect_keywords" in tool_names
    assert "recommend_actions" in tool_names


def test_bank_domain_has_correct_keyword_categories():
    """Test that bank domain has expected keyword categories"""
    tools = _get_canonical_tools(domain="bank")
    detect_keywords = next(t for t in tools if t["name"] == "detect_keywords")

    keyword_item = detect_keywords["parameters"]["properties"]["keywords"]["items"]
    category_enum = keyword_item["properties"]["category"]["enum"]

    assert "financial_distress" in category_enum
    assert "crisis" in category_enum
    assert "action" in category_enum
    assert "life_event" in category_enum


def test_public_domain_has_correct_keyword_categories():
    """Test that public domain has expected keyword categories"""
    tools = _get_canonical_tools(domain="public")
    detect_keywords = next(t for t in tools if t["name"] == "detect_keywords")

    keyword_item = detect_keywords["parameters"]["properties"]["keywords"]["items"]
    category_enum = keyword_item["properties"]["category"]["enum"]

    assert "financial_distress" in category_enum
    assert "government_payment" in category_enum
    assert "support_request" in category_enum
    assert "life_event" in category_enum


def test_bank_domain_has_bank_specific_actions():
    """Test that bank domain has bank-specific actions"""
    from app.domains import get_domain_config
    
    tools = _get_canonical_tools(domain="bank")
    recommend_actions = next(t for t in tools if t["name"] == "recommend_actions")
    
    # Check that description contains bank-specific actions
    description = recommend_actions["description"]
    
    assert "Waive late payment fee" in description
    assert "Suggest a payment plan (view terms)" in description
    
    # Also verify via domain config
    bank_config = get_domain_config("bank")
    available_actions = bank_config.get_available_actions()
    assert "Waive late payment fee" in available_actions
    assert "Suggest a payment plan (view terms)" in available_actions


def test_public_domain_has_public_specific_actions():
    """Test that public domain has public sector-specific actions"""
    from app.domains import get_domain_config
    
    tools = _get_canonical_tools(domain="public")
    recommend_actions = next(t for t in tools if t["name"] == "recommend_actions")
    
    # Check that description contains public-specific actions
    description = recommend_actions["description"]
    
    assert "Set up payment plan with ATO" in description
    assert "Provide childcare subsidy information" in description
    assert "Defer childcare payments for 3 months" in description
    
    # Also verify via domain config
    public_config = get_domain_config("public")
    available_actions = public_config.get_available_actions()
    assert "Set up payment plan with ATO" in available_actions
    assert "Provide childcare subsidy information" in available_actions
    assert "Defer childcare payments for 3 months" in available_actions


def test_different_domains_have_different_actions():
    """Test that bank and public domains have different action lists"""
    from app.domains import get_domain_config
    
    bank_config = get_domain_config("bank")
    public_config = get_domain_config("public")
    
    bank_actions = set(bank_config.get_available_actions())
    public_actions = set(public_config.get_available_actions())
    
    # There should be some actions unique to each domain
    assert bank_actions != public_actions


def test_get_system_prompt_bank_domain():
    """Test that system prompt for bank domain contains bank-specific content"""
    prompt = get_system_prompt(domain="bank")

    assert isinstance(prompt, str)
    assert len(prompt) > 0
    assert "banking" in prompt.lower() or "bank" in prompt.lower()


def test_get_system_prompt_public_domain():
    """Test that system prompt for public domain contains public-specific content"""
    prompt = get_system_prompt(domain="public")

    assert isinstance(prompt, str)
    assert len(prompt) > 0
    assert "public" in prompt.lower() or "childcare" in prompt.lower() or "ATO" in prompt


def test_different_domains_have_different_prompts():
    """Test that bank and public domains have different system prompts"""
    bank_prompt = get_system_prompt(domain="bank")
    public_prompt = get_system_prompt(domain="public")

    assert bank_prompt != public_prompt


def test_anthropic_tools_respect_domain():
    """Test that Anthropic tools change based on domain"""
    from app.domains import get_domain_config
    
    bank_tools = get_agent_assistant_tools_anthropic(domain="bank")
    public_tools = get_agent_assistant_tools_anthropic(domain="public")

    # Both should have same structure
    assert len(bank_tools) == len(public_tools)

    # But actions should differ - check description contains different actions
    bank_actions = next(t for t in bank_tools if t["name"] == "recommend_actions")
    public_actions = next(t for t in public_tools if t["name"] == "recommend_actions")

    bank_description = bank_actions["description"]
    public_description = public_actions["description"]
    
    # Descriptions should be different (contain different action lists)
    assert bank_description != public_description
    
    # Verify via domain config
    bank_config = get_domain_config("bank")
    public_config = get_domain_config("public")
    assert set(bank_config.get_available_actions()) != set(public_config.get_available_actions())


def test_groq_tools_respect_domain():
    """Test that Groq tools change based on domain"""
    from app.domains import get_domain_config
    
    bank_tools = get_agent_assistant_tools_groq(domain="bank")
    public_tools = get_agent_assistant_tools_groq(domain="public")

    # Both should have same structure
    assert len(bank_tools) == len(public_tools)

    # But actions should differ - check description contains different actions
    bank_actions = next(t for t in bank_tools if t["function"]["name"] == "recommend_actions")
    public_actions = next(t for t in public_tools if t["function"]["name"] == "recommend_actions")

    bank_description = bank_actions["function"]["description"]
    public_description = public_actions["function"]["description"]
    
    # Descriptions should be different (contain different action lists)
    assert bank_description != public_description
    
    # Verify via domain config
    bank_config = get_domain_config("bank")
    public_config = get_domain_config("public")
    assert set(bank_config.get_available_actions()) != set(public_config.get_available_actions())


def test_openai_tools_respect_domain():
    """Test that OpenAI tools change based on domain"""
    from app.domains import get_domain_config
    
    bank_tools = get_agent_assistant_tools_openai(domain="bank")
    public_tools = get_agent_assistant_tools_openai(domain="public")

    # Both should have same structure
    assert len(bank_tools) == len(public_tools)

    # But actions should differ - check description contains different actions
    bank_actions = next(t for t in bank_tools if t["function"]["name"] == "recommend_actions")
    public_actions = next(t for t in public_tools if t["function"]["name"] == "recommend_actions")

    bank_description = bank_actions["function"]["description"]
    public_description = public_actions["function"]["description"]
    
    # Descriptions should be different (contain different action lists)
    assert bank_description != public_description
    
    # Verify via domain config
    bank_config = get_domain_config("bank")
    public_config = get_domain_config("public")
    assert set(bank_config.get_available_actions()) != set(public_config.get_available_actions())


def test_default_domain_is_bank():
    """Test that when no domain is specified, defaults to bank"""
    tools_default = _get_canonical_tools()
    tools_bank = _get_canonical_tools(domain="bank")

    # Should be identical
    assert tools_default == tools_bank
