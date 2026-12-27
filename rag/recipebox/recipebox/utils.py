"""Text processing helpers."""

from __future__ import annotations

import re


def normalize_text(text: str) -> str:
    """Lowercase, strip extra whitespace, collapse spaces."""
    text = text.lower().strip()
    text = re.sub(r"\s+", " ", text)
    return text


def extract_ingredient_names(ingredients: list[str]) -> list[str]:
    """Extract clean ingredient names from lines like '2 cups flour'."""
    names: list[str] = []
    for line in ingredients:
        # Remove leading quantity/unit patterns
        cleaned = re.sub(
            r"^[\d\s./½⅓⅔¼¾⅕⅖⅗⅘⅙⅚⅛⅜⅝⅞]+"
            r"(?:cups?|tablespoons?|teaspoons?|tbsp|tsp|oz|ounce|pounds?|lbs?|g|kg|ml|l|"
            r"cloves?|slices?|pieces?|cans?|cups?|packages?|bunch|handful|sprig|dash|pinch)?\s*",
            "",
            line,
            flags=re.IGNORECASE,
        )
        cleaned = cleaned.strip().rstrip(".,")
        if cleaned:
            names.append(cleaned)
    return names


def format_minutes(minutes: int) -> str:
    """Format minutes into a human-friendly string."""
    if minutes < 60:
        return f"{minutes} min"
    hours = minutes // 60
    mins = minutes % 60
    if mins:
        return f"{hours}h {mins}min"
    return f"{hours}h"
