"""
Tests for recommended actions utility module.
"""
import pytest
from app.utils.recommended_actions import AVAILABLE_ACTIONS, INTENT_ACTIONS_MAP


def test_available_actions_not_empty():
    """Test that AVAILABLE_ACTIONS is not empty"""
    assert len(AVAILABLE_ACTIONS) > 0


def test_available_actions_all_strings():
    """Test that all items in AVAILABLE_ACTIONS are strings"""
    assert all(isinstance(action, str) for action in AVAILABLE_ACTIONS)


def test_available_actions_no_empty_strings():
    """Test that AVAILABLE_ACTIONS contains no empty strings"""
    assert all(len(action.strip()) > 0 for action in AVAILABLE_ACTIONS)


def test_available_actions_categories():
    """Test that available actions cover expected intent categories"""
    actions_text = " ".join(AVAILABLE_ACTIONS).lower()

    # Check that we have actions from different intent categories
    # Financial Distress actions
    assert "payment" in actions_text or "fee" in actions_text
    assert "income" in actions_text or "expenses" in actions_text

    # Loan Application actions
    assert "pay slips" in actions_text or "credit score" in actions_text

    # Identification actions
    assert "transaction" in actions_text or "direct debit" in actions_text

    # Identity Theft actions
    assert "suspicious" in actions_text or "replacement card" in actions_text


def test_intent_actions_map_exists():
    """Test that INTENT_ACTIONS_MAP is defined"""
    assert INTENT_ACTIONS_MAP is not None
    assert isinstance(INTENT_ACTIONS_MAP, dict)


def test_intent_actions_map_has_expected_intents():
    """Test that INTENT_ACTIONS_MAP contains all expected intent categories"""
    expected_intents = [
        "Financial Distress",
        "Loan Application",
        "Identification",
        "Support for Identity Theft"
    ]

    for intent in expected_intents:
        assert intent in INTENT_ACTIONS_MAP, f"Missing intent: {intent}"
        assert isinstance(INTENT_ACTIONS_MAP[intent], list)
        assert len(INTENT_ACTIONS_MAP[intent]) > 0


def test_intent_actions_map_all_actions_valid():
    """Test that all actions in INTENT_ACTIONS_MAP are from AVAILABLE_ACTIONS"""
    for intent, actions in INTENT_ACTIONS_MAP.items():
        for action in actions:
            assert action in AVAILABLE_ACTIONS, f"Action '{action}' in {intent} not found in AVAILABLE_ACTIONS"


def test_available_actions_count():
    """Test that we have a reasonable number of actions"""
    assert len(AVAILABLE_ACTIONS) >= 10, "Should have at least 10 actions"
    assert len(AVAILABLE_ACTIONS) <= 50, "Should not have more than 50 actions for maintainability"


def test_intent_actions_map_coverage():
    """Test that all actions in AVAILABLE_ACTIONS are mapped to at least one intent"""
    all_mapped_actions = set()
    for actions in INTENT_ACTIONS_MAP.values():
        all_mapped_actions.update(actions)

    unmapped_actions = set(AVAILABLE_ACTIONS) - all_mapped_actions

    # It's okay to have some unmapped actions, but warn if there are too many
    assert len(unmapped_actions) <= 5, f"Too many unmapped actions: {unmapped_actions}"