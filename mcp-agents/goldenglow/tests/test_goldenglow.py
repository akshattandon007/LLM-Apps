"""
Tests for Goldenglow MCP Agent — using real API calls (integration-style).
"""

import json
import sys
import os

# Allow import of server.py from parent dir
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from server import (
    get_sun_times,
    get_weather,
    get_outdoor_plan,
    parse_time,
    WEATHER_CODES,
    ACTIVITY_ADVICE,
)


class TestParseTime:
    def test_am_pm_format(self):
        result = parse_time("6:30:00 AM")
        assert result == "06:30"

    def test_pm_format(self):
        result = parse_time("7:45:00 PM")
        assert result == "19:45"

    def test_noon(self):
        result = parse_time("12:00:00 PM")
        assert result == "12:00"

    def test_midnight(self):
        result = parse_time("12:00:00 AM")
        assert result == "00:00"

    def test_iso_format(self):
        result = parse_time("2024-06-21T05:15")
        assert result == "05:15"

    def test_empty_returns_na(self):
        assert parse_time("") == "N/A"

    def test_none_returns_na(self):
        assert parse_time(None) == "N/A"


class TestGetSunTimes:
    def test_london_today(self):
        """Integration test: fetch sun times for London on today's date."""
        result = get_sun_times(51.5, -0.13)
        assert "error" not in result, result.get("error")
        assert result["sunrise"] != "N/A"
        assert result["sunset"] != "N/A"
        assert "golden_hour_morning" in result
        assert "golden_hour_evening" in result
        assert result["golden_hour_morning"]["duration_minutes"] > 0
        assert result["golden_hour_evening"]["duration_minutes"] > 0

    def test_tokyo_specific_date(self):
        """Integration test: fetch for Tokyo on June 21."""
        result = get_sun_times(35.7, 139.7, "2024-06-21")
        assert "error" not in result, result.get("error")
        assert result["sunrise"] != "N/A"
        assert result["sunset"] != "N/A"

    def test_sydney_summer(self):
        """Integration test: Sydney on Dec 25 (summer)."""
        result = get_sun_times(-33.9, 151.2, "2024-12-25")
        assert "error" not in result, result.get("error")
        assert result["day_length_hours"] > 12  # Longer days in summer

    def test_invalid_coords(self):
        """Test with out-of-range coordinates."""
        result = get_sun_times(100, 200)
        # API may still return something, but we should not crash
        assert isinstance(result, dict)


class TestGetWeather:
    def test_london_today(self):
        """Integration test: fetch weather for London."""
        result = get_weather(51.5, -0.13, 1)
        assert "error" not in result, result.get("error")
        assert "forecasts" in result
        assert len(result["forecasts"]) == 1
        f = result["forecasts"][0]
        assert "temp_max_c" in f
        assert "condition" in f
        assert "precipitation_chance_pct" in f

    def test_three_days(self):
        """Integration test: fetch 3-day forecast."""
        result = get_weather(48.9, 2.3, 3)
        assert "error" not in result
        assert len(result["forecasts"]) == 3

    def test_invalid_coords(self):
        """Should handle gracefully."""
        result = get_weather(200, 300, 1)
        # May error gracefully
        assert isinstance(result, dict)


class TestGetOutdoorPlan:
    def test_photography_plan(self):
        """Integration test: outdoor plan for photography."""
        result = get_outdoor_plan(51.5, -0.13, "today", "photography")
        assert "error" not in result, result.get("error")
        assert result["activity"] == "photography"
        assert "best_time" in result
        assert "sun_times" in result

    def test_gardening_plan(self):
        """Integration test: plan for gardening."""
        result = get_outdoor_plan(40.7, -74.0, "today", "gardening")
        assert "error" not in result
        assert "advice" in result
        assert "water" in result["advice"].lower() or "morning" in result["advice"].lower()

    def test_unknown_activity_falls_back(self):
        """Unknown activity should fall back to default."""
        result = get_outdoor_plan(51.5, -0.13, "today", "skydiving")
        assert "error" not in result
        assert result["activity"] == "skydiving"


class TestConstants:
    def test_weather_codes_have_common_values(self):
        assert 0 in WEATHER_CODES  # Clear sky
        assert 61 in WEATHER_CODES  # Rain
        assert 95 in WEATHER_CODES  # Thunderstorm

    def test_activity_advice_has_key_activities(self):
        assert "photography" in ACTIVITY_ADVICE
        assert "running" in ACTIVITY_ADVICE
        assert "gardening" in ACTIVITY_ADVICE
