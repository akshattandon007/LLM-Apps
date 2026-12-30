"""Tests for the Weather Agent."""

from wanderplan.agents.weather import WeatherAgent, WEATHER_CODES


def test_weather_codes_have_conditions():
    """All weather codes should have a condition string."""
    for code, (condition, is_wet) in WEATHER_CODES.items():
        assert isinstance(condition, str)
        assert len(condition) > 0
        assert isinstance(is_wet, bool)


def test_wet_codes():
    """Verify certain codes are marked as wet."""
    assert WEATHER_CODES[61][1] is True  # slight rain
    assert WEATHER_CODES[95][1] is True  # thunderstorm
    assert WEATHER_CODES[0][1] is False  # clear sky


def test_parse_forecast():
    """Test parsing a mock Open-Meteo response."""
    agent = WeatherAgent()
    mock_data = {
        "hourly": {
            "time": [
                "2026-01-15T00:00", "2026-01-15T06:00", "2026-01-15T12:00",
                "2026-01-15T14:00", "2026-01-15T18:00",
            ],
            "temperature_2m": [2.0, 4.0, 8.0, 10.0, 6.0],
            "precipitation_probability": [10, 5, 30, 60, 20],
            "weather_code": [0, 1, 3, 61, 2],
            "wind_speed_10m": [5.0, 8.0, 12.0, 15.0, 10.0],
        }
    }

    forecast = agent._parse_forecast(mock_data, "2026-01-15")
    assert forecast.date == "2026-01-15"
    assert len(forecast.hourly) == 5
    assert forecast.hourly[0]["condition"] == "Clear sky"
    assert forecast.hourly[3]["is_wet"] is True  # rain code 61
    assert forecast.summary  # should have a temp range
