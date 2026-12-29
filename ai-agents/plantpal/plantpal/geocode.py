"""Geocoding — resolve city name or ZIP code to lat/lon via Open-Meteo."""

import json
import urllib.request
import urllib.error
from typing import Any


GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"


def resolve_location(query: str) -> dict[str, Any]:
    """Resolve a location string (city name or ZIP) to lat/lon.

    Uses the free Open-Meteo Geocoding API (no API key required).

    Args:
        query: City name, "City, State", or ZIP/postal code.

    Returns:
        dict with 'lat', 'lon', 'name', 'country', 'timezone'.

    Raises:
        ValueError: If the location cannot be resolved.
        urllib.error.URLError: On network failure.
    """
    params = urllib.parse.urlencode({
        "name": query,
        "count": 3,
        "language": "en",
        "format": "json",
    })
    url = f"{GEOCODING_URL}?{params}"

    req = urllib.request.Request(
        url,
        headers={"User-Agent": "PlantPal/1.0 (houseplant-diagnostic)"},
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        data = json.loads(resp.read().decode())

    results = data.get("results", [])
    if not results:
        raise ValueError(f"No location found for '{query}'")

    best = results[0]
    return {
        "lat": best["latitude"],
        "lon": best["longitude"],
        "name": best.get("name", query),
        "country": best.get("country", ""),
        "timezone": best.get("timezone", "UTC"),
        "admin1": best.get("admin1", ""),
    }
