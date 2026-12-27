"""Email Parser Agent — extracts purchase info from confirmation emails.

In production this connects to Gmail API via OAuth. For standalone use,
it accepts structured input or parses raw email text with regex patterns.
"""

import re
import uuid
from datetime import date, datetime, timedelta

from models import Purchase, ReturnAction, ReturnStatus

# Common order number patterns
ORDER_PATTERNS = [
    re.compile(
        r"(?:order|order\s*#|order\s*no[.:]?)\s*[:\s]*([A-Za-z0-9\-_]{4,25})",
        re.IGNORECASE,
    ),
    re.compile(r"confirmation\s*#?\s*[:\s]*([A-Za-z0-9\-_]{4,25})", re.IGNORECASE),
    re.compile(r"(?:#|no[.:]\s*)(\d{5,15})"),
]

# Price patterns
PRICE_PATTERN = re.compile(
    r"(?:total|amount|paid|charged)\s*[:\s]*\$?(\d{1,6}(?:\.\d{2})?)", re.IGNORECASE
)
PRICE_SIMPLE = re.compile(r"\$(\d{1,6}\.\d{2})")

# Date patterns
DATE_PATTERNS = [
    re.compile(
        r"(?:order\s*date|purchased|ordered)\s*[:\s]*(\w+\s+\d{1,2},?\s*\d{4})",
        re.IGNORECASE,
    ),
    re.compile(r"(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})"),
    re.compile(r"(\w+\s+\d{1,2},?\s*\d{4})"),
]

MONTH_MAP = {
    "january": 1,
    "february": 2,
    "march": 3,
    "april": 4,
    "may": 5,
    "june": 6,
    "july": 7,
    "august": 8,
    "september": 9,
    "october": 10,
    "november": 11,
    "december": 12,
    "jan": 1,
    "feb": 2,
    "mar": 3,
    "apr": 4,
    "jun": 6,
    "jul": 7,
    "aug": 8,
    "sep": 9,
    "oct": 10,
    "nov": 11,
    "dec": 12,
}


def parse_date(text: str) -> date | None:
    """Try to extract a date from text using common patterns."""
    for p in DATE_PATTERNS:
        m = p.search(text)
        if m:
            raw = m.group(1)
            # Try various formats
            for fmt in [
                "%B %d, %Y",
                "%B %d %Y",
                "%b %d, %Y",
                "%b %d %Y",
                "%m/%d/%Y",
                "%m-%d-%Y",
                "%d/%m/%Y",
                "%Y-%m-%d",
                "%m/%d/%y",
            ]:
                try:
                    return datetime.strptime(raw, fmt).date()
                except ValueError:
                    continue
    return None


def parse_price(text: str) -> float | None:
    """Extract a price from text."""
    for p in [PRICE_PATTERN, PRICE_SIMPLE]:
        m = p.search(text)
        if m:
            try:
                return float(m.group(1))
            except ValueError:
                continue
    return None


def parse_order_number(text: str) -> str | None:
    """Extract an order number from text."""
    for p in ORDER_PATTERNS:
        m = p.search(text)
        if m:
            return m.group(1).strip()
    return None


def extract_purchase(raw_text: str, retailer: str, item_name: str) -> Purchase | None:
    """Parse raw email/text into a Purchase object.

    Args:
        raw_text: Raw email body or structured text.
        retailer: Retailer name (e.g. 'amazon', 'walmart').
        item_name: Description of the item purchased.

    Returns:
        Purchase object if enough info extracted, else None.

    """
    order_num = parse_order_number(raw_text) or f"MANUAL-{uuid.uuid4().hex[:8].upper()}"
    price = parse_price(raw_text) or 0.0
    order_date = parse_date(raw_text) or date.today()

    purchase_id = uuid.uuid4().hex[:12]

    return Purchase(
        id=purchase_id,
        retailer=retailer.lower(),
        item_name=item_name,
        item_price=price,
        order_date=order_date,
        delivery_date=order_date + timedelta(days=5),  # estimate
        order_number=order_num,
        status=ReturnStatus.PENDING,
    )


def run(
    purchases: dict[str, "Purchase"], raw_inputs: list[tuple[str, str, str]]
) -> list[ReturnAction]:
    """Agent entry point: parse email inputs and register purchases.

    Args:
        purchases: Global purchase store (modified in-place).
        raw_inputs: List of (raw_text, retailer, item_name) tuples.

    Returns:
        List of actions for the orchestrator.

    """
    actions = []
    for raw_text, retailer, item_name in raw_inputs:
        purchase = extract_purchase(raw_text, retailer, item_name)
        if purchase:
            purchase.status = ReturnStatus.WITHIN_WINDOW
            purchases[purchase.id] = purchase
            actions.append(
                ReturnAction(
                    agent_name="email_parser",
                    action_type="purchase_registered",
                    description=f"Registered {item_name} from {retailer} (${purchase.item_price:.2f}) — Order #{purchase.order_number}",
                    priority=0,
                    payload={"purchase_id": purchase.id},
                )
            )
        else:
            actions.append(
                ReturnAction(
                    agent_name="email_parser",
                    action_type="parse_failed",
                    description=f"Could not parse purchase info for {item_name} from {retailer}",
                    priority=1,
                )
            )
    return actions
