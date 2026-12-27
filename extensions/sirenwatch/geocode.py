"""Geocode ZIP codes to lat/lng using the OpenStreetMap Nominatim API.
Free, no auth required — respects 1 req/sec rate limit.
"""

import json
import time
import urllib.parse
import urllib.request

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
_USER_AGENT = "SirenWatch/1.0 (emergency alert checker; sirenwatch@local)"

_last_request: float = 0.0


def _rate_limited_request(url: str) -> dict | None:
    """Make a request with Nominatim's 1 req/sec rate limit."""
    global _last_request
    now = time.time()
    elapsed = now - _last_request
    if elapsed < 1.0:
        time.sleep(1.0 - elapsed)

    req = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:  # nosec
            _last_request = time.time()
            data = json.loads(resp.read().decode("utf-8"))
            return data
    except Exception:  # ruff: ignore[catch-exception-or-base-exception]  # noqa: BLE001
        _last_request = time.time()
        return None


def zip_to_coords(zipcode: str) -> tuple[float, float] | None:
    """Convert a US ZIP code to (lat, lng) via Nominatim.

    Returns None if geocoding fails.
    """
    params = urllib.parse.urlencode(
        {
            "q": zipcode,
            "format": "json",
            "limit": 1,
            "countrycodes": "US",
            "addressdetails": "0",
        }
    )
    url = f"{NOMINATIM_URL}?{params}"
    data = _rate_limited_request(url)

    if not data or len(data) == 0:
        return None

    try:
        lat = float(data[0]["lat"])
        lng = float(data[0]["lon"])
        return (lat, lng)
    except (KeyError, ValueError, IndexError):
        return None
