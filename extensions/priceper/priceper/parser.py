"""Parse human-written price strings into structured PriceEntry objects."""

import re
from dataclasses import dataclass, field


@dataclass
class PriceEntry:
    """A single parsed price entry."""
    raw_text: str
    price: float          # Numeric price (e.g. 4.99)
    quantity: float       # Amount (e.g. 12)
    unit: str             # Unit label (e.g. "oz", "g", "item", "each")
    currency: str = "$"   # Currency symbol


# Order matters — more specific patterns first
PRICE_PATTERNS = [
    # "$2.50/100g"  or  "$1.99/oz"  — price/quantity unit
    re.compile(
        r"""(?P<currency>[\$\£\€])?
        (?P<price>\d+\.?\d*)
        \s*/\s*
        (?P<quantity>\d+\.?\d*)?
        \s*(?P<unit>[a-zA-Z°]+)
        \s*$
        """, re.VERBOSE
    ),
    # "500g at $3.80"  or  "2 lb for $5.99" — quantity unit {at/for} price
    re.compile(
        r"""(?P<quantity>\d+\.?\d*)
        \s*(?P<unit>[a-zA-Z°]+)
        \s+(?:at|for|@)\s+
        (?P<currency>[\$\£\€])?
        (?P<price>\d+\.?\d*)
        \s*$
        """, re.VERBOSE
    ),
    # "$4.99 for 12 oz" — price for quantity unit
    re.compile(
        r"""(?P<currency>[\$\£\€])?
        (?P<price>\d+\.?\d*)
        \s+for\s+
        (?P<quantity>\d+\.?\d*)
        \s*(?P<unit>[a-zA-Z°]+)
        \s*$
        """, re.VERBOSE
    ),
    # "$5.99 - 2 lb bag"  or  "$5.99 - 2lb" — price dash quantity unit
    re.compile(
        r"""(?P<currency>[\$\£\€])?
        (?P<price>\d+\.?\d*)
        \s*[–\-]\s*
        (?P<quantity>\d+\.?\d*)
        \s*(?P<unit>[a-zA-Z]+)
        (?:[\s,;:].*)?$
        """, re.VERBOSE
    ),
    # "3 for $12"  or  "2 for £5" — quantity for price (no unit)
    re.compile(
        r"""(?P<quantity>\d+)
        \s+for\s+
        (?P<currency>[\$\£\€])?
        (?P<price>\d+\.?\d*)
        \s*$
        """, re.VERBOSE
    ),
    # "$1.99 each"  or  "$4.99 per item" — price with unit keyword
    re.compile(
        r"""(?P<currency>[\$\£\€])?
        (?P<price>\d+\.?\d*)
        \s+(?P<unit>each|item|ea|piece|per\s+item|per\s+unit)
        \s*$
        """, re.VERBOSE | re.IGNORECASE
    ),
    # "$1.99" (bare price, assume per item)
    re.compile(
        r"""(?P<currency>[\$\£\€])?
        (?P<price>\d+\.?\d*)
        \s*$
        """, re.VERBOSE
    ),
]


def parse_price_string(raw: str) -> PriceEntry:
    """Parse a single human-written price string into a PriceEntry.

    Raises ValueError if the string cannot be parsed.
    """
    raw = raw.strip()
    if not raw:
        raise ValueError("Empty input")

    # Try each pattern
    for pattern in PRICE_PATTERNS:
        m = pattern.search(raw)
        if m:
            g = m.groupdict()
            price = float(g["price"])
            quantity = float(g["quantity"]) if g.get("quantity") else 1.0
            unit = (g.get("unit") or "item").lower().strip()

            # Normalise unit labels
            unit = _normalise_unit(unit)
            currency = g.get("currency") or "$"

            return PriceEntry(
                raw_text=raw,
                price=price,
                quantity=quantity,
                unit=unit,
                currency=currency,
            )

    raise ValueError(f"Could not parse price string: {raw!r}")


def _normalise_unit(u: str) -> str:
    """Collapse synonyms to a canonical set."""
    mapping = {
        "each": "item",
        "ea": "item",
        "piece": "item",
        "per item": "item",
        "per unit": "item",
        "unit": "item",
        "pack": "item",
        "dozen": "dozen",
        "dz": "dozen",
        "oz": "oz",
        "ounce": "oz",
        "ounces": "oz",
        "lb": "lb",
        "lbs": "lb",
        "pound": "lb",
        "pounds": "lb",
        "g": "g",
        "gr": "g",
        "gram": "g",
        "grams": "g",
        "kg": "kg",
        "kilogram": "kg",
        "kilograms": "kg",
        "kilo": "kg",
        "ml": "ml",
        "millilitre": "ml",
        "millilitres": "ml",
        "milliliter": "ml",
        "milliliters": "ml",
        "l": "l",
        "litre": "l",
        "litres": "l",
        "liter": "l",
        "liters": "l",
        "fl oz": "floz",
        "fl. oz.": "floz",
        "fluid ounce": "floz",
        "cup": "cup",
        "cups": "cup",
        "pt": "pt",
        "pint": "pt",
        "pints": "pt",
        "qt": "qt",
        "quart": "qt",
        "quarts": "qt",
        "gal": "gal",
        "gallon": "gal",
        "gallons": "gal",
    }
    return mapping.get(u, u)
