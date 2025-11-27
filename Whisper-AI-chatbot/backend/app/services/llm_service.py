from abc import ABC, abstractmethod
from typing import List, Dict, Optional, Any
import logging
import json
from anthropic import Anthropic
from groq import Groq
from openai import OpenAI
from app.core.config import settings

logger = logging.getLogger(__name__)


class LLMService(ABC):
    """Abstract base class for LLM services"""

    @abstractmethod
    async def generate_response(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None,
        system: Optional[str] = None
    ) -> Dict[str, Any]:
        """Generate a response from the LLM"""
        pass

    @abstractmethod
    def get_model_name(self) -> str:
        """Return the model name"""
        pass


class AnthropicService(LLMService):
    """Anthropic service for Claude models"""

    def __init__(self) -> None:
        self.model_id = settings.ANTHROPIC_MODEL
        try:
            self.client = Anthropic(api_key=settings.ANTHROPIC_API_KEY)
        except Exception as e:
            logger.error(f"Failed to initialize Anthropic client: {str(e)}")
            raise

    async def generate_response(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None,
        system: Optional[str] = None
    ) -> Dict[str, Any]:
        """Generate response using Anthropic Claude API"""

        try:
            # Prepare API parameters
            api_params = {
                "model": self.model_id,
                "messages": messages,
                "max_tokens": 2000,
                "temperature": 0.0
            }

            # Add system prompt if provided (Anthropic's proper way)
            if system:
                api_params["system"] = system

            # Add tools if provided
            if tools:
                api_params["tools"] = tools
                # Force the model to use tools (similar to OpenAI/Groq's tool_choice: "required")
                # Anthropic uses {"type": "any"} to force at least one tool call
                api_params["tool_choice"] = {"type": "any"}

                # Debug logging - show what we're sending to Anthropic
                logger.info(f"Anthropic API Call - Model: {self.model_id}")
                logger.info(f"Anthropic API Call - Number of tools: {len(tools)}")
                logger.debug(f"Anthropic API Call - Tools structure: {json.dumps(tools[:1], indent=2)}")  # Log first tool

            # Call the Anthropic API
            response = self.client.messages.create(**api_params)

            # Extract text content and tool uses
            text_content = ""
            tool_uses = []

            for block in response.content:
                if block.type == "text":
                    text_content += block.text
                elif block.type == "tool_use":
                    tool_uses.append({
                        "id": block.id,
                        "name": block.name,
                        "input": block.input
                    })

            return {
                "content": text_content,
                "model": response.model,
                "usage": {
                    "input_tokens": response.usage.input_tokens,
                    "output_tokens": response.usage.output_tokens
                },
                "stop_reason": response.stop_reason,
                "tool_uses": tool_uses,
                "raw_response": response
            }
        except Exception as e:
            raise Exception(f"Anthropic API error: {str(e)}")

    def get_model_name(self) -> str:
        return f"anthropic/{self.model_id}"


class GroqService(LLMService):
    """Groq service for Llama models"""

    def __init__(self) -> None:
        self.model_id = settings.GROQ_MODEL
        try:
            self.client = Groq(api_key=settings.GROQ_API_KEY)
        except Exception as e:
            logger.error(f"Failed to initialize Groq client: {str(e)}")
            raise

    async def generate_response(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None,
        system: Optional[str] = None
    ) -> Dict[str, Any]:
        """Generate response using Groq Llama model"""

        try:
            # Groq uses OpenAI format: prepend system message to messages array
            groq_messages = messages.copy()
            if system:
                groq_messages = [{"role": "system", "content": system}] + groq_messages

            # Prepare kwargs
            kwargs = {
                "model": self.model_id,
                "messages": groq_messages,
                "temperature": 0.0,  # Deterministic output for consistent structured data
                "max_tokens": 2000
            }

            # Add tools if provided and force tool usage
            if tools:
                kwargs["tools"] = tools
                # Force the model to call the tool instead of generating conversational text
                kwargs["tool_choice"] = "required"

                # Debug logging - show what we're sending to Groq
                logger.info(f"Groq API Call - Model: {self.model_id}")
                logger.info(f"Groq API Call - Number of tools: {len(tools)}")
                logger.debug(f"Groq API Call - Tools structure: {json.dumps(tools[:1], indent=2)}")  # Log first tool

            # Create chat completion
            response = self.client.chat.completions.create(**kwargs)

            # Extract response content
            message = response.choices[0].message
            content = message.content or ""

            # Check for tool calls
            tool_calls = None
            if hasattr(message, 'tool_calls') and message.tool_calls:
                tool_calls = [
                    {
                        "id": tc.id,
                        "type": tc.type,
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments
                        }
                    }
                    for tc in message.tool_calls
                ]

            return {
                "content": content,
                "model": self.model_id,
                "usage": {
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens
                },
                "stop_reason": response.choices[0].finish_reason,
                "tool_calls": tool_calls,
                "raw_response": response
            }
        except Exception as e:
            raise Exception(f"Groq API error: {str(e)}")

    def get_model_name(self) -> str:
        return f"groq/{self.model_id}"


class OpenAIService(LLMService):
    """OpenAI service for GPT models"""

    def __init__(self) -> None:
        self.model_id = settings.OPENAI_MODEL
        try:
            self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
        except Exception as e:
            logger.error(f"Failed to initialize OpenAI client: {str(e)}")
            raise

    async def generate_response(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None,
        system: Optional[str] = None
    ) -> Dict[str, Any]:
        """Generate response using OpenAI GPT model"""

        try:
            # OpenAI uses the same format as Groq: prepend system message to messages array
            openai_messages = messages.copy()
            if system:
                openai_messages = [{"role": "system", "content": system}] + openai_messages

            # Prepare kwargs
            kwargs = {
                "model": self.model_id,
                "messages": openai_messages,
                "temperature": 0.0,  # Deterministic output for consistent structured data
                "max_tokens": 2000
            }

            # Add tools if provided and force tool usage
            if tools:
                kwargs["tools"] = tools
                # Force the model to call the tool instead of generating conversational text
                kwargs["tool_choice"] = "required"

                # Debug logging - show what we're sending to OpenAI
                logger.info(f"OpenAI API Call - Model: {self.model_id}")
                logger.info(f"OpenAI API Call - Number of tools: {len(tools)}")
                logger.debug(f"OpenAI API Call - Tools structure: {json.dumps(tools[:1], indent=2)}")  # Log first tool

            # Create chat completion
            response = self.client.chat.completions.create(**kwargs)

            # Extract response content
            message = response.choices[0].message
            content = message.content or ""

            # Check for tool calls
            tool_calls = None
            if hasattr(message, 'tool_calls') and message.tool_calls:
                tool_calls = [
                    {
                        "id": tc.id,
                        "type": tc.type,
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments
                        }
                    }
                    for tc in message.tool_calls
                ]

            return {
                "content": content,
                "model": self.model_id,
                "usage": {
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens
                },
                "stop_reason": response.choices[0].finish_reason,
                "tool_calls": tool_calls,
                "raw_response": response
            }
        except Exception as e:
            raise Exception(f"OpenAI API error: {str(e)}")

    def get_model_name(self) -> str:
        return f"openai/{self.model_id}"


class LLMServiceFactory:
    """Factory to create LLM service instances"""

    @staticmethod
    def create_anthropic_service() -> AnthropicService:
        return AnthropicService()

    @staticmethod
    def create_groq_service() -> GroqService:
        return GroqService()

    @staticmethod
    def create_openai_service() -> OpenAIService:
        return OpenAIService()