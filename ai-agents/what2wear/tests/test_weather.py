"""Tests for What2Wear weather module."""

from unittest.mock import MagicMock

import httpx
import pytest

from what2wear.models import WeatherData
from what2wear.weather import (
    WMO_CODES,
    _get_client,
    fetch_weather,
    geocode,
    set_client,
    weather_description,
)


def test_weather_description_known_code():
    """Known WMO codes return the correct description."""
    assert "Clear sky" in weather_description(0)
    assert "Overcast" in weather_description(3)
    assert "Heavy rain" in weather_description(65)
    assert "Foggy" in weather_description(45)


def test_weather_description_unknown_code():
    """Unknown WMO code returns 'Unknown'."""
    assert weather_description(999) == "Unknown"


def test_geocode_success():
    """Geocoding returns a result for a known city."""
    mock_resp = MagicMock(spec=httpx.Response)
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "results": [
            {
                "name": "London",
                "latitude": 51.5074,
                "longitude": -0.1278,
                "country": "United Kingdom",
                "admin1": "England",
            }
        ]
    }

    mock_client = MagicMock(spec=httpx.Client)
    mock_client.get.return_value = mock_resp
    set_client(mock_client)

    try:
        result = geocode("London")
        assert result is not None
        assert result.name == "London"
        assert abs(result.latitude - 51.5074) < 0.01
        assert abs(result.longitude - (-0.1278)) < 0.01
        assert result.country == "United Kingdom"
    finally:
        set_client(None)


def test_geocode_not_found():
    """Geocoding returns None for an unknown city."""
    mock_resp = MagicMock(spec=httpx.Response)
    mock_resp.status_code = 200
    mock_resp.json.return_value = {}

    mock_client = MagicMock(spec=httpx.Client)
    mock_client.get.return_value = mock_resp
    set_client(mock_client)

    try:
        result = geocode("FictionalCityXYZ123")
        assert result is None
    finally:
        set_client(None)


def test_fetch_weather_success():
    """Weather fetch returns a WeatherData with the right fields."""
    mock_resp = MagicMock(spec=httpx.Response)
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "current": {
            "temperature_2m": 15.0,
            "apparent_temperature": 13.5,
            "relative_humidity_2m": 72,
            "precipitation": 0.0,
            "rain": 0.0,
            "showers": 0.0,
            "snowfall": 0.0,
            "weather_code": 2,
            "cloud_cover": 60,
            "wind_speed_10m": 15.0,
            "uv_index": 3.5,
        }
    }

    mock_client = MagicMock(spec=httpx.Client)
    mock_client.get.return_value = mock_resp
    set_client(mock_client)

    try:
        weather = fetch_weather(51.5, -0.12)
        assert isinstance(weather, WeatherData)
        assert abs(weather.temperature_c - 15.0) < 0.1
        assert abs(weather.humidity_pct - 72) < 0.1
        assert weather.weather_code == 2
        assert not weather.is_rain
        assert not weather.is_snow
    finally:
        set_client(None)


def test_fetch_weather_precipitation():
    """Rain triggers is_rain flag."""
    mock_resp = MagicMock(spec=httpx.Response)
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "current": {
            "temperature_2m": 8.0,
            "apparent_temperature": 5.0,
            "relative_humidity_2m": 90,
            "precipitation": 3.5,
            "rain": 3.0,
            "showers": 0.5,
            "snowfall": 0.0,
            "weather_code": 61,
            "cloud_cover": 100,
            "wind_speed_10m": 20.0,
            "uv_index": 0.5,
        }
    }

    mock_client = MagicMock(spec=httpx.Client)
    mock_client.get.return_value = mock_resp
    set_client(mock_client)

    try:
        weather = fetch_weather(48.85, 2.35)
        assert weather.is_rain
        assert weather.is_precipitation
        assert weather.precipitation_mm > 0
    finally:
        set_client(None)


def test_fetch_weather_empty_current():
    """Missing current data raises RuntimeError."""
    mock_resp = MagicMock(spec=httpx.Response)
    mock_resp.status_code = 200
    mock_resp.json.return_value = {}

    mock_client = MagicMock(spec=httpx.Client)
    mock_client.get.return_value = mock_resp
    set_client(mock_client)

    try:
        with pytest.raises(RuntimeError, match="No current weather data"):
            fetch_weather(0, 0)
    finally:
        set_client(None)
