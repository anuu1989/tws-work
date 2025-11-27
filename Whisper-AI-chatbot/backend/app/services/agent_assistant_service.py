from typing import List, Dict, Any
import time
import json
import logging
from app.services.llm_service import LLMServiceFactory
from app.domains import get_domain_config
from app.core.config import settings

logger = logging.getLogger(__name__)

def _get_canonical_tools(domain: str = "bank") -> List[Dict[str, Any]]:
    """Get LLM tool definitions for the specified domain in canonical format."""
    domain_config = get_domain_config(domain)
    keyword_categories = domain_config.get_keyword_categories()
    available_actions = domain_config.get_available_actions()

    return [
        {
            "name": "detect_keywords",
            "description": "Extract UI-friendly keywords (8 words maximum) that will be displayed as tags in the agent interface. Extract only significant nouns or adjectives - NO verb phrases or sentences. Focus on: financial distress indicators, crisis/risk keywords, action-related terms, and life events.",
            "parameters": {
                "type": "object",
                "properties": {
                    "keywords": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "keyword": {
                                    "type": "string",
                                    "description": "A single, UI-friendly keyword (1-2 words max). Use nouns or adjectives only. GOOD: 'debt', 'fraud', 'unemployment', 'late payment'. BAD: 'didn't receive', 'can't pay', 'struggling with'."
                                },
                                "confidence": {
                                    "type": "number",
                                    "minimum": 0,
                                    "maximum": 1,
                                    "description": "Confidence score from 0 to 1 indicating relevance. Use 0.8+ for explicit mentions, 0.5-0.8 for implied topics, below 0.5 for weak signals."
                                },
                                "category": {
                                    "type": "string",
                                    "enum": keyword_categories,
                                    "description": f"Category from: {', '.join(keyword_categories)}"
                                }
                            },
                            "required": ["keyword", "confidence", "category"]
                        },
                        "description": "List of at most 8 UI-friendly keywords with confidence scores and categories. Quality over quantity - only include clearly relevant terms."
                    }
                },
                "required": ["keywords"]
            }
        },
        {
            "name": "summarize_conversation",
            "description": "Generate a concise, factual summary (2-4 sentences) of the key points from this conversation. Focus on the customer's situation, main concerns, and any commitments or next steps discussed.",
            "parameters": {
                "type": "object",
                "properties": {
                    "conversation_summary": {
                        "type": "string",
                        "minLength": 20,
                        "maxLength": 300,
                        "description": "A clear, factual summary in 2-4 sentences. Include: customer's main issue, relevant details mentioned, and current status/next steps. Avoid speculation or interpretation."
                    }
                },
                "required": ["conversation_summary"]
            }
        },
        {
            "name": "detect_intent",
            "description": "Identify the PRIMARY intent category of this conversation. Choose the single most relevant intent. Return 'unknown' if intent is unclear.",
            "parameters": {
                "type": "object",
                "properties": {
                    "intent": {
                        "type": "string",
                        "maxLength": 50,
                        "description": "Primary intent category (1-4 words). Be specific but concise. Return 'unknown' if intent is unclear."
                    }
                },
                "required": ["intent"]
            }
        },
        {
            "name": "detect_customer_emotions",
            "description": "Identify at most 3 dominant emotions the customer is displaying. Consider language patterns, word choice, and context to assess emotional state and intensity.",
            "parameters": {
                "type": "object",
                "properties": {
                    "emotions": {
                        "type": "array",
                        "maxItems": 3,
                        "items": {
                            "type": "object",
                            "properties": {
                                "detected_emotion": {
                                    "type": "string",
                                    "description": f"Single-word emotion label. Common emotions: {', '.join(domain_config.get_emotion_examples())}"
                                },
                                "intensity": {
                                    "type": "string",
                                    "enum": ["very low", "low", "medium", "high", "very high", "critical"],
                                    "description": "Intensity level: very low (barely noticeable), low (mild), medium (moderate), high (strong), very high (intense), critical (extreme distress/crisis)"
                                }
                            },
                            "required": ["detected_emotion", "intensity"]
                        },
                        "description": "List of 1-3 most prominent emotions. Focus on quality over quantity - only include clearly detectable emotions."
                    }
                },
                "required": ["emotions"]
            }
        },
        {
            "name": "recommend_actions",
            "description": f'Select relevant actions. Actions from this list: {", ".join(available_actions)}. Return empty array if no relevant actions.',
            "parameters": {
                "type": "object",
                "properties": {
                    "actions": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "action": {
                                    "type": "string",
                                    "description": f"Action string. Prefer using exact matches from the available actions list: {', '.join(available_actions[:5])}... (and others). If an exact match exists, use it."
                                },
                                "is_completed_by_agent": {
                                    "type": "boolean",
                                    "description": "true if agent explicitly mentioned this action. false if relevant but not mentioned. Default: false."
                                }
                            },
                            "required": ["action", "is_completed_by_agent"]
                        },
                        "maxItems": 10,
                        "description": "At most 10 relevant actions. Return empty array if no relevant actions."
                    }
                },
                "required": ["actions"]
            }
        },
        {
            "name": "detect_sentiment",
            "description": "Analyze conversation sentiment across three dimensions on a 0-100 scale. Consider the overall tone, not just individual moments.",
            "parameters": {
                "type": "object",
                "properties": {
                    "urgency": {
                        "type": "number",
                        "minimum": 0,
                        "maximum": 100,
                        "description": "Urgency score (0-100): 0-20=no rush, 21-40=moderate timeline, 41-60=timely attention needed, 61-80=urgent, 81-100=critical/immediate crisis"
                    },
                    "anxiety": {
                        "type": "number",
                        "minimum": 0,
                        "maximum": 100,
                        "description": "Anxiety score (0-100): 0-20=calm/relaxed, 21-40=slightly concerned, 41-60=moderately worried, 61-80=highly anxious, 81-100=extremely distressed"
                    },
                    "cooperation": {
                        "type": "number",
                        "minimum": 0,
                        "maximum": 100,
                        "description": "Cooperation score (0-100): 0-20=hostile/resistant, 21-40=reluctant, 41-60=neutral, 61-80=cooperative, 81-100=highly engaged and collaborative"
                    }
                },
                "required": ["urgency", "anxiety", "cooperation"]
            }
        }
    ]


