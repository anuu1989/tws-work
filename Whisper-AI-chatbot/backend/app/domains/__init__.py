"""Domain registry and factory for multi-domain LLM configurations."""

import logging
from typing import Dict, Type
from app.domains.base import DomainConfig
from app.domains.bank_domain import BankDomainConfig
from app.domains.public_domain import PublicDomainConfig

logger = logging.getLogger(__name__)

_DOMAIN_REGISTRY: Dict[str, Type[DomainConfig]] = {
    "bank": BankDomainConfig,
    "public": PublicDomainConfig,
}

_domain_instances: Dict[str, DomainConfig] = {}


def get_domain_config(domain_name: str = "bank") -> DomainConfig:
    """Get domain configuration by name. Returns singleton instance."""
    domain_name = domain_name.lower().strip()

    if domain_name not in _DOMAIN_REGISTRY:
        available = ", ".join(_DOMAIN_REGISTRY.keys())
        logger.error(f"Unknown domain: {domain_name}. Available: {available}")
        raise ValueError(f"Unknown domain '{domain_name}'. Available: {available}")

    if domain_name not in _domain_instances:
        _domain_instances[domain_name] = _DOMAIN_REGISTRY[domain_name]()
        logger.info(f"Initialized domain config: {domain_name}")

    return _domain_instances[domain_name]


def get_available_domains() -> list[str]:
    """Return list of registered domain names."""
    return list(_DOMAIN_REGISTRY.keys())


def register_domain(domain_name: str, config_class: Type[DomainConfig]) -> None:
    """Register a new domain configuration dynamically."""
    domain_name = domain_name.lower().strip()

    if domain_name in _DOMAIN_REGISTRY:
        logger.warning(f"Overwriting existing domain: {domain_name}")

    _DOMAIN_REGISTRY[domain_name] = config_class

    if domain_name in _domain_instances:
        del _domain_instances[domain_name]

    logger.info(f"Registered domain: {domain_name}")


__all__ = [
    "DomainConfig",
    "BankDomainConfig",
    "PublicDomainConfig",
    "get_domain_config",
    "get_available_domains",
    "register_domain",
]