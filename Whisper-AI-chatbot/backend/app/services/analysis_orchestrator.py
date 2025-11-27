"""
Analysis Orchestrator Service

Handles the orchestration of transcription analysis:
1. Adds new message to conversation history
2. Calls LLM service for analysis
3. Returns structured analysis results

This service is used by WebSocket manager for automatic background analysis
after transcriptions are delivered to the frontend.
"""

import logging
from typing import Dict, Any, Optional
from app.services.conversation_service import conversation_service
from app.services.agent_assistant_service import ai_assistant_response

logger = logging.getLogger(__name__)


async def process_transcription_analysis(
    conversation_id: str,
    speaker: str,
    text: str,
    model_provider: str = "groq",
    chunk_size: int = 4,
    domain: str = "bank"
) -> Dict[str, Any]:
    """
    Process transcription and generate LLM analysis using chunk-based processing.

    This function:
    - Creates/updates conversation history
    - Calls the LLM service for analysis on the most recent chunk (keywords, emotions, intent, etc.)
    - Returns structured analysis results

    Args:
        conversation_id: Unique conversation identifier (conference_id)
        speaker: Speaker role ("customer" or "agent")
        text: Transcribed text to analyze
        model_provider: LLM provider to use ("anthropic", "groq", or "openai")
        chunk_size: Number of messages to analyze in each chunk (default: 4)
                   Set to 0 or None to analyze entire conversation
        domain: Domain name ("bank", "public", etc.). Defaults to "bank".

    Returns:
        Dictionary containing analysis results with keys:
        - model: Model name used
        - keywords: List of extracted keywords with confidence scores
        - emotions: List of detected emotions with intensity levels
        - sentiment: Sentiment metrics (urgency, anxiety, cooperation)
        - intent: Detected intent
        - conversation_summary: Summary of conversation
        - recommended_actions: List of recommended actions
        - latency_ms: Analysis processing time in milliseconds

    Raises:
        Does not raise exceptions - returns empty analysis on error to avoid
        disrupting the transcription flow
    """
    try:
        logger.info(f"Starting analysis for conversation {conversation_id}, speaker: {speaker}, domain: {domain}")
        logger.debug(f"Message text: {text[:100]}...")  # Log first 100 chars

        # 1. Create or get conversation
        if not conversation_service.conversation_exists(conversation_id):
            conversation_service.create_conversation_with_id(conversation_id)
            logger.info(f"Created new conversation: {conversation_id}")
        else:
            logger.debug(f"Using existing conversation: {conversation_id}")

        # 2. Add new message to conversation history
        conversation_service.add_message(
            conversation_id,
            role=speaker,
            content=text
        )
        logger.info(f"Added {speaker} message to conversation {conversation_id}")

        # 3. Get conversation history for LLM context
        full_conversation = conversation_service.get_messages_for_llm(conversation_id)
        logger.info(f"Retrieved {len(full_conversation)} messages from conversation history")

        # 4. Apply chunk-based processing: only analyze recent messages
        if chunk_size and chunk_size > 0:
            # Filter to only get customer and agent messages (exclude assistant responses)
            conversation_messages = [
                msg for msg in full_conversation
                if msg["role"] in ["customer", "agent"]
            ]

            # Get the last N messages for chunk processing
            if len(conversation_messages) > chunk_size:
                conversation_chunk = conversation_messages[-chunk_size:]
                logger.info(f"Using chunk-based processing: analyzing last {chunk_size} messages "
                           f"out of {len(conversation_messages)} total messages")
            else:
                conversation_chunk = conversation_messages
                logger.info(f"Analyzing all {len(conversation_messages)} messages (less than chunk size)")
        else:
            # Use full conversation if chunk_size is 0 or None
            conversation_chunk = full_conversation
            logger.info(f"Using full conversation analysis (chunk_size disabled)")

        # 5. Convert to format expected by LLM service
        conversation_list = [
            {
                "role": msg["role"],
                "content": msg["content"]
            }
            for msg in conversation_chunk
        ]

        logger.info(f"Calling LLM service ({model_provider}) with {len(conversation_list)} messages")

        # 6. Call LLM service for analysis with domain context
        assistant_results = await ai_assistant_response(
            conversation=conversation_list,
            model_providers=[model_provider],
            domain=domain
        )

        # 7. Extract results for the requested provider
        provider_response_key = f"{model_provider}_response"
        if provider_response_key not in assistant_results:
            logger.error(f"Provider '{model_provider}' not found in LLM results. Available: {list(assistant_results.keys())}")
            raise ValueError(f"LLM provider '{model_provider}' failed to return results")

        provider_data = assistant_results[provider_response_key]
        logger.debug(f"Received response from {model_provider}: model={provider_data.get('model')}")

        # 8. Extract analysis data from the response
        analysis = provider_data.get("analysis", {})

        keywords = analysis.get("keywords", [])
        emotions = analysis.get("emotions", [])
        sentiment = analysis.get("sentiment")
        intent = analysis.get("intent")
        summary = analysis.get("conversation_summary")
        actions = analysis.get("recommended_actions", [])

        logger.info(f"Analysis completed: {len(keywords)} keywords, {len(emotions)} emotions, "
                   f"sentiment={sentiment is not None}, intent={intent is not None}, "
                   f"summary={summary is not None}, {len(actions)} recommended actions")

        # 9. Save assistant response to conversation history
        # This maintains the full conversation flow including the LLM's internal reasoning
        conversation_service.add_message(
            conversation_id,
            role="assistant",
            content=provider_data["response"]
        )
        logger.debug("Saved assistant response to conversation history")

        # 10. Return structured analysis for WebSocket transmission
        result = {
            "model": provider_data["model"],
            "keywords": keywords,
            "emotions": emotions,
            "sentiment": sentiment,
            "intent": intent,
            "conversation_summary": summary,
            "recommended_actions": actions,
            "latency_ms": provider_data.get("latency_ms", 0)
        }

        logger.info(f"Successfully completed analysis for conversation {conversation_id}")
        return result

    except Exception as e:
        logger.error(f"Error processing transcription analysis: {e}", exc_info=True)
        logger.warning(f"Returning empty analysis for conversation {conversation_id}")

        # Return empty analysis rather than crashing
        # This ensures transcription flow continues even if analysis fails
        return {
            "model": model_provider,
            "keywords": [],
            "emotions": [],
            "sentiment": None,
            "intent": None,
            "conversation_summary": None,
            "recommended_actions": [],
            "latency_ms": 0
        }