"""Bill Scanner Agent — Parses bill descriptions to extract structured data.

This agent takes unstructured user input about a recurring bill and
extracts structured fields: provider, service type, monthly cost, plan details.
"""

import re

from .models import BillDetails
from .utils import guess_service_type


class BillScannerAgent:
    """Agent responsible for parsing bill information from user descriptions."""

    def __init__(self):
        self.name = "Bill Scanner Agent"
        self.confidence_threshold = 0.5

    def scan(self, user_input: str) -> BillDetails:
        """Parse user-provided bill description into structured data.

        Accepts free-form text like:
        'I pay Verizon $85/month for 5G Play More with 50GB data'
        'My Comcast internet bill is $69.99 for 300Mbps'
        """
        text = user_input.strip()

        provider = self._extract_provider(text)
        service_type = guess_service_type(provider, "", text)
        monthly_cost = self._extract_monthly_cost(text)
        plan_name = self._extract_plan_name(text)
        speed = self._extract_speed(text)
        data_allowance = self._extract_data_allowance(text)
        contract_term = self._extract_contract_term(text)

        bill = BillDetails(
            provider=provider or "Unknown Provider",
            service_type=service_type,
            monthly_cost=monthly_cost or 0.0,
            current_plan_name=plan_name,
            speed_mbps=speed,
            data_allowance_gb=data_allowance,
            contract_term_months=contract_term,
            original_text=text,
            parsed_confidence=self._calculate_confidence(provider, monthly_cost),
        )
        return bill

    def _extract_provider(self, text: str) -> str | None:
        """Extract provider/company name from bill description."""
        # Known provider patterns
        providers = [
            "verizon",
            "t-mobile",
            "at&t",
            "sprint",
            "comcast",
            "xfinity",
            "spectrum",
            "cox",
            "optimum",
            "centurylink",
            "frontier",
            "duke energy",
            "dominion",
            "edison",
            "nrg",
            "constellation",
            "geico",
            "progressive",
            "allstate",
            "state farm",
            "liberty mutual",
            "netflix",
            "hulu",
            "disney",
            "hbo",
            "max",
            "peacock",
            "paramount",
            "spotify",
            "apple",
            "google",
            "amazon",
            "wow",
            "mediacom",
            "cricket",
            "boost",
            "mint",
            "visible",
            "metropcs",
        ]

        text_lower = text.lower()
        for provider in providers:
            if provider in text_lower:
                # Capitalize properly
                return provider.title()

        # Try to extract company name pattern: "I pay [Provider]..."
        patterns = [
            r"i pay\s+(\w+(?:\s+\w+)?)",
            r"my\s+(\w+(?:\s+\w+)?)\s+bill",
            r"from\s+(\w+(?:\s+\w+)?)",
            r"with\s+(\w+(?:\s+\w+)?)",
        ]
        for pattern in patterns:
            match = re.search(pattern, text_lower)
            if match:
                name = match.group(1).strip()
                if name not in ("my", "the", "a", "an", "this"):
                    return name.title()

        return None

    def _extract_monthly_cost(self, text: str) -> float | None:
        """Extract the monthly cost from bill text."""
        # Order matters: patterns that REQUIRE $ sign before the number
        # must come first to avoid matching "12 month" in "12 month contract"
        patterns = [
            # Must have $ prefix — highest confidence
            r"\$(\d+\.?\d{0,2})\s*(?:per\s+)?month(?:ly)?",
            r"\$(\d+\.?\d{0,2})\s*/\s*mo(?:nth)?",
            r"\$(\d+\.?\d{0,2})\s*a\s+month",
            r"monthly\s+(?:cost|payment|bill|fee|rate|price)\s+(?:is\s+)?\$?(\d+\.?\d{0,2})",
            r"\$(\d+\.?\d{0,2})(?:\s+(?:per\s+)?month)?",
            # Dollar amounts with context (no $ sign but clearly a cost)
            r"cost(?:s|ed)?\s+me\s+\$?(\d+\.?\d{0,2})",
            r"pay\s+\$?(\d+\.?\d{0,2})\s*(?:per\s+)?month",
            r"bill\s+(?:is|of)\s+\$?(\d+\.?\d{0,2})",
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                try:
                    return float(match.group(1))
                except ValueError:
                    pass

        # Fallback: look for any dollar amount
        amounts = re.findall(r"\$(\d+\.?\d{0,2})", text)
        if amounts:
            return float(amounts[0])

        return None

    def _extract_plan_name(self, text: str) -> str | None:
        """Extract the plan name from bill text."""
        # Note: patterns do NOT use re.IGNORECASE because [A-Z0-9] must only
        # match uppercase-starting words (plan names are proper nouns).
        # Using IGNORECASE would let lowercase stop-words like "with" be captured.
        patterns = [
            # "plan: Name", "plan is Name", "plan called Name"
            r'(?:plan|package)\s*(?::|is|called)?\s*["\']?([A-Za-z0-9][A-Za-z0-9\s\+]+?)(?:["\']|plan|\s+with|\s+for|\s+at|\s+\$)',
            # "Name plan", "Name package"
            r"([A-Za-z0-9]+(?:\s+[A-Za-z0-9]+){1,4})\s+(?:plan|package)",
            # "for [Plan Name]" — words starting with uppercase letter or digit
            r"for\s+((?:[A-Z0-9][A-Za-z0-9]*\s?){1,5}?)(?:\s+with|\s+at|\s+\$|,\s|\s+for\s|\s*\d+\s*(?:gb|mbps)|\s*$|\.)",
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                name = match.group(1).strip()
                # Skip if it looks like a generic word, not a plan name
                if name.lower() in ("my", "the", "a", "an", "this", "that", "it", "me"):
                    continue
                return name
        return None

    def _extract_speed(self, text: str) -> float | None:
        """Extract internet speed in Mbps."""
        match = re.search(r"(\d+)\s*(?:mbps|mb/s|mbit)", text, re.IGNORECASE)
        if match:
            return float(match.group(1))
        return None

    def _extract_data_allowance(self, text: str) -> float | None:
        """Extract data allowance in GB."""
        match = re.search(r"(\d+)\s*(?:gb|gig)\b", text, re.IGNORECASE)
        if match:
            return float(match.group(1))
        return None

    def _extract_contract_term(self, text: str) -> int | None:
        """Extract contract term in months."""
        match = re.search(
            r"(\d+)\s*(?:-|\s)?(?:year|month)(?:\s+contract|\s+term)?",
            text,
            re.IGNORECASE,
        )
        if match:
            val = int(match.group(1))
            if "year" in match.group(0).lower():
                return val * 12
            return val
        return None

    def _calculate_confidence(self, provider, cost) -> float:
        """Estimate parsing confidence based on extracted fields."""
        score = 0.0
        if provider and provider != "Unknown Provider":
            score += 0.5
        if cost and cost > 0:
            score += 0.5
        return min(score, 1.0)
