"""Country electrical standards database loader."""

import json
import os

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
COUNTRIES_FILE = os.path.join(DATA_DIR, "countries.json")

# Cache loaded data
_countries_cache = None


def _load_countries() -> dict:
    """Load and return the full countries database."""
    global _countries_cache
    if _countries_cache is not None:
        return _countries_cache
    with open(COUNTRIES_FILE, encoding="utf-8") as f:
        data = json.load(f)
    _countries_cache = data["countries"]
    return _countries_cache


def list_countries() -> list[dict]:
    """Return all countries as a list of {id, name, plug_types, voltage, frequency}."""
    raw = _load_countries()
    result = []
    for cid, info in raw.items():
        result.append(
            {
                "id": cid,
                "name": info["name"],
                "plug_types": info["plug_types"],
                "voltage": info["voltage"],
                "frequency": info["frequency"],
            }
        )
    result.sort(key=lambda x: x["name"])
    return result


def lookup_country(query: str) -> dict | None:
    """Find a country by name (exact or case-insensitive partial match).

    Args:
        query: Country name or ISO-like key (e.g. 'thailand', 'united-kingdom').

    Returns:
        Country dict with id, name, plug_types, voltage, frequency, or None.

    """
    raw = _load_countries()
    q = query.lower().strip().replace(" ", "-")

    # Direct key match
    if q in raw:
        info = raw[q]
        return {"id": q, **info}

    # Case-insensitive name match
    for cid, info in raw.items():
        if info["name"].lower() == q.replace("-", " "):
            return {"id": cid, **info}

    # Partial match (e.g. "america" matches "United States")
    matches = []
    q_clean = q.replace("-", " ")
    for cid, info in raw.items():
        if q_clean in info["name"].lower():
            matches.append({"id": cid, **info})
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        # Return first alphabetical match
        matches.sort(key=lambda x: x["name"])
        return matches[0]

    return None


def search_countries(query: str) -> list[dict]:
    """Search countries by partial name match. Returns all matches."""
    raw = _load_countries()
    q = query.lower().strip().replace("-", " ").replace("  ", " ")
    results = []
    for cid, info in raw.items():
        if q in info["name"].lower() or q in cid.replace("-", " "):
            results.append({"id": cid, **info})
    results.sort(key=lambda x: x["name"])
    return results


# Common device presets with typical voltage ranges
DEVICE_PRESETS = {
    "phone-charger": {
        "name": "Phone Charger (USB)",
        "plug_type": "A",  # Most phone chargers have a fixed prongs or USB
        "voltage_min": 100,
        "voltage_max": 240,
        "note": "Universal voltage — works worldwide with just a plug adapter",
    },
    "laptop-charger": {
        "name": "Laptop Charger",
        "plug_type": "C",
        "voltage_min": 100,
        "voltage_max": 240,
        "note": "Almost all modern laptop chargers are universal voltage",
    },
    "hair-dryer": {
        "name": "Hair Dryer",
        "plug_type": "A",
        "voltage_min": 110,
        "voltage_max": 120,
        "note": "Typically single-voltage — WILL need a converter outside US/Canada/Japan",
    },
    "hair-straightener": {
        "name": "Hair Straightener",
        "plug_type": "A",
        "voltage_min": 110,
        "voltage_max": 240,
        "note": "Many modern straighteners are dual-voltage — check the device label",
    },
    "electric-shaver": {
        "name": "Electric Shaver",
        "plug_type": "A",
        "voltage_min": 100,
        "voltage_max": 240,
        "note": "Most travel shavers are universal voltage",
    },
    "camera-charger": {
        "name": "Camera Charger",
        "plug_type": "A",
        "voltage_min": 100,
        "voltage_max": 240,
        "note": "Universal voltage — just needs a plug adapter",
    },
    "usb-c-cable": {
        "name": "USB-C Cable (direct to outlet)",
        "plug_type": "C",
        "voltage_min": 100,
        "voltage_max": 240,
        "note": "USB-C PD chargers are universal voltage",
    },
    "cpap-machine": {
        "name": "CPAP Machine",
        "plug_type": "A",
        "voltage_min": 100,
        "voltage_max": 240,
        "note": "Most modern CPAPs are universal but CHECK your model",
    },
    "electric-toothbrush": {
        "name": "Electric Toothbrush",
        "plug_type": "A",
        "voltage_min": 100,
        "voltage_max": 240,
        "note": "Most are universal voltage — check the charger base",
    },
    "travel-iron": {
        "name": "Travel Iron",
        "plug_type": "A",
        "voltage_min": 110,
        "voltage_max": 240,
        "note": "Travel irons are often dual-voltage but verify",
    },
    "game-console": {
        "name": "Game Console (Switch/PS5/Xbox)",
        "plug_type": "A",
        "voltage_min": 100,
        "voltage_max": 240,
        "note": "Nintendo Switch charger is universal; PS5/Xbox are universal too",
    },
    "kindle-ereader": {
        "name": "Kindle / E-Reader",
        "plug_type": "A",
        "voltage_min": 100,
        "voltage_max": 240,
        "note": "Universal voltage via USB cable",
    },
}
