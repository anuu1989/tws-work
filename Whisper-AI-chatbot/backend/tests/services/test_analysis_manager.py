"""
Unit tests for AnalysisManager service.
"""

import pytest
from unittest.mock import Mock, patch, AsyncMock
from app.services.analysis_manager import AnalysisManager


def test_analysis_manager_initialization():
    """Test AnalysisManager initialization"""
    manager = AnalysisManager()
    
    assert manager.llm_model_provider == "groq"
    assert manager.domain == "bank"
    assert manager.send_analysis_callback is None


def test_analysis_manager_initialization_with_params():
    """Test AnalysisManager initialization with custom parameters"""
    callback = Mock()
    manager = AnalysisManager(
        llm_model_provider="anthropic",
        domain="public",
        send_analysis_callback=callback
    )
    
    assert manager.llm_model_provider == "anthropic"
    assert manager.domain == "public"
    assert manager.send_analysis_callback == callback


def test_set_domain():
    """Test setting domain"""
    manager = AnalysisManager()
    manager.set_domain("public")
    
    assert manager.domain == "public"


def test_set_llm_provider():
    """Test setting LLM provider"""
    manager = AnalysisManager()
    manager.set_llm_provider("anthropic")
    
    assert manager.llm_model_provider == "anthropic"


@patch("app.services.analysis_manager.settings")
@patch("app.services.analysis_manager._get_analysis_orchestrator")
@pytest.mark.asyncio
async def test_process_llm_analysis_success(mock_get_orchestrator, mock_settings):
    """Test successful LLM analysis processing"""
    mock_settings.LLM_ANALYSIS_CHUNK_SIZE = 4
    
    mock_process = AsyncMock(return_value={
        "keywords": [{"keyword": "test", "confidence": 0.9}],
        "emotions": [{"detected_emotion": "happy", "intensity": "medium"}],
        "sentiment": {"overall": "positive"},
        "intent": "test_intent",
        "conversation_summary": "Test conversation"
    })
    mock_get_orchestrator.return_value = mock_process
    
    callback = AsyncMock()
    manager = AnalysisManager(
        llm_model_provider="groq",
        domain="bank",
        send_analysis_callback=callback
    )
    
    await manager.process_llm_analysis(
        conversation_id="test_conv",
        speaker="customer",
        text="Hello, I need help",
        channel="agent_channel"
    )
    
    mock_process.assert_called_once_with(
        conversation_id="test_conv",
        speaker="customer",
        text="Hello, I need help",
        model_provider="groq",
        chunk_size=4,
        domain="bank"
    )
    
    callback.assert_called_once()
    call_args = callback.call_args
    assert call_args[0][0] == "agent_channel"
    assert call_args[0][2] == "test_conv"


@patch("app.services.analysis_manager.settings")
@patch("app.services.analysis_manager._get_analysis_orchestrator")
@pytest.mark.asyncio
async def test_process_llm_analysis_empty_results(mock_get_orchestrator, mock_settings):
    """Test LLM analysis with empty results"""
    mock_settings.LLM_ANALYSIS_CHUNK_SIZE = 4
    
    mock_process = AsyncMock(return_value={
        "keywords": [],
        "emotions": []
    })
    mock_get_orchestrator.return_value = mock_process
    
    callback = AsyncMock()
    manager = AnalysisManager(send_analysis_callback=callback)
    
    await manager.process_llm_analysis(
        conversation_id="test_conv",
        speaker="customer",
        text="Hello",
        channel="agent_channel"
    )
    
    callback.assert_called_once()


@patch("app.services.analysis_manager.settings")
@patch("app.services.analysis_manager._get_analysis_orchestrator")
@pytest.mark.asyncio
async def test_process_llm_analysis_no_callback(mock_get_orchestrator, mock_settings):
    """Test LLM analysis without callback"""
    mock_settings.LLM_ANALYSIS_CHUNK_SIZE = 4
    
    mock_process = AsyncMock(return_value={
        "keywords": [{"keyword": "test"}],
        "emotions": []
    })
    mock_get_orchestrator.return_value = mock_process
    
    manager = AnalysisManager(send_analysis_callback=None)
    
    await manager.process_llm_analysis(
        conversation_id="test_conv",
        speaker="customer",
        text="Hello",
        channel="agent_channel"
    )
    
    mock_process.assert_called_once()


@patch("app.services.analysis_manager.settings")
@patch("app.services.analysis_manager._get_analysis_orchestrator")
@pytest.mark.asyncio
async def test_process_llm_analysis_error(mock_get_orchestrator, mock_settings):
    """Test LLM analysis error handling"""
    mock_settings.LLM_ANALYSIS_CHUNK_SIZE = 4
    
    mock_process = AsyncMock(side_effect=Exception("Analysis failed"))
    mock_get_orchestrator.return_value = mock_process
    
    callback = AsyncMock()
    manager = AnalysisManager(send_analysis_callback=callback)
    
    await manager.process_llm_analysis(
        conversation_id="test_conv",
        speaker="customer",
        text="Hello",
        channel="agent_channel"
    )
    
    callback.assert_not_called()

