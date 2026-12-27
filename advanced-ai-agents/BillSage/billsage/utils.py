"""Shared utilities for BillSage agents."""

import json
import re
from pathlib import Path

from .models import ServiceType


def guess_service_type(
    provider: str, plan_name: str = "", bill_text: str = ""
) -> ServiceType:
    """Guess the service type from provider name and context."""
    combined = f"{provider} {plan_name} {bill_text}".lower()

    keywords = {
        ServiceType.INTERNET: [
            "internet",
            "broadband",
            "wifi",
            "fiber",
            "cable internet",
            "dsl",
        ],
        ServiceType.MOBILE: [
            "mobile",
            "cellular",
            "wireless",
            "phone plan",
            "5g",
            "lte",
            "verizon",
            "t-mobile",
            "at&t",
        ],
        ServiceType.ELECTRICITY: [
            "electric",
            "power",
            "energy",
            "utility",
            "edison",
            "duke",
            "nrg",
        ],
        ServiceType.INSURANCE: [
            "insurance",
            "auto insurance",
            "home insurance",
            "life insurance",
            "geico",
            "progressive",
            "allstate",
            "state farm",
        ],
        ServiceType.STREAMING: [
            "netflix",
            "hulu",
            "disney+",
            "hbomax",
            "max",
            "peacock",
            "paramount+",
            "youtube premium",
            "spotify",
        ],
        ServiceType.CABLE: ["cable", "tv", "directv", "dish", "xfinity", "spectrum"],
        ServiceType.GAS: ["gas", "natural gas", "propane"],
        ServiceType.WATER: ["water", "sewer", "utility bill"],
    }

    for st, words in keywords.items():
        if any(w in combined for w in words):
            return st

    return ServiceType.OTHER


def parse_cost(text: str) -> float | None:
    """Extract a dollar amount from text."""
    matches = re.findall(r"\$?(\d+\.?\d{0,2})", text.replace(",", ""))
    if matches:
        try:
            return float(matches[0])
        except ValueError:
            return None
    return None


def format_currency(amount: float) -> str:
    """Format a number as USD."""
    return f"${amount:.2f}"


def load_example_bills() -> dict:
    """Load example bill templates for testing."""
    return {
        "internet_1": {
            "provider": "Comcast Xfinity",
            "plan": "Internet Essentials Plus",
            "monthly": 69.99,
            "speed": 300,
            "contract": 12,
        },
        "mobile_1": {
            "provider": "Verizon",
            "plan": "5G Play More",
            "monthly": 85.00,
            "data": 50,
            "contract": 36,
        },
        "electricity_1": {
            "provider": "Duke Energy",
            "plan": "Standard Residential",
            "monthly": 122.50,
            "contract": 0,
        },
    }


def save_report(report, path: str) -> str:
    """Save a BillSageReport to JSON file."""
    path_obj = Path(path)
    path_obj.parent.mkdir(parents=True, exist_ok=True)
    with open(path_obj, "w", encoding="utf-8") as f:
        json.dump(
            {
                "bill": {
                    "provider": report.bill.provider,
                    "service_type": report.bill.service_type.value,
                    "monthly_cost": report.bill.monthly_cost,
                    "plan_name": report.bill.current_plan_name,
                },
                "savings": {
                    "current_annual": report.savings.current_annual,
                    "max_annual_savings": report.savings.max_annual_savings,
                    "recommendation": report.savings.recommendation,
                },
                "summary": report.summary,
                "tips": report.tips,
            },
            f,
            indent=2,
        )
    return str(path_obj.absolute())
