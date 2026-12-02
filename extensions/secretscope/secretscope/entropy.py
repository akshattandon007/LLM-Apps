"""Shannon entropy detection for high-entropy strings (random-looking tokens)."""

import math
import re
from typing import Optional

# Skip these when checking entropy (too short, or known-safe patterns)
_ENTROPY_MIN_CHARS = 14
_ENTROPY_THRESHOLD = 4.5  # bits per character


def shannon_entropy(data: str) -> float:
    """Compute Shannon entropy (bits/char) of *data*."""
    if not data:
        return 0.0
    length = len(data)
    counts: dict[str, int] = {}
    for c in data:
        counts[c] = counts.get(c, 0) + 1
    entropy = 0.0
    for count in counts.values():
        p = count / length
        entropy -= p * math.log2(p)
    return entropy


def high_entropy_strings(
    text: str,
    min_chars: int = _ENTROPY_MIN_CHARS,
    threshold: float = _ENTROPY_THRESHOLD,
) -> list[tuple[str, float, int, int]]:
    """Find high-entropy substrings in *text*.

    Returns list of (matched_string, entropy, start, end).
    """
    results: list[tuple[str, float, int, int]] = []

    # Find contiguous alphanumeric+symbol tokens that look like tokens
    for m in re.finditer(r"[a-zA-Z0-9_\-\.\+/=]{,200}", text):
        token = m.group()
        if len(token) < min_chars:
            continue
        # Only base64-like tokens (alphanumeric + / + = padding)
        if not re.match(r"^[a-zA-Z0-9_\-\.\+/=]+$", token):
            continue
        ent = shannon_entropy(token)
        if ent >= threshold and not _is_obvious_false_positive(token, text, m.start()):
            results.append((token, ent, m.start(), m.end()))
    return results


def _is_obvious_false_positive(
    token: str, _text: str, _start: int
) -> bool:
    """Filter common false positives like UUIDs, hex color codes, versions."""
    # UUIDs (random but safe)
    if re.match(
        r"^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$",
        token,
        re.IGNORECASE,
    ):
        return True
    # Plain hex strings (keys already caught by patterns)
    if re.match(r"^[a-f0-9]{32,64}$", token, re.IGNORECASE):
        return True
    # Semantic version numbers
    if re.match(r"^\d+\.\d+\.\d+", token):
        return True
    # Base64 padding-only or too-simple patterns
    if re.match(r"^=+$", token):
        return True
    return False