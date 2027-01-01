"""Unit normalisation and conversion.

Converts parsed PriceEntry values to a standard reference unit
so they can be compared fairly.
"""

from dataclasses import dataclass
from .parser import PriceEntry


# Reference unit for each category
# We normalise to: price per 100g, per 100ml, per item
MASS_UNITS_TO_G = {
    "g": 1.0,
    "kg": 1000.0,
    "oz": 28.3495,
    "lb": 453.592,
}

VOLUME_UNITS_TO_ML = {
    "ml": 1.0,
    "l": 1000.0,
    "floz": 29.5735,
    "cup": 236.588,
    "pt": 473.176,
    "qt": 946.353,
    "gal": 3785.41,
}

COUNT_UNITS = {"item", "dozen"}
COUNT_MULTIPLIER = {"item": 1.0, "dozen": 12.0}


@dataclass
class NormalizedPrice:
    """A price normalised to a standard reference unit."""
    raw_text: str
    currency: str
    category: str           # "mass" | "volume" | "count"
    price_per_reference: float  # e.g. price per 100g, per 100ml, per item
    reference_unit: str    # e.g. "100g", "100ml", "item"
    original_unit: str     # original unit label
    original_quantity: float
    original_price: float


def get_unit_category(unit: str) -> str:
    """Determine whether a unit is mass, volume, or count."""
    if unit in MASS_UNITS_TO_G:
        return "mass"
    if unit in VOLUME_UNITS_TO_ML:
        return "volume"
    if unit in COUNT_UNITS:
        return "count"
    # Fallback: try plural / synonym
    if unit.endswith("s"):
        base = unit.rstrip("s")
        return get_unit_category(base)
    return "count"  # default assumption


def convert_to_grams(value: float, from_unit: str) -> float:
    """Convert a mass value to grams."""
    multiplier = MASS_UNITS_TO_G.get(from_unit)
    if multiplier is None:
        raise ValueError(f"Unknown mass unit: {from_unit}")
    return value * multiplier


def convert_to_ml(value: float, from_unit: str) -> float:
    """Convert a volume value to millilitres."""
    multiplier = VOLUME_UNITS_TO_ML.get(from_unit)
    if multiplier is None:
        raise ValueError(f"Unknown volume unit: {from_unit}")
    return value * multiplier


def normalize(entry: PriceEntry) -> NormalizedPrice:
    """Convert a PriceEntry to a NormalizedPrice for comparison."""
    category = get_unit_category(entry.unit)
    price = entry.price
    qty = entry.quantity

    if category == "mass":
        # Convert to grams first
        grams = convert_to_grams(qty, entry.unit)
        price_per_g = price / grams if grams > 0 else float("inf")
        price_per_100g = price_per_g * 100
        return NormalizedPrice(
            raw_text=entry.raw_text,
            currency=entry.currency,
            category="mass",
            price_per_reference=round(price_per_100g, 2),
            reference_unit="100g",
            original_unit=entry.unit,
            original_quantity=qty,
            original_price=price,
        )

    elif category == "volume":
        # Convert to ml
        ml = convert_to_ml(qty, entry.unit)
        price_per_ml = price / ml if ml > 0 else float("inf")
        price_per_100ml = price_per_ml * 100
        return NormalizedPrice(
            raw_text=entry.raw_text,
            currency=entry.currency,
            category="volume",
            price_per_reference=round(price_per_100ml, 2),
            reference_unit="100ml",
            original_unit=entry.unit,
            original_quantity=qty,
            original_price=price,
        )

    else:  # count
        multiplier = COUNT_MULTIPLIER.get(entry.unit, 1.0)
        total_items = qty * multiplier
        price_per_item = price / total_items if total_items > 0 else float("inf")
        return NormalizedPrice(
            raw_text=entry.raw_text,
            currency=entry.currency,
            category="count",
            price_per_reference=round(price_per_item, 2),
            reference_unit="item",
            original_unit=entry.unit,
            original_quantity=qty,
            original_price=price,
        )
