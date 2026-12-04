"""Open-Meteo API client for What2Wear.

Uses the free Open-Meteo API (no API key required).
- Geocoding: https://geocoding-api.open-meteo.com/v1/search
- Weather:  https://api.open-meteo.com/v1/forecast
"""

from typing import Optional

import httpx

from .models import GeocodingResult, WeatherData

# Weather code to human-readable description and precipitation type
# WMO Weather interpretation codes (WW)
WMO_CODES: dict[int, tuple[str, str]] = {
    0: ("Clear sky", "none"),
    1: ("Mainly clear", "none"),
    2: ("Partly cloudy", "none"),
    3: ("Overcast", "none"),
    45: ("Foggy", "none"),
    48: ("Depositing rime fog", "none"),
    51: ("Light drizzle", "rain"),
    53: ("Moderate drizzle", "rain"),
    55: ("Dense drizzle", "rain"),
    56: ("Light freezing drizzle", "rain"),
    57: ("Dense freezing drizzle", "rain"),
    61: ("Slight rain", "rain"),
    63: ("Moderate rain", "rain"),
    65: ("Heavy rain", "rain"),
    66: ("Light freezing rain", "rain"),
    67: ("Heavy freezing rain", "rain"),
    71: ("Slight snowfall", "snow"),
    73: ("Moderate snowfall", "snow"),
    75: ("Heavy snowfall", "snow"),
    77: ("Snow grains", "snow"),
    80: ("Slight rain showers", "rain"),
    81: ("Moderate rain showers", "rain"),
    82: ("Violent rain showers", "rain"),
    85: ("Slight snow showers", "snow"),
    86: ("Heavy snow showers", "snow"),
    95: ("Thunderstorm", "rain"),
    96: ("Thunderstorm with slight hail", "rain"),
    99: ("Thunderstorm with heavy hail", "rain"),
}

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

_client: Optional[httpx.Client] = None


def set_client(client: Optional[httpx.Client]) -> None:
    """Inject a mock HTTP client for testing."""
    global _client
    _client = client


def _get_client() -> httpx.Client:
    return _client or httpx.Client(timeout=15.0)


def geocode(city_name: str) -> Optional[GeocodingResult]:
    """Look up a city name and return its coordinates.

    Returns None if the city cannot be found.
    """
    client = _get_client()
    params = {
        "name": city_name,
        "count": 1,
        "language": "en",
        "format": "json",
    }
    try:
        resp = client.get(GEOCODING_URL, params=params)
        resp.raise_for_status()
        data = resp.json()
    except (httpx.HTTPError, ValueError) as e:
        raise RuntimeError(f"Geocoding failed: {e}") from e

    results = data.get("results")
    if not results:
        return None

    r = results[0]
    return GeocodingResult(
        name=r.get("name", city_name),
        latitude=r["latitude"],
        longitude=r["longitude"],
        country=r.get("country", ""),
        admin1=r.get("admin1", ""),
    )


def fetch_weather(lat: float, lon: float) -> WeatherData:
    """Fetch current weather from Open-Meteo.

    Uses the 'current' parameter set for all needed weather variables.
    """
    client = _get_client()
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": (
            "temperature_2m,apparent_temperature,relative_humidity_2m,"
            "precipitation,rain,showers,snowfall,weather_code,"
            "cloud_cover,wind_speed_10m,uv_index"
        ),
        "timezone": "auto",
    }
    try:
        resp = client.get(FORECAST_URL, params=params)
        resp.raise_for_status()
        data = resp.json()
    except (httpx.HTTPError, ValueError) as e:
        raise RuntimeError(f"Weather fetch failed: {e}") from e

    current = data.get("current", {})
    if not current:
        raise RuntimeError("No current weather data in API response")

    weather_code = current.get("weather_code", 0)
    precip_type = WMO_CODES.get(weather_code, ("Unknown", "none"))[1]
    rain_mm = current.get("rain", 0) or 0
    showers_mm = current.get("showers", 0) or 0
    snowfall_mm = current.get("snowfall", 0) or 0
    total_precip = current.get("precipitation", 0) or (rain_mm + showers_mm + snowfall_mm)

    return WeatherData(
        temperature_c=current["temperature_2m"],
        apparent_temperature_c=current["apparent_temperature"],
        humidity_pct=current["relative_humidity_2m"],
        precipitation_mm=total_precip,
        weather_code=weather_code,
        cloud_cover_pct=current["cloud_cover"],
        wind_speed_kmh=current["wind_speed_10m"],
        uv_index=current["uv_index"],
        is_rain=precip_type == "rain" or total_precip > 0,
        is_snow=precip_type == "snow" or snowfall_mm > 0,
        is_precipitation=precip_type != "none" or total_precip > 0,
    )


def weather_description(code: int) -> str:
    """Return human-readable description of a WMO weather code."""
    return WMO_CODES.get(code, ("Unknown", "none"))[0]
