import pytest
from unittest.mock import Mock, patch, MagicMock, AsyncMock
from app.services.llm_service import (
    AnthropicService,
    GroqService,
    OpenAIService,
    LLMServiceFactory,
)


# AnthropicService Tests


@patch('app.services.llm_service.Anthropic')
@patch('app.services.llm_service.settings')
def test_anthropic_service_init(mock_settings, mock_anthropic):
    """Test AnthropicService initialization"""
    mock_settings.ANTHROPIC_MODEL = "claude-3-5-sonnet-20241022"
    mock_settings.ANTHROPIC_API_KEY = "test-api-key"

    service = AnthropicService()

    mock_anthropic.assert_called_once_with(api_key="test-api-key")
    assert service.model_id == "claude-3-5-sonnet-20241022"


@patch('app.services.llm_service.Anthropic')
@patch('app.services.llm_service.settings')
def test_anthropic_service_init_failure(mock_settings, mock_anthropic):
    """Test AnthropicService initialization failure"""
    mock_settings.ANTHROPIC_MODEL = "claude-3-5-sonnet-20241022"
    mock_settings.ANTHROPIC_API_KEY = "test-api-key"
    mock_anthropic.side_effect = Exception("Connection failed")

    with pytest.raises(Exception, match="Connection failed"):
        AnthropicService()


@pytest.mark.asyncio
@patch('app.services.llm_service.Anthropic')
@patch('app.services.llm_service.settings')
async def test_anthropic_generate_response_without_tools(mock_settings, mock_anthropic):
    """Test Anthropic response generation without tools"""
    mock_settings.ANTHROPIC_MODEL = "claude-3-5-sonnet-20241022"
    mock_settings.ANTHROPIC_API_KEY = "test-api-key"

    mock_client = Mock()
    mock_anthropic.return_value = mock_client

    # Mock response content blocks
    mock_text_block = Mock()
    mock_text_block.type = "text"
    mock_text_block.text = "Hello, how can I help?"

    mock_response = Mock()
    mock_response.content = [mock_text_block]
    mock_response.model = "claude-3-5-sonnet-20241022"
    mock_response.stop_reason = "end_turn"
    mock_response.usage = Mock()
    mock_response.usage.input_tokens = 10
    mock_response.usage.output_tokens = 20

    mock_client.messages.create.return_value = mock_response

    service = AnthropicService()
    messages = [{"role": "user", "content": "Hello"}]

    response = await service.generate_response(messages)

    assert response["content"] == "Hello, how can I help?"
    assert response["model"] == "claude-3-5-sonnet-20241022"
    assert response["stop_reason"] == "end_turn"
    assert response["usage"]["input_tokens"] == 10
    assert response["usage"]["output_tokens"] == 20


@pytest.mark.asyncio
@patch('app.services.llm_service.Anthropic')
@patch('app.services.llm_service.settings')
async def test_anthropic_generate_response_with_tools(mock_settings, mock_anthropic):
    """Test Anthropic response generation with tools"""
    mock_settings.ANTHROPIC_MODEL = "claude-3-5-sonnet-20241022"
    mock_settings.ANTHROPIC_API_KEY = "test-api-key"

    mock_client = Mock()
    mock_anthropic.return_value = mock_client

    # Mock response content blocks with text and tool use
    mock_text_block = Mock()
    mock_text_block.type = "text"
    mock_text_block.text = "Let me help with that."

    mock_tool_block = Mock()
    mock_tool_block.type = "tool_use"
    mock_tool_block.id = "toolu_123"
    mock_tool_block.name = "test_tool"
    mock_tool_block.input = {"arg": "value"}

    mock_response = Mock()
    mock_response.content = [mock_text_block, mock_tool_block]
    mock_response.model = "claude-3-5-sonnet-20241022"
    mock_response.stop_reason = "tool_use"
    mock_response.usage = Mock()
    mock_response.usage.input_tokens = 10
    mock_response.usage.output_tokens = 20

    mock_client.messages.create.return_value = mock_response

    service = AnthropicService()
    messages = [{"role": "user", "content": "Hello"}]
    tools = [{"name": "test_tool", "description": "A test tool", "input_schema": {}}]

    response = await service.generate_response(messages, tools)

    assert response["content"] == "Let me help with that."
    assert len(response["tool_uses"]) == 1
    assert response["tool_uses"][0]["name"] == "test_tool"
    assert response["tool_uses"][0]["id"] == "toolu_123"