def _convert_to_anthropic_format(tools: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Convert tools to Anthropic format (uses 'input_schema' instead of 'parameters')."""
    return [
        {
            "name": tool["name"],
            "description": tool["description"],
            "input_schema": tool["parameters"]
        }
        for tool in tools
    ]


def _convert_to_openai_compatible_format(tools: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Convert tools to OpenAI-compatible format (used by both OpenAI and Groq)."""
    return [
        {
            "type": "function",
            "function": {
                "name": tool["name"],
                "description": tool["description"],
                "parameters": tool["parameters"]
            }
        }
        for tool in tools
    ]


def get_system_prompt(domain: str = "bank", previous_actions: List[Dict[str, Any]] = None) -> str:
    """Get system prompt for the specified domain with optional previous actions."""
    domain_config = get_domain_config(domain)
    return domain_config.get_system_prompt(previous_actions=previous_actions)


def get_agent_assistant_tools_anthropic(domain: str = "bank") -> List[Dict[str, Any]]:
    """Get tools in Anthropic format for the specified domain."""
    return _convert_to_anthropic_format(_get_canonical_tools(domain))


def get_agent_assistant_tools_groq(domain: str = "bank") -> List[Dict[str, Any]]:
    """Get tools in Groq format for the specified domain."""
    return _convert_to_openai_compatible_format(_get_canonical_tools(domain))


def get_agent_assistant_tools_openai(domain: str = "bank") -> List[Dict[str, Any]]:
    """Get tools in OpenAI format for the specified domain."""
    return _convert_to_openai_compatible_format(_get_canonical_tools(domain))


def filter_valid_actions(actions: List[Dict[str, Any]], available_actions: List[str]) -> List[Dict[str, Any]]:
    """
    Filter out actions that are not in the available_actions enum list.

    Args:
        actions: List of action objects with "action" and "is_completed_by_agent" fields
        available_actions: List of valid action strings

    Returns:
        Filtered list containing only actions that exist in available_actions
    """
    if not actions:
        return []

    filtered_actions = []
    invalid_actions = []

    for action_obj in actions:
        # Validate structure
        if not isinstance(action_obj, dict):
            logger.warning(f"Skipping non-dict action: {action_obj}")
            continue

        action_str = action_obj.get("action")

        # Validate it's a string
        if not isinstance(action_str, str):
            logger.warning(f"Skipping action with non-string 'action' field: {action_obj}")
            continue

        # Check if action is in the enum list
        if action_str in available_actions:
            filtered_actions.append(action_obj)
        else:
            invalid_actions.append(action_str)

    # Log filtering results if any actions were removed
    if invalid_actions:
        logger.warning("=" * 60)
        logger.warning("FILTERED OUT INVALID ACTIONS")
        logger.warning("=" * 60)
        logger.warning(f"Total invalid actions removed: {len(invalid_actions)}")
        for idx, invalid_action in enumerate(invalid_actions, 1):
            logger.warning(f"  {idx}. {invalid_action}")
        logger.warning(f"Valid actions retained: {len(filtered_actions)}")
        logger.warning("=" * 60)

    return filtered_actions


def format_tool_results(tool_calls: List[Dict[str, Any]], domain: str = "bank") -> Dict[str, Any]:
    """
    Format tool call results into a structured response for the agent.

    Handles multiple tool types:
    - detect_keywords: Extracts keywords with confidence and category
    - summarize_conversation: Generates conversation summary
    - detect_intent: Identifies primary intent
    - detect_customer_emotions: Analyzes customer emotions
    - detect_sentiment: Analyzes sentiment metrics (urgency, anxiety, cooperation)
    - recommend_actions: Suggests agent actions

    Args:
        tool_calls: List of tool call results from the LLM
        domain: Domain name to get available actions for filtering

    Returns:
        Formatted results dictionary
    """
    result = {
        "keywords": [],
        "conversation_summary": "",
        "intent": None,
        "emotions": [],
        "sentiment": None,
        "recommended_actions": []
    }

    if not tool_calls:
        return result

    # Get domain config for action filtering
    domain_config = get_domain_config(domain)
    available_actions = domain_config.get_available_actions()

    # Track which tools were called
    tools_called = []

    for tool_call in tool_calls:
        function_name = tool_call.get("function", {}).get("name")
        tools_called.append(function_name)

        if function_name == "detect_keywords":
            args = json.loads(tool_call["function"]["arguments"])
            # Keywords now come as objects with keyword, confidence, category
            result["keywords"] = args.get("keywords", [])

        elif function_name == "summarize_conversation":
            args = json.loads(tool_call["function"]["arguments"])
            result["conversation_summary"] = args.get("conversation_summary", "")

        elif function_name == "detect_intent":
            args = json.loads(tool_call["function"]["arguments"])
            result["intent"] = args.get("intent")

        elif function_name == "detect_customer_emotions":
            args = json.loads(tool_call["function"]["arguments"])
            result["emotions"] = args.get("emotions", [])

        elif function_name == "detect_sentiment":
            try:
                args = json.loads(tool_call["function"]["arguments"])
                logger.info(f"Sentiment tool called with args: {args}")
                result["sentiment"] = {
                    "urgency": args.get("urgency", 0),
                    "anxiety": args.get("anxiety", 0),
                    "cooperation": args.get("cooperation", 0)
                }
                logger.info(f"Sentiment parsed successfully: {result['sentiment']}")
            except Exception as e:
                logger.error(f"Error parsing sentiment: {e}", exc_info=True)

        elif function_name == "recommend_actions":
            # LLM returns actions in format: [{"action": "...", "is_completed_by_agent": false}, ...]
            args = json.loads(tool_call["function"]["arguments"])
            actions = args.get("actions", [])

            # Enhanced logging (before filtering)
            logger.info("═" * 60)
            logger.info("RECOMMEND_ACTIONS TOOL RESULTS (RAW)")
            logger.info("═" * 60)
            logger.info(f"Total actions recommended by LLM: {len(actions)}")

            if actions:
                for idx, action in enumerate(actions, 1):
                    action_text = action.get("action", "N/A") if isinstance(action, dict) else "Invalid format"
                    is_completed = action.get("is_completed_by_agent", False) if isinstance(action, dict) else False
                    status = "✓ COMPLETED" if is_completed else "○ PENDING"
                    logger.info(f"  {idx}. [{status}] {action_text}")
            else:
                logger.warning("  ⚠️  LLM returned EMPTY action list")
                # Log conversation context for debugging
                logger.warning(f"  Intent detected: {result.get('intent', 'unknown')}")
                logger.warning(f"  Keywords: {[kw.get('keyword') if isinstance(kw, dict) else kw for kw in result.get('keywords', [])]}")

            logger.info("═" * 60)

            # Filter actions to only include valid ones from the enum list
            filtered_actions = filter_valid_actions(actions, available_actions)

            # Log filtered results
            logger.info("RECOMMEND_ACTIONS TOOL RESULTS (AFTER FILTERING)")
            logger.info("═" * 60)
            logger.info(f"Valid actions after filtering: {len(filtered_actions)}")
            if filtered_actions:
                for idx, action in enumerate(filtered_actions, 1):
                    action_text = action.get("action", "N/A")
                    is_completed = action.get("is_completed_by_agent", False)
                    status = "✓ COMPLETED" if is_completed else "○ PENDING"
                    logger.info(f"  {idx}. [{status}] {action_text}")
            logger.info("═" * 60)

            result["recommended_actions"] = filtered_actions

    # Log which tools were called
    logger.info(f"Tools called by LLM: {', '.join(tools_called)}")

    # If sentiment wasn't called, infer basic sentiment from keywords and emotions
    if result["sentiment"] is None and (result["keywords"] or result["emotions"]):
        logger.warning("LLM did not call detect_sentiment tool - inferring sentiment from context")

        # Simple heuristic based on keywords and emotions
        urgency = 50  # default moderate
        anxiety = 50  # default moderate
        cooperation = 50  # default cooperative

        # Check for crisis keywords to increase urgency
        crisis_keywords = ["foreclosure", "emergency", "urgent", "immediately", "crisis"]
        for kw in result["keywords"]:
            if isinstance(kw, dict) and kw.get("keyword", "").lower() in crisis_keywords:
                urgency = max(urgency, 80)
                break

        # Check emotions for anxiety indicators
        anxiety_emotions = ["worried", "anxious", "stressed", "desperate", "panicked"]
        for emotion in result["emotions"]:
            if emotion.get("detected_emotion", "").lower() in anxiety_emotions:
                intensity = emotion.get("intensity", "medium")
                if intensity in ["high", "very high", "critical"]:
                    anxiety = max(anxiety, 75)
                else:
                    anxiety = max(anxiety, 60)
                break

        result["sentiment"] = {
            "urgency": urgency,
            "anxiety": anxiety,
            "cooperation": cooperation
        }
        logger.info(f"Inferred sentiment: urgency={urgency}, anxiety={anxiety}, cooperation={cooperation}")

    return result


async def ai_assistant_response(
    conversation: List[Dict[str, str]],
    model_providers: List[str],
    domain: str = "bank",
    previous_actions: List[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Process conversation through AI assistant to extract insights and analysis using specified LLM providers.

    Currently handles keyword detection and conversation summarization. Can be extended to support
    additional agent assistant tasks in the future.

    Args:
        conversation: List of conversation messages with format [{"content": str, "role": str}, ...]
            - role can be "customer" or "agent" (referring to human call center agent, not LLM)
            - The LLM acts as an observer/analyzer, not a conversation participant
        model_providers: List of LLM provider names (e.g., ["anthropic", "groq", "openai"])
        domain: Domain name ("bank", "public", etc.). Defaults to "bank".

    Returns:
        Dictionary containing responses from each requested provider with analysis:
        {
            "anthropic_response": {
                "model": str,
                "response": str,
                "analysis": {"keywords": List[str], "conversation_summary": str},
                "usage": Dict,
                "latency_ms": float
            },
            "groq_response": {...},
            "openai_response": {...}
        }
    """

    logger.info(f"Processing AI assistant response for domain: {domain}")

    # Convert conversation to LLM message format
    # Note: "role" here refers to human participants (customer/agent), not LLM roles
    messages = []
    for item in conversation:
        role = item.get("role", "customer")
        content = item.get("content", "")
        messages.append({
            "role": "user",  # All messages are presented as "user" to the LLM
            "content": f"[{role}]: {content}"
        })
    # Get system prompt for the specified domain with previous actions
    system_prompt = get_system_prompt(domain, previous_actions=previous_actions)

    response_data = {}

    # Call Anthropic if requested
    if "anthropic" in model_providers:
        try:
            anthropic_service = LLMServiceFactory.create_anthropic_service()
            anthropic_tools = get_agent_assistant_tools_anthropic(domain)
            start_time = time.time()
            anthropic_result = await anthropic_service.generate_response(
                messages=messages,
                tools=anthropic_tools,
                system=system_prompt
            )
            latency = (time.time() - start_time) * 1000

            # Parse tool calls if any
            analysis = None
            tool_uses = anthropic_result.get("tool_uses", [])

            if tool_uses:
                # Format tool results from Anthropic API
                formatted_tools = [
                    {
                        "function": {
                            "name": tu.get("name"),
                            "arguments": json.dumps(tu.get("input", {}))
                        }
                    }
                    for tu in tool_uses
                ]
                analysis_dict = format_tool_results(formatted_tools, domain)
                analysis = analysis_dict

            response_data["anthropic_response"] = {
                "model": anthropic_service.get_model_name(),
                "response": anthropic_result.get("content", ""),
                "analysis": analysis,
                "usage": anthropic_result.get("usage", {}),
                "latency_ms": latency
            }
        except Exception as e:
            logger.error(f"Anthropic error in analysis (domain={domain}): {str(e)}", exc_info=True)

    # Call Groq if requested
    if "groq" in model_providers:
        try:
            groq_service = LLMServiceFactory.create_groq_service()
            groq_tools = get_agent_assistant_tools_groq(domain)
            start_time = time.time()
            logger.info(f"Message to be sent to LLM: {messages}")
            logger.info(f"domain:{domain}")
            # logger.info(f"used tools: \n{groq_tools}")
            groq_result = await groq_service.generate_response(
                messages=messages,
                tools=groq_tools,
                system=system_prompt
            )
            latency = (time.time() - start_time) * 1000

            # Parse tool calls if any
            analysis = None
            if groq_result.get("tool_calls"):
                analysis_dict = format_tool_results(groq_result["tool_calls"], domain)
                analysis = analysis_dict

            response_data["groq_response"] = {
                "model": groq_service.get_model_name(),
                "response": groq_result.get("content", ""),
                "analysis": analysis,
                "usage": groq_result.get("usage", {}),
                "latency_ms": latency
            }
            logger.info(f"Groq analysis result: \n{analysis}")
        except Exception as e:
            logger.error(f"Groq error in analysis (domain={domain}): {str(e)}", exc_info=True)
            logger.error(f"Groq API Key present: {bool(settings.GROQ_API_KEY)}")
            logger.error(f"Groq Model: {settings.GROQ_MODEL}")

    # Call OpenAI if requested
    if "openai" in model_providers:
        try:
            openai_service = LLMServiceFactory.create_openai_service()
            openai_tools = get_agent_assistant_tools_openai(domain)
            start_time = time.time()
            openai_result = await openai_service.generate_response(
                messages=messages,
                tools=openai_tools,
                system=system_prompt
            )
            latency = (time.time() - start_time) * 1000

            # Parse tool calls if any
            analysis = None
            if openai_result.get("tool_calls"):
                analysis_dict = format_tool_results(openai_result["tool_calls"], domain)
                analysis = analysis_dict

            response_data["openai_response"] = {
                "model": openai_service.get_model_name(),
                "response": openai_result.get("content", ""),
                "analysis": analysis,
                "usage": openai_result.get("usage", {}),
                "latency_ms": latency
            }
        except Exception as e:
            logger.error(f"OpenAI error in analysis (domain={domain}): {str(e)}", exc_info=True)

    return response_data