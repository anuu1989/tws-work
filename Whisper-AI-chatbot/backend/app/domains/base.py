"""Base domain configuration for multi-domain LLM assistant."""

from abc import ABC, abstractmethod
from typing import List, Dict, Any


class DomainConfig(ABC):
    """Abstract base class for domain-specific LLM analysis configurations."""

    @property
    @abstractmethod
    def domain_name(self) -> str:
        pass

    @property
    @abstractmethod
    def domain_description(self) -> str:
        pass

    @abstractmethod
    def get_keyword_categories(self) -> List[str]:
        pass

    @abstractmethod
    def get_keyword_category_descriptions(self) -> Dict[str, str]:
        pass

    @abstractmethod
    def get_intent_examples(self) -> List[str]:
        pass

    @abstractmethod
    def get_available_actions(self) -> List[str]:
        pass

    @abstractmethod
    def get_intent_actions_map(self) -> Dict[str, List[str]]:
        pass

    @abstractmethod
    def get_system_prompt(self, previous_actions: List[Dict[str, Any]] = None) -> str:
        pass

    @abstractmethod
    def get_emotion_examples(self) -> List[str]:
        pass

    def get_summary_guidelines(self) -> str:
        """Default summarization guidelines. Override for domain-specific rules."""
        return """Write a 2-4 sentence factual summary (50-500 characters).

**Include:**
- Customer's main issue/request
- Key details mentioned (amounts, dates, accounts)
- Current status or next steps

**Avoid:**
- Speculation or interpretation
- Emotional commentary
- Unnecessary details"""