@pytest.mark.asyncio
@patch('app.services.llm_service.Anthropic')
@patch('app.services.llm_service.settings')
async def test_anthropic_generate_response_error(mock_settings, mock_anthropic):
    """Test Anthropic error handling"""
    mock_settings.ANTHROPIC_MODEL = "claude-3-5-sonnet-20241022"
    mock_settings.ANTHROPIC_API_KEY = "test-api-key"

    mock_client = Mock()
    mock_anthropic.return_value = mock_client
    mock_client.messages.create.side_effect = Exception("API Error")

    service = AnthropicService()
    messages = [{"role": "user", "content": "Hello"}]

    with pytest.raises(Exception, match="Anthropic API error"):
        await service.generate_response(messages)


@patch('app.services.llm_service.Anthropic')
@patch('app.services.llm_service.settings')
def test_anthropic_get_model_name(mock_settings, mock_anthropic):
    """Test getting Anthropic model name"""
    mock_settings.ANTHROPIC_MODEL = "claude-3-5-sonnet-20241022"
    mock_settings.ANTHROPIC_API_KEY = "test-api-key"

    service = AnthropicService()

    assert service.get_model_name() == "anthropic/claude-3-5-sonnet-20241022"


# GroqService Tests


@patch('app.services.llm_service.Groq')
@patch('app.services.llm_service.settings')
def test_groq_service_init(mock_settings, mock_groq):
    """Test GroqService initialization"""
    mock_settings.GROQ_MODEL = "llama-3.3-70b-versatile"
    mock_settings.GROQ_API_KEY = "test-api-key"

    service = GroqService()

    mock_groq.assert_called_once_with(api_key="test-api-key")
    assert service.model_id == "llama-3.3-70b-versatile"


@patch('app.services.llm_service.Groq')
@patch('app.services.llm_service.settings')
def test_groq_service_init_failure(mock_settings, mock_groq):
    """Test GroqService initialization failure"""
    mock_settings.GROQ_MODEL = "llama-3.3-70b-versatile"
    mock_settings.GROQ_API_KEY = "test-api-key"
    mock_groq.side_effect = Exception("Authentication failed")

    with pytest.raises(Exception, match="Authentication failed"):
        GroqService()


@pytest.mark.asyncio
@patch('app.services.llm_service.Groq')
@patch('app.services.llm_service.settings')
async def test_groq_generate_response_without_tools(mock_settings, mock_groq):
    """Test Groq response generation without tools"""
    mock_settings.GROQ_MODEL = "llama-3.3-70b-versatile"
    mock_settings.GROQ_API_KEY = "test-api-key"

    mock_client = Mock()
    mock_groq.return_value = mock_client

    mock_response = Mock()
    mock_response.choices = [Mock()]
    mock_response.choices[0].message = Mock()
    mock_response.choices[0].message.content = "Hello, how can I help?"
    mock_response.choices[0].message.tool_calls = None
    mock_response.choices[0].finish_reason = "stop"
    mock_response.usage = Mock()
    mock_response.usage.prompt_tokens = 10
    mock_response.usage.completion_tokens = 20
    mock_response.usage.total_tokens = 30

    mock_client.chat.completions.create.return_value = mock_response

    service = GroqService()
    messages = [{"role": "user", "content": "Hello"}]

    response = await service.generate_response(messages)

    assert response["content"] == "Hello, how can I help?"
    assert response["model"] == "llama-3.3-70b-versatile"
    assert response["stop_reason"] == "stop"
    assert response["usage"]["total_tokens"] == 30
    assert response["tool_calls"] is None


