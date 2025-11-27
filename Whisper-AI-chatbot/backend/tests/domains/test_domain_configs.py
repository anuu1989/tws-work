"""
Tests for domain configuration system.

Tests the domain registry, factory, and individual domain configurations.
"""

import pytest
from app.domains import (
    get_domain_config,
    get_available_domains,
    BankDomainConfig,
    PublicDomainConfig
)


# Domain Registry Tests


def test_get_available_domains():
    """Test that we can get list of available domains"""
    domains = get_available_domains()

    assert isinstance(domains, list)
    assert "bank" in domains
    assert "public" in domains


def test_get_domain_config_bank():
    """Test retrieving bank domain configuration"""
    config = get_domain_config("bank")

    assert config is not None
    assert isinstance(config, BankDomainConfig)
    assert config.domain_name == "bank"


def test_get_domain_config_public():
    """Test retrieving public domain configuration"""
    config = get_domain_config("public")

    assert config is not None
    assert isinstance(config, PublicDomainConfig)
    assert config.domain_name == "public"


def test_get_domain_config_default_is_bank():
    """Test that default domain is bank"""
    config = get_domain_config()

    assert config.domain_name == "bank"


def test_get_domain_config_invalid_domain():
    """Test that invalid domain raises ValueError"""
    with pytest.raises(ValueError) as exc_info:
        get_domain_config("invalid_domain")

    assert "Unknown domain" in str(exc_info.value)
    assert "invalid_domain" in str(exc_info.value)


def test_get_domain_config_singleton():
    """Test that domain configs are singletons"""
    config1 = get_domain_config("bank")
    config2 = get_domain_config("bank")

    assert config1 is config2  # Same instance


# Bank Domain Tests


def test_bank_domain_has_required_methods():
    """Test that bank domain implements all required methods"""
    config = BankDomainConfig()

    assert hasattr(config, "domain_name")
    assert hasattr(config, "domain_description")
    assert hasattr(config, "get_keyword_categories")
    assert hasattr(config, "get_keyword_category_descriptions")
    assert hasattr(config, "get_intent_examples")
    assert hasattr(config, "get_available_actions")
    assert hasattr(config, "get_intent_actions_map")
    assert hasattr(config, "get_system_prompt")
    assert hasattr(config, "get_emotion_examples")


def test_bank_domain_keyword_categories():
    """Test bank domain keyword categories"""
    config = BankDomainConfig()
    categories = config.get_keyword_categories()

    assert isinstance(categories, list)
    assert "financial_distress" in categories
    assert "crisis" in categories
    assert "action" in categories
    assert "life_event" in categories


def test_bank_domain_keyword_category_descriptions():
    """Test bank domain keyword category descriptions"""
    config = BankDomainConfig()
    descriptions = config.get_keyword_category_descriptions()

    assert isinstance(descriptions, dict)
    assert "financial_distress" in descriptions
    assert len(descriptions["financial_distress"]) > 0


def test_bank_domain_intent_examples():
    """Test bank domain intent examples"""
    config = BankDomainConfig()
    intents = config.get_intent_examples()

    assert isinstance(intents, list)
    assert "payment difficulty" in intents
    assert "financial hardship" in intents
    assert "loan application" in intents


def test_bank_domain_available_actions():
    """Test bank domain available actions"""
    config = BankDomainConfig()
    actions = config.get_available_actions()

    assert isinstance(actions, list)
    assert len(actions) > 0
    assert "Waive late payment fee" in actions
    assert "Suggest a payment plan (view terms)" in actions


def test_bank_domain_intent_actions_map():
    """Test bank domain intent-to-actions mapping"""
    config = BankDomainConfig()
    mapping = config.get_intent_actions_map()

    assert isinstance(mapping, dict)
    assert "Financial Distress" in mapping
    assert "Loan Application" in mapping
    assert isinstance(mapping["Financial Distress"], list)


def test_bank_domain_system_prompt():
    """Test bank domain system prompt"""
    config = BankDomainConfig()
    prompt = config.get_system_prompt()

    assert isinstance(prompt, str)
    assert len(prompt) > 100
    assert "bank" in prompt.lower()
    assert "ROLE & CONTEXT" in prompt


def test_bank_domain_emotion_examples():
    """Test bank domain emotion examples"""
    config = BankDomainConfig()
    emotions = config.get_emotion_examples()

    assert isinstance(emotions, list)
    assert "worried" in emotions
    assert "frustrated" in emotions
    assert "anxious" in emotions


# Public Domain Tests


