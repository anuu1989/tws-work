from fastapi import APIRouter, HTTPException
from typing import Dict, Any
from datetime import datetime
import logging
from app.models.chat import ChatRequest, ChatResponse
from app.services.conversation_service import conversation_service
from app.services.agent_assistant_service import ai_assistant_response

logger = logging.getLogger(__name__)

router = APIRouter()

@router.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    """
    Main chat endpoint for the AI call centre assistant.
    Accepts a conversation history and processes it with the specified model provider.
    """
    try:

        # Create or get conversation
        conversation_id = request.conversation_id
        if not conversation_service.conversation_exists(conversation_id):
            conversation_service.create_conversation_with_id(conversation_id)

        # Add all NEW messages from the current request to the conversation service
        for msg in request.conversation:
            conversation_service.add_message(
                conversation_id,
                role=msg.role,  # Store actual role: "customer" or "agent"
                content=msg.content
            )

        # Get the FULL conversation history including all previous messages
        full_conversation = conversation_service.get_messages_for_llm(conversation_id)

        logger.info(f"Processing conversation {conversation_id} with {len(full_conversation)} total messages (domain: {request.domain})")

        # Get previous recommended actions for this conversation
        previous_actions = conversation_service.get_recommended_actions(conversation_id)

        # Convert messages to the format expected by ai_assistant_response
        # Note: "role" refers to human participants (customer/agent), not LLM roles
        conversation_list = [
            {
                "role": msg["role"],
                "content": msg["content"]
            }
            for msg in full_conversation
        ]

        # Call the AI assistant service with single provider, domain, and previous actions
        assistant_results = await ai_assistant_response(
            conversation=conversation_list,
            model_providers=[request.model_provider],  # Convert single provider to list for service
            domain=request.domain,  # Pass domain for domain-specific analysis
            previous_actions=previous_actions if previous_actions else None  # Pass previous actions
        )

        # Get the response from the requested provider
        provider_response_key = f"{request.model_provider}_response"
        if provider_response_key not in assistant_results:
            # Log what we actually got back for debugging
            logger.error(f"Provider '{request.model_provider}' not found in results. Available keys: {list(assistant_results.keys())}")
            logger.error(f"This usually means the {request.model_provider} service failed. Check logs above for '{request.model_provider.capitalize()} error'")
            raise HTTPException(
                status_code=500,
                detail=f"LLM provider '{request.model_provider}' failed. Please check your API keys and configuration. Check backend logs for detailed error."
            )

        provider_data = assistant_results[provider_response_key]

        # Extract analysis data if present
        analysis = provider_data.get("analysis", {})
        keywords = analysis.get("keywords") if analysis else None
        conversation_summary = analysis.get("conversation_summary") if analysis else None
        intent = analysis.get("intent") if analysis else None
        emotions = analysis.get("emotions") if analysis else None
        sentiment = analysis.get("sentiment") if analysis else None
        recommended_actions = analysis.get("recommended_actions") if analysis else None

        # Store updated recommended actions back to conversation service
        if recommended_actions is not None:
            conversation_service.set_recommended_actions(conversation_id, recommended_actions)
            logger.info(f"Stored {len(recommended_actions)} recommended actions for conversation {conversation_id}")

        # Save assistant response to conversation history
        conversation_service.add_message(
            conversation_id,
            role="assistant",
            content=provider_data["response"]
        )

        # Return simplified response
        return ChatResponse(
            conversation_id=conversation_id,
            timestamp=datetime.now(),
            model=provider_data["model"],
            response=provider_data["response"],
            usage=provider_data["usage"],
            latency_ms=provider_data["latency_ms"],
            keywords=keywords,
            conversation_summary=conversation_summary,
            intent=intent,
            emotions=emotions,
            sentiment=sentiment,
            recommended_actions=recommended_actions
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error in chat endpoint: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/chat/history/{conversation_id}")
async def get_chat_history(conversation_id: str):
    """
    Get chat history for a specific conversation
    """
    try:
        messages = conversation_service.get_conversation(conversation_id)
        return {
            "conversation_id": conversation_id,
            "messages": messages,
            "message_count": len(messages)
        }
    except Exception as e:
        logger.error(f"Error retrieving chat history: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/chat/history/{conversation_id}")
async def clear_chat_history(conversation_id: str):
    """
    Clear chat history and recommended actions for a specific conversation
    """
    try:
        conversation_service.clear_conversation(conversation_id)
        conversation_service.clear_recommended_actions(conversation_id)
        return {
            "conversation_id": conversation_id,
            "status": "cleared"
        }
    except Exception as e:
        logger.error(f"Error clearing chat history: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