@pytest.mark.asyncio
@patch('app.services.llm_service.Groq')
@patch('app.services.llm_service.settings')
async def test_groq_generate_response_with_tools(mock_settings, mock_groq):
    """Test Groq response generation with tools"""
    mock_settings.GROQ_MODEL = "llama-3.3-70b-versatile"
    mock_settings.GROQ_API_KEY = "test-api-key"

    mock_client = Mock()
    mock_groq.return_value = mock_client

    mock_tool_call = Mock()
    mock_tool_call.id = "call_123"
    mock_tool_call.type = "function"
    mock_tool_call.function = Mock()
    mock_tool_call.function.name = "test_tool"
    mock_tool_call.function.arguments = '{"arg": "value"}'

    mock_response = Mock()
    mock_response.choices = [Mock()]
    mock_response.choices[0].message = Mock()
    mock_response.choices[0].message.content = ""
    mock_response.choices[0].message.tool_calls = [mock_tool_call]
    mock_response.choices[0].finish_reason = "tool_calls"
    mock_response.usage = Mock()
    mock_response.usage.prompt_tokens = 10
    mock_response.usage.completion_tokens = 20
    mock_response.usage.total_tokens = 30

    mock_client.chat.completions.create.return_value = mock_response

    service = GroqService()
    messages = [{"role": "user", "content": "Hello"}]
    tools = [{"type": "function", "function": {"name": "test_tool"}}]

    response = await service.generate_response(messages, tools)

    assert response["tool_calls"] is not None
    assert len(response["tool_calls"]) == 1
    assert response["tool_calls"][0]["function"]["name"] == "test_tool"


@pytest.mark.asyncio
@patch('app.services.llm_service.Groq')
@patch('app.services.llm_service.settings')
async def test_groq_generate_response_error(mock_settings, mock_groq):
    """Test Groq error handling"""
    mock_settings.GROQ_MODEL = "llama-3.3-70b-versatile"
    mock_settings.GROQ_API_KEY = "test-api-key"

    mock_client = Mock()
    mock_groq.return_value = mock_client
    mock_client.chat.completions.create.side_effect = Exception("API Error")

    service = GroqService()
    messages = [{"role": "user", "content": "Hello"}]

    with pytest.raises(Exception, match="Groq API error"):
        await service.generate_response(messages)


@patch('app.services.llm_service.Groq')
@patch('app.services.llm_service.settings')
def test_groq_get_model_name(mock_settings, mock_groq):
    """Test getting Groq model name"""
    mock_settings.GROQ_MODEL = "llama-3.3-70b-versatile"
    mock_settings.GROQ_API_KEY = "test-api-key"

    service = GroqService()

    assert service.get_model_name() == "groq/llama-3.3-70b-versatile"


# LLMServiceFactory Tests


@patch('app.services.llm_service.AnthropicService')
def test_factory_create_anthropic_service(mock_anthropic):
    """Test factory creates AnthropicService"""
    mock_anthropic.return_value = Mock()

    service = LLMServiceFactory.create_anthropic_service()

    mock_anthropic.assert_called_once()


@patch('app.services.llm_service.GroqService')
def test_factory_create_groq_service(mock_groq):
    """Test factory creates GroqService"""
    mock_groq.return_value = Mock()

    service = LLMServiceFactory.create_groq_service()

    mock_groq.assert_called_once()


# OpenAIService Tests


@patch('app.services.llm_service.OpenAI')
@patch('app.services.llm_service.settings')
def test_openai_service_init(mock_settings, mock_openai):
    """Test OpenAIService initialization"""
    mock_settings.OPENAI_MODEL = "gpt-4o"
    mock_settings.OPENAI_API_KEY = "test-api-key"

    service = OpenAIService()

    mock_openai.assert_called_once_with(api_key="test-api-key")
    assert service.model_id == "gpt-4o"


@patch('app.services.llm_service.OpenAI')
@patch('app.services.llm_service.settings')
def test_openai_service_init_failure(mock_settings, mock_openai):
    """Test OpenAIService initialization failure"""
    mock_settings.OPENAI_MODEL = "gpt-4o"
    mock_settings.OPENAI_API_KEY = "test-api-key"
    mock_openai.side_effect = Exception("Authentication failed")

    with pytest.raises(Exception, match="Authentication failed"):
        OpenAIService()


