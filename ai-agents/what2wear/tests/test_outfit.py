"""Tests for What2Wear outfit service (integration)."""

from unittest.mock import MagicMock

import httpx
import pytest
from what2wear.outfit import get_outfit_for_location
from what2wear.weather import set_client


def test_get_outfit_for_location_success():
    """Full pipeline: geocode → weather → outfit returns a dict."""
    # Mock the HTTP client for both geocode and weather calls
    geocode_resp = MagicMock(spec=httpx.Response)
    geocode_resp.status_code = 200
    geocode_resp.json.return_value = {
        "results": [
            {
                "name": "Tokyo",
                "latitude": 35.6762,
                "longitude": 139.6503,
                "country": "Japan",
                "admin1": "Tokyo",
            }
        ],
    }

    weather_resp = MagicMock(spec=httpx.Response)
    weather_resp.status_code = 200
    weather_resp.json.return_value = {
        "current": {
            "temperature_2m": 22.0,
            "apparent_temperature": 24.0,
            "relative_humidity_2m": 65,
            "precipitation": 0.0,
            "rain": 0.0,
            "showers": 0.0,
            "snowfall": 0.0,
            "weather_code": 2,
            "cloud_cover": 30,
            "wind_speed_10m": 8.0,
            "uv_index": 5.0,
        },
    }

    mock_client = MagicMock(spec=httpx.Client)
    # First call = geocode, second call = weather
    mock_client.get.side_effect = [geocode_resp, weather_resp]
    set_client(mock_client)

    try:
        result = get_outfit_for_location("Tokyo")
        assert result["location"] == "Tokyo, Tokyo"
        assert "top" in result
        assert "bottom" in result
        assert "footwear" in result
        assert result["source"] == "live"
    finally:
        set_client(None)


def test_get_outfit_for_location_not_found():
    """Unknown location raises RuntimeError."""
    geocode_resp = MagicMock(spec=httpx.Response)
    geocode_resp.status_code = 200
    geocode_resp.json.return_value = {}

    mock_client = MagicMock(spec=httpx.Client)
    mock_client.get.return_value = geocode_resp
    set_client(mock_client)

    try:
        with pytest.raises(RuntimeError, match="Could not find location"):
            get_outfit_for_location("FictionalCityXYZ")
    finally:
        set_client(None)
