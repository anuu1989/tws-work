"""
Recommended actions module for financial hardship call center agents.

This module provides predefined lists of actions that agents can take during
financial hardship conversations, organized by intent category.
"""


# Predefined list of actions organized by intent
# These actions will be presented to the LLM for contextual selection
AVAILABLE_ACTIONS = [
    # Financial Distress Intent
    "Waive late payment fee",
    "Assess income and expenses",
    "Defer payments for 3 months",
    "Suggest a payment plan (view terms)",
    "Send financial counselling information",
    "Set up modified payment plan",
    "Schedule follow-up call in 2 weeks",
    "Send confirmation email",

    # Loan Application Intent
    "Request pay slips",
    "Provide credit score results",
    "Provide property valuation",
    "Book Property valuation appointment",

    # Identification Intent
    "Confirm a recent transaction",
    "Confirm a regular direct debit",

    # Support for Identity Theft Intent
    "Determine what transactions are suspicious",
    "Order the customer a replacement card",
    "Send financial protection information"
]

# Intent-based action mapping for reference/documentation
INTENT_ACTIONS_MAP = {
    "Financial Distress": [
        "Waive late payment fee",
        "Assess income and expenses",
        "Defer payments for 3 months",
        "Suggest a payment plan (view terms)",
        "Send financial counselling information",
        "Set up modified payment plan",
        "Schedule follow-up call in 2 weeks",
        "Send confirmation email"
    ],
    "Loan Application": [
        "Request pay slips",
        "Provide credit score results",
        "Provide property valuation",
        "Book Property valuation appointment",
        "Schedule follow-up call in 2 weeks"
    ],
    "Identification": [
        "Confirm a recent transaction",
        "Confirm a regular direct debit"
    ],
    "Support for Identity Theft": [
        "Determine what transactions are suspicious",
        "Order the customer a replacement card",
        "Send financial protection information",
        "Schedule follow-up call in 2 weeks"
    ]
}