@pytest.mark.asyncio
@patch('app.services.llm_service.OpenAI')
@patch('app.services.llm_service.settings')
async def test_openai_generate_response_without_tools(mock_settings, mock_openai):
    """Test OpenAI response generation without tools"""
    mock_settings.OPENAI_MODEL = "gpt-4o"
    mock_settings.OPENAI_API_KEY = "test-api-key"

    mock_client = Mock()
    mock_openai.return_value = mock_client

    mock_response = Mock()
    mock_response.choices = [Mock()]
    mock_response.choices[0].message = Mock()
    mock_response.choices[0].message.content = "Hello, how can I help?"
    mock_response.choices[0].message.tool_calls = None
    mock_response.choices[0].finish_reason = "stop"
    mock_response.usage = Mock()
    mock_response.usage.prompt_tokens = 10
    mock_response.usage.completion_tokens = 20
    mock_response.usage.total_tokens = 30

    mock_client.chat.completions.create.return_value = mock_response

    service = OpenAIService()
    messages = [{"role": "user", "content": "Hello"}]

    response = await service.generate_response(messages)

    assert response["content"] == "Hello, how can I help?"
    assert response["model"] == "gpt-4o"
    assert response["stop_reason"] == "stop"
    assert response["usage"]["total_tokens"] == 30
    assert response["tool_calls"] is None


@pytest.mark.asyncio
@patch('app.services.llm_service.OpenAI')
@patch('app.services.llm_service.settings')
async def test_openai_generate_response_with_tools(mock_settings, mock_openai):
    """Test OpenAI response generation with tools"""
    mock_settings.OPENAI_MODEL = "gpt-4o"
    mock_settings.OPENAI_API_KEY = "test-api-key"

    mock_client = Mock()
    mock_openai.return_value = mock_client

    mock_tool_call = Mock()
    mock_tool_call.id = "call_123"
    mock_tool_call.type = "function"
    mock_tool_call.function = Mock()
    mock_tool_call.function.name = "test_tool"
    mock_tool_call.function.arguments = '{"arg": "value"}'

    mock_response = Mock()
    mock_response.choices = [Mock()]
    mock_response.choices[0].message = Mock()
    mock_response.choices[0].message.content = ""
    mock_response.choices[0].message.tool_calls = [mock_tool_call]
    mock_response.choices[0].finish_reason = "tool_calls"
    mock_response.usage = Mock()
    mock_response.usage.prompt_tokens = 10
    mock_response.usage.completion_tokens = 20
    mock_response.usage.total_tokens = 30

    mock_client.chat.completions.create.return_value = mock_response

    service = OpenAIService()
    messages = [{"role": "user", "content": "Hello"}]
    tools = [{"type": "function", "function": {"name": "test_tool"}}]

    response = await service.generate_response(messages, tools)

    assert response["tool_calls"] is not None
    assert len(response["tool_calls"]) == 1
    assert response["tool_calls"][0]["function"]["name"] == "test_tool"


@pytest.mark.asyncio
@patch('app.services.llm_service.OpenAI')
@patch('app.services.llm_service.settings')
async def test_openai_generate_response_error(mock_settings, mock_openai):
    """Test OpenAI error handling"""
    mock_settings.OPENAI_MODEL = "gpt-4o"
    mock_settings.OPENAI_API_KEY = "test-api-key"

    mock_client = Mock()
    mock_openai.return_value = mock_client
    mock_client.chat.completions.create.side_effect = Exception("API Error")

    service = OpenAIService()
    messages = [{"role": "user", "content": "Hello"}]

    with pytest.raises(Exception, match="OpenAI API error"):
        await service.generate_response(messages)


@patch('app.services.llm_service.OpenAI')
@patch('app.services.llm_service.settings')
def test_openai_get_model_name(mock_settings, mock_openai):
    """Test getting OpenAI model name"""
    mock_settings.OPENAI_MODEL = "gpt-4o"
    mock_settings.OPENAI_API_KEY = "test-api-key"

    service = OpenAIService()

    assert service.get_model_name() == "openai/gpt-4o"


