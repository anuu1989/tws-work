import logging
import time
from typing import Callable

from app.core.config import settings

logger = logging.getLogger(__name__)


def _get_analysis_orchestrator():
    from app.services.analysis_orchestrator import process_transcription_analysis
    return process_transcription_analysis


class AnalysisManager:    
    def __init__(
        self,
        llm_model_provider: str = "groq",
        domain: str = "bank",
        send_analysis_callback: Callable = None
    ):
        self.llm_model_provider = llm_model_provider
        self.domain = domain
        self.send_analysis_callback = send_analysis_callback
    
    async def process_llm_analysis(self, conversation_id: str, speaker: str, text: str, channel: str):
        try:
            start_time = time.time()
            logger.info(f"Starting LLM analysis ({self.llm_model_provider}) for conversation {conversation_id}")
            
            process_transcription_analysis = _get_analysis_orchestrator()

            analysis_result = await process_transcription_analysis(
                conversation_id=conversation_id,
                speaker=speaker,
                text=text,
                model_provider=self.llm_model_provider,
                chunk_size=settings.LLM_ANALYSIS_CHUNK_SIZE,
                domain=self.domain
            )

            latency_ms = int((time.time() - start_time) * 1000)
            logger.info(f"🤖 Analysis: {len(analysis_result.get('keywords', []))} keywords, {len(analysis_result.get('emotions', []))} emotions ({latency_ms}ms)")

            if not analysis_result.get('keywords') and not analysis_result.get('emotions'):
                logger.warning(f"LLM analysis returned empty results")

            if self.send_analysis_callback:
                await self.send_analysis_callback(channel, analysis_result, conversation_id)

        except Exception as e:
            logger.error(f"Error in background LLM analysis for {conversation_id}: {e}", exc_info=True)
    
    def set_domain(self, domain: str):
        self.domain = domain
    
    def set_llm_provider(self, provider: str):
        self.llm_model_provider = provider