def test_public_domain_has_required_methods():
    """Test that public domain implements all required methods"""
    config = PublicDomainConfig()

    assert hasattr(config, "domain_name")
    assert hasattr(config, "domain_description")
    assert hasattr(config, "get_keyword_categories")
    assert hasattr(config, "get_keyword_category_descriptions")
    assert hasattr(config, "get_intent_examples")
    assert hasattr(config, "get_available_actions")
    assert hasattr(config, "get_intent_actions_map")
    assert hasattr(config, "get_system_prompt")
    assert hasattr(config, "get_emotion_examples")


def test_public_domain_keyword_categories():
    """Test public domain keyword categories"""
    config = PublicDomainConfig()
    categories = config.get_keyword_categories()

    assert isinstance(categories, list)
    assert "financial_distress" in categories
    assert "government_payment" in categories
    assert "support_request" in categories
    assert "life_event" in categories


def test_public_domain_keyword_category_descriptions():
    """Test public domain keyword category descriptions"""
    config = PublicDomainConfig()
    descriptions = config.get_keyword_category_descriptions()

    assert isinstance(descriptions, dict)
    assert "government_payment" in descriptions
    assert "ATO" in descriptions["government_payment"] or "childcare" in descriptions["government_payment"]


def test_public_domain_intent_examples():
    """Test public domain intent examples"""
    config = PublicDomainConfig()
    intents = config.get_intent_examples()

    assert isinstance(intents, list)
    assert "financial distress" in intents or "financial hardship" in intents
    assert any("childcare" in intent for intent in intents)
    assert any("ATO" in intent for intent in intents)


def test_public_domain_available_actions():
    """Test public domain available actions"""
    config = PublicDomainConfig()
    actions = config.get_available_actions()

    assert isinstance(actions, list)
    assert len(actions) > 0
    assert "Set up payment plan with ATO" in actions
    assert "Provide childcare subsidy information" in actions
    assert "Defer childcare payments for 3 months" in actions


def test_public_domain_intent_actions_map():
    """Test public domain intent-to-actions mapping"""
    config = PublicDomainConfig()
    mapping = config.get_intent_actions_map()

    assert isinstance(mapping, dict)
    assert any("childcare" in key.lower() for key in mapping.keys())
    assert any("ATO" in key for key in mapping.keys())


def test_public_domain_system_prompt():
    """Test public domain system prompt"""
    config = PublicDomainConfig()
    prompt = config.get_system_prompt()

    assert isinstance(prompt, str)
    assert len(prompt) > 100
    assert "public" in prompt.lower()
    assert "ROLE & CONTEXT" in prompt


def test_public_domain_emotion_examples():
    """Test public domain emotion examples"""
    config = PublicDomainConfig()
    emotions = config.get_emotion_examples()

    assert isinstance(emotions, list)
    assert "worried" in emotions
    assert "frustrated" in emotions


# Cross-Domain Comparison Tests


def test_bank_and_public_have_different_actions():
    """Test that bank and public domains have different actions"""
    bank_config = BankDomainConfig()
    public_config = PublicDomainConfig()

    bank_actions = set(bank_config.get_available_actions())
    public_actions = set(public_config.get_available_actions())

    assert bank_actions != public_actions
    # Some actions might overlap but shouldn't be identical


def test_bank_and_public_have_different_prompts():
    """Test that bank and public domains have different system prompts"""
    bank_config = BankDomainConfig()
    public_config = PublicDomainConfig()

    bank_prompt = bank_config.get_system_prompt()
    public_prompt = public_config.get_system_prompt()

    assert bank_prompt != public_prompt


def test_bank_and_public_share_some_keyword_categories():
    """Test that domains may share some common categories"""
    bank_config = BankDomainConfig()
    public_config = PublicDomainConfig()

    bank_categories = set(bank_config.get_keyword_categories())
    public_categories = set(public_config.get_keyword_categories())

    # Both should have financial_distress and life_event
    assert "financial_distress" in bank_categories
    assert "financial_distress" in public_categories
    assert "life_event" in bank_categories
    assert "life_event" in public_categories


def test_all_domains_return_same_data_types():
    """Test that all domains return consistent data types"""
    for domain_name in get_available_domains():
        config = get_domain_config(domain_name)

        # Test all return types
        assert isinstance(config.domain_name, str)
        assert isinstance(config.domain_description, str)
        assert isinstance(config.get_keyword_categories(), list)
        assert isinstance(config.get_keyword_category_descriptions(), dict)
        assert isinstance(config.get_intent_examples(), list)
        assert isinstance(config.get_available_actions(), list)
        assert isinstance(config.get_intent_actions_map(), dict)
        assert isinstance(config.get_system_prompt(), str)
        assert isinstance(config.get_emotion_examples(), list)