@patch('app.services.llm_service.OpenAIService')
def test_factory_create_openai_service(mock_openai):
    """Test factory creates OpenAIService"""
    mock_openai.return_value = Mock()

    service = LLMServiceFactory.create_openai_service()

    mock_openai.assert_called_once()

# Tests for tool_choice and temperature configuration


@pytest.mark.asyncio
@patch('app.services.llm_service.Anthropic')
@patch('app.services.llm_service.settings')
async def test_anthropic_tool_choice_set_when_tools_provided(mock_settings, mock_anthropic):
    """Test that Anthropic sets tool_choice when tools are provided"""
    mock_settings.ANTHROPIC_MODEL = "claude-3-5-sonnet-20241022"
    mock_settings.ANTHROPIC_API_KEY = "test-api-key"

    mock_client = Mock()
    mock_anthropic.return_value = mock_client

    # Mock response
    mock_text_block = Mock()
    mock_text_block.type = "text"
    mock_text_block.text = "Response"

    mock_response = Mock()
    mock_response.content = [mock_text_block]
    mock_response.model = "claude-3-5-sonnet-20241022"
    mock_response.stop_reason = "end_turn"
    mock_response.usage = Mock()
    mock_response.usage.input_tokens = 10
    mock_response.usage.output_tokens = 20

    mock_client.messages.create.return_value = mock_response

    service = AnthropicService()
    messages = [{"role": "user", "content": "Hello"}]
    tools = [{"name": "test_tool", "description": "Test", "input_schema": {}}]

    await service.generate_response(messages, tools)

    # Verify tool_choice was set
    call_args = mock_client.messages.create.call_args
    assert call_args[1]["tool_choice"] == {"type": "any"}


@pytest.mark.asyncio
@patch('app.services.llm_service.Anthropic')
@patch('app.services.llm_service.settings')
async def test_anthropic_temperature_is_zero(mock_settings, mock_anthropic):
    """Test that Anthropic uses temperature 0.0 for consistent output"""
    mock_settings.ANTHROPIC_MODEL = "claude-3-5-sonnet-20241022"
    mock_settings.ANTHROPIC_API_KEY = "test-api-key"

    mock_client = Mock()
    mock_anthropic.return_value = mock_client

    # Mock response
    mock_text_block = Mock()
    mock_text_block.type = "text"
    mock_text_block.text = "Response"

    mock_response = Mock()
    mock_response.content = [mock_text_block]
    mock_response.model = "claude-3-5-sonnet-20241022"
    mock_response.stop_reason = "end_turn"
    mock_response.usage = Mock()
    mock_response.usage.input_tokens = 10
    mock_response.usage.output_tokens = 20

    mock_client.messages.create.return_value = mock_response

    service = AnthropicService()
    messages = [{"role": "user", "content": "Hello"}]

    await service.generate_response(messages)

    # Verify temperature is 0.0
    call_args = mock_client.messages.create.call_args
    assert call_args[1]["temperature"] == 0.0


@pytest.mark.asyncio
@patch('app.services.llm_service.Groq')
@patch('app.services.llm_service.settings')
async def test_groq_temperature_is_zero(mock_settings, mock_groq):
    """Test that Groq uses temperature 0.0 for consistent output"""
    mock_settings.GROQ_MODEL = "llama-3.3-70b-versatile"
    mock_settings.GROQ_API_KEY = "test-api-key"

    mock_client = Mock()
    mock_groq.return_value = mock_client

    mock_response = Mock()
    mock_response.choices = [Mock()]
    mock_response.choices[0].message = Mock()
    mock_response.choices[0].message.content = "Response"
    mock_response.choices[0].message.tool_calls = None
    mock_response.choices[0].finish_reason = "stop"
    mock_response.usage = Mock()
    mock_response.usage.prompt_tokens = 10
    mock_response.usage.completion_tokens = 20
    mock_response.usage.total_tokens = 30

    mock_client.chat.completions.create.return_value = mock_response

    service = GroqService()
    messages = [{"role": "user", "content": "Hello"}]

    await service.generate_response(messages)

    # Verify temperature is 0.0
    call_args = mock_client.chat.completions.create.call_args
    assert call_args[1]["temperature"] == 0.0


@pytest.mark.asyncio
@patch('app.services.llm_service.OpenAI')
@patch('app.services.llm_service.settings')
async def test_openai_temperature_is_zero(mock_settings, mock_openai):
    """Test that OpenAI uses temperature 0.0 for consistent output"""
    mock_settings.OPENAI_MODEL = "gpt-4o"
    mock_settings.OPENAI_API_KEY = "test-api-key"

    mock_client = Mock()
    mock_openai.return_value = mock_client

    mock_response = Mock()
    mock_response.choices = [Mock()]
    mock_response.choices[0].message = Mock()
    mock_response.choices[0].message.content = "Response"
    mock_response.choices[0].message.tool_calls = None
    mock_response.choices[0].finish_reason = "stop"
    mock_response.usage = Mock()
    mock_response.usage.prompt_tokens = 10
    mock_response.usage.completion_tokens = 20
    mock_response.usage.total_tokens = 30

    mock_client.chat.completions.create.return_value = mock_response

    service = OpenAIService()
    messages = [{"role": "user", "content": "Hello"}]

    await service.generate_response(messages)

    # Verify temperature is 0.0
    call_args = mock_client.chat.completions.create.call_args
    assert call_args[1]["temperature"] == 0.0


@pytest.mark.asyncio
@patch('app.services.llm_service.Groq')
@patch('app.services.llm_service.settings')
async def test_groq_tool_choice_required_when_tools_provided(mock_settings, mock_groq):
    """Test that Groq sets tool_choice to 'required' when tools are provided"""
    mock_settings.GROQ_MODEL = "llama-3.3-70b-versatile"
    mock_settings.GROQ_API_KEY = "test-api-key"

    mock_client = Mock()
    mock_groq.return_value = mock_client

    mock_response = Mock()
    mock_response.choices = [Mock()]
    mock_response.choices[0].message = Mock()
    mock_response.choices[0].message.content = "Response"
    mock_response.choices[0].message.tool_calls = None
    mock_response.choices[0].finish_reason = "stop"
    mock_response.usage = Mock()
    mock_response.usage.prompt_tokens = 10
    mock_response.usage.completion_tokens = 20
    mock_response.usage.total_tokens = 30

    mock_client.chat.completions.create.return_value = mock_response

    service = GroqService()
    messages = [{"role": "user", "content": "Hello"}]
    tools = [{"type": "function", "function": {"name": "test_tool"}}]

    await service.generate_response(messages, tools)

    # Verify tool_choice is "required"
    call_args = mock_client.chat.completions.create.call_args
    assert call_args[1]["tool_choice"] == "required"


@pytest.mark.asyncio
@patch('app.services.llm_service.OpenAI')
@patch('app.services.llm_service.settings')
async def test_openai_tool_choice_required_when_tools_provided(mock_settings, mock_openai):
    """Test that OpenAI sets tool_choice to 'required' when tools are provided"""
    mock_settings.OPENAI_MODEL = "gpt-4o"
    mock_settings.OPENAI_API_KEY = "test-api-key"

    mock_client = Mock()
    mock_openai.return_value = mock_client

    mock_response = Mock()
    mock_response.choices = [Mock()]
    mock_response.choices[0].message = Mock()
    mock_response.choices[0].message.content = "Response"
    mock_response.choices[0].message.tool_calls = None
    mock_response.choices[0].finish_reason = "stop"
    mock_response.usage = Mock()
    mock_response.usage.prompt_tokens = 10
    mock_response.usage.completion_tokens = 20
    mock_response.usage.total_tokens = 30

    mock_client.chat.completions.create.return_value = mock_response

    service = OpenAIService()
    messages = [{"role": "user", "content": "Hello"}]
    tools = [{"type": "function", "function": {"name": "test_tool"}}]

    await service.generate_response(messages, tools)

    # Verify tool_choice is "required"
    call_args = mock_client.chat.completions.create.call_args
    assert call_args[1]["tool_choice"] == "required"
