"""Compare multiple price entries and rank by value."""

from dataclasses import dataclass, field
from typing import List
from .parser import PriceEntry
from .units import normalize, NormalizedPrice


@dataclass
class ComparisonResult:
    """Result of comparing multiple price entries."""
    entries: List[NormalizedPrice] = field(default_factory=list)
    best: NormalizedPrice | None = None
    worst: NormalizedPrice | None = None
    savings_pct: float = 0.0  # How much cheaper best is vs average of others
    category: str = "mixed"   # Category label if all same type


def compare_entries(entries: List[PriceEntry]) -> ComparisonResult:
    """Compare parsed price entries and return ranked results.

    Handles mixed units by normalising each to its best reference,
    then ranking by normalised price.
    """
    if not entries:
        return ComparisonResult()

    normalised = [normalize(e) for e in entries]

    # Sort by normalised price (ascending = best value first)
    sorted_prices = sorted(normalised, key=lambda x: x.price_per_reference)

    # Detect if all are the same category
    categories = {n.category for n in sorted_prices}
    category_label = sorted_prices[0].category if len(categories) == 1 else "mixed"

    best = sorted_prices[0]
    worst = sorted_prices[-1]

    # Calculate savings: how much cheaper best is vs the average of the rest
    others = [n for n in sorted_prices[1:]]
    if others and best.price_per_reference > 0:
        avg_other = sum(n.price_per_reference for n in others) / len(others)
        savings_pct = round((1 - best.price_per_reference / avg_other) * 100, 1) if avg_other > 0 else 0
    else:
        savings_pct = 0.0

    return ComparisonResult(
        entries=sorted_prices,
        best=best,
        worst=worst,
        savings_pct=savings_pct,
        category=category_label,
    )
