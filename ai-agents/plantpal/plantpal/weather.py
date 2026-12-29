"""Weather data — fetch current conditions from Open-Meteo (free, no key)."""

import json
import urllib.request
from typing import Any


FORECAST_URL = "https://api.open-meteo.com/v1/forecast"


def get_weather(lat: float, lon: float) -> dict[str, Any]:
    """Fetch current weather conditions for the given coordinates.

    Uses the free Open-Meteo API (no API key required).

    Args:
        lat: Latitude.
        lon: Longitude.

    Returns:
        dict with keys: temperature_c, humidity_pct, uv_index, condition.

    Raises:
        urllib.error.URLError: On network failure.
    """
    params = urllib.parse.urlencode({
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,relative_humidity_2m,apparent_temperature,"
        "weather_code,uv_index",
        "timezone": "auto",
    })
    url = f"{FORECAST_URL}?{params}"

    req = urllib.request.Request(
        url,
        headers={"User-Agent": "PlantPal/1.0 (houseplant-diagnostic)"},
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        data = json.loads(resp.read().decode())

    current = data.get("current", {})

    # Map WMO weather codes to human-readable conditions
    weather_code = current.get("weather_code", 0)
    condition = _wmo_condition(weather_code)

    return {
        "temperature_c": current.get("temperature_2m"),
        "humidity_pct": current.get("relative_humidity_2m"),
        "apparent_temp_c": current.get("apparent_temperature"),
        "uv_index": current.get("uv_index"),
        "condition": condition,
        "weather_code": weather_code,
    }


def _wmo_condition(code: int) -> str:
    """Map WMO weather code to a human-readable condition string."""
    if code == 0:
        return "Clear sky"
    elif code == 1:
        return "Mainly clear"
    elif code == 2:
        return "Partly cloudy"
    elif code == 3:
        return "Overcast"
    elif 40 <= code < 50:
        return "Foggy"
    elif 50 <= code < 60:
        return "Drizzle"
    elif 60 <= code < 70:
        return "Rain"
    elif 70 <= code < 80:
        return "Snow"
    elif 80 <= code < 90:
        return "Rain showers"
    elif code >= 95:
        return "Thunderstorm"
    else:
        return f"Code {code}"
