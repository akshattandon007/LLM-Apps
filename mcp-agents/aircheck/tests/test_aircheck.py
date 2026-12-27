#!/usr/bin/env python3
"""Tests for the AirCheck MCP server."""

import pytest
from aircheck import (
    _activity_recommendation,
    _aqi_category,
    _eu_aqi_category,
    _format_day,
    _health_advisory,
    _pm10_level,
    _pm25_level,
)

# ── Helpers ──────────────────────────────────────────────


def _network_available() -> bool:
    """Quick check if external HTTP is reachable."""
    import socket

    try:
        socket.create_connection(("8.8.8.8", 53), timeout=2)
        return True
    except (TimeoutError, OSError):
        return False


network = pytest.mark.skipif(not _network_available(), reason="Network unavailable")


# ── Unit Tests ───────────────────────────────────────────


class TestAQICategories:
    """AQI category classification."""

    def test_good(self):
        assert "Good" in _aqi_category(0)
        assert "Good" in _aqi_category(25)
        assert "Good" in _aqi_category(50)

    def test_moderate(self):
        assert "Moderate" in _aqi_category(51)
        assert "Moderate" in _aqi_category(75)
        assert "Moderate" in _aqi_category(100)

    def test_unhealthy_sensitive(self):
        assert "Unhealthy for Sensitive Groups" in _aqi_category(101)
        assert "Unhealthy for Sensitive Groups" in _aqi_category(150)

    def test_unhealthy(self):
        assert "Unhealthy" in _aqi_category(151)
        assert "Unhealthy" in _aqi_category(200)

    def test_very_unhealthy(self):
        assert "Very Unhealthy" in _aqi_category(201)
        assert "Very Unhealthy" in _aqi_category(300)

    def test_hazardous(self):
        assert "Hazardous" in _aqi_category(301)
        assert "Hazardous" in _aqi_category(500)


class TestEuropeanAQI:
    """European AQI categories."""

    def test_very_low(self):
        assert "Very Low" in _eu_aqi_category(0)
        assert "Very Low" in _eu_aqi_category(20)

    def test_low(self):
        assert "Low" in _eu_aqi_category(21)
        assert "Low" in _eu_aqi_category(40)

    def test_medium(self):
        assert "Medium" in _eu_aqi_category(41)
        assert "Medium" in _eu_aqi_category(60)

    def test_high(self):
        assert "High" in _eu_aqi_category(61)
        assert "High" in _eu_aqi_category(80)

    def test_very_high(self):
        assert "Very High" in _eu_aqi_category(81)
        assert "Very High" in _eu_aqi_category(100)


class TestPM25Levels:
    """PM2.5 concentration levels."""

    def test_excellent(self):
        assert "Excellent" in _pm25_level(0)
        assert "Excellent" in _pm25_level(5)

    def test_fair(self):
        assert "Fair" in _pm25_level(6)
        assert "Fair" in _pm25_level(15)

    def test_poor(self):
        assert "Poor" in _pm25_level(16)
        assert "Poor" in _pm25_level(35)

    def test_very_poor(self):
        assert "Very Poor" in _pm25_level(36)
        assert "Very Poor" in _pm25_level(100)


class TestPM10Levels:
    """PM10 concentration levels."""

    def test_excellent(self):
        assert "Excellent" in _pm10_level(0)
        assert "Excellent" in _pm10_level(15)

    def test_fair(self):
        assert "Fair" in _pm10_level(16)
        assert "Fair" in _pm10_level(45)

    def test_poor(self):
        assert "Poor" in _pm10_level(46)
        assert "Poor" in _pm10_level(100)

    def test_very_poor(self):
        assert "Very Poor" in _pm10_level(101)
        assert "Very Poor" in _pm10_level(500)


class TestHealthAdvisory:
    """Health advisory generation."""

    def test_good(self):
        adv = _health_advisory(25)
        assert "little or no health risk" in adv.lower()

    def test_moderate(self):
        adv = _health_advisory(75)
        assert "unusually sensitive" in adv.lower()

    def test_unhealthy_sensitive(self):
        adv = _health_advisory(125)
        assert "sensitive groups" in adv.lower()

    def test_unhealthy(self):
        adv = _health_advisory(175)
        assert "everyone" in adv.lower()
        assert "limit" in adv.lower()

    def test_very_unhealthy(self):
        adv = _health_advisory(250)
        assert "indoors" in adv.lower()
        assert "avoid" in adv.lower()

    def test_hazardous(self):
        adv = _health_advisory(350)
        assert "emergency" in adv.lower()
        assert "stay indoors" in adv.lower()


class TestActivityRecommendations:
    """Activity-specific safety recommendations."""

    def test_good_air(self):
        rec = _activity_recommendation(25, "running")
        assert rec["verdict"] == "✅ Safe"

    def test_sensitive_at_moderate(self):
        rec = _activity_recommendation(75, "sensitive")
        assert "Caution" in rec["verdict"]

    def test_sensitive_at_unhealthy(self):
        rec = _activity_recommendation(125, "sensitive")
        assert "Avoid" in rec["verdict"]

    def test_unhealthy_for_all(self):
        rec = _activity_recommendation(175, "running")
        assert "Avoid" in rec["verdict"]

    def test_hazardous(self):
        rec = _activity_recommendation(350, "walking")
        assert "Do Not Go Out" in rec["verdict"]


class TestDayFormatting:
    """Date formatting."""

    def test_today(self):
        from datetime import datetime

        today = datetime.now().strftime("%Y-%m-%d")
        assert _format_day(today) == "Today"

    def test_tomorrow(self):
        from datetime import datetime, timedelta

        tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
        assert _format_day(tomorrow) == "Tomorrow"

    def test_fallback(self):
        result = _format_day("invalid-date")
        assert result == "invalid-date"


class TestHourlyAggregation:
    """Hourly-to-daily aggregation."""

    def test_single_day_aggregation(self):
        from aircheck import _aggregate_hourly_to_daily

        hourly = {
            "time": [
                "2026-12-11T00:00",
                "2026-12-11T06:00",
                "2026-12-11T12:00",
                "2026-12-11T18:00",
            ],
            "us_aqi": [30, 50, 80, 45],
            "european_aqi": [20, 35, 55, 30],
            "pm2_5": [5.0, 8.0, 12.0, 6.0],
            "pm10": [10.0, 15.0, 22.0, 12.0],
        }
        result = _aggregate_hourly_to_daily(hourly)
        assert len(result) == 1
        assert result[0]["us_aqi_max"] == 80
        assert result[0]["eu_aqi_max"] == 55
        assert result[0]["pm25_max"] == 12.0
        assert result[0]["pm10_max"] == 22.0

    def test_multi_day_aggregation(self):
        from aircheck import _aggregate_hourly_to_daily

        hourly = {
            "time": [
                "2026-12-11T00:00",
                "2026-12-11T12:00",
                "2026-12-12T00:00",
                "2026-12-12T12:00",
            ],
            "us_aqi": [30, 80, 20, 60],
            "european_aqi": [20, 55, 15, 40],
            "pm2_5": [5.0, 12.0, 3.0, 8.0],
            "pm10": [10.0, 22.0, 6.0, 15.0],
        }
        result = _aggregate_hourly_to_daily(hourly)
        assert len(result) == 2
        assert result[0]["us_aqi_max"] == 80
        assert result[1]["us_aqi_max"] == 60

    def test_empty_hourly(self):
        from aircheck import _aggregate_hourly_to_daily

        assert _aggregate_hourly_to_daily({}) == []
        assert _aggregate_hourly_to_daily({"time": []}) == []

    def test_none_values_skipped(self):
        from aircheck import _aggregate_hourly_to_daily

        hourly = {
            "time": ["2026-12-11T00:00", "2026-12-11T06:00"],
            "us_aqi": [50, None],
            "european_aqi": [30, 40],
            "pm2_5": [None, 10.0],
            "pm10": [15.0, 20.0],
        }
        result = _aggregate_hourly_to_daily(hourly)
        assert len(result) == 1
        assert result[0]["us_aqi_max"] == 50
        assert result[0]["eu_aqi_max"] == 40
        assert result[0]["pm25_max"] == 10.0
        assert result[0]["pm10_max"] == 20.0


class TestClientModule:
    """API client structure tests."""

    def test_client_imports(self):
        from aircheck.client import fetch_air_quality, fetch_air_quality_forecast

        assert callable(fetch_air_quality)
        assert callable(fetch_air_quality_forecast)

    def test_base_url(self):
        from aircheck.client import BASE_URL

        assert "open-meteo.com" in BASE_URL
        assert "air-quality" in BASE_URL


# ── Integration Tests ────────────────────────────────────


class TestRealAPI:
    """Real API integration tests (skip if offline)."""

    @pytest.mark.asyncio
    @network
    async def test_fetch_current_nyc(self):
        from aircheck.client import fetch_air_quality

        data = await fetch_air_quality(40.71, -74.01)
        assert "current" in data
        current = data["current"]
        assert "us_aqi" in current
        assert "pm2_5" in current
        assert "european_aqi" in current

    @pytest.mark.asyncio
    @network
    async def test_fetch_current_london(self):
        from aircheck.client import fetch_air_quality

        data = await fetch_air_quality(51.51, -0.13)
        assert "current" in data
        assert data["current"].get("us_aqi") is not None

    @pytest.mark.asyncio
    @network
    async def test_fetch_forecast_nyc(self):
        from aircheck.client import fetch_air_quality_forecast

        data = await fetch_air_quality_forecast(40.71, -74.01)
        assert "hourly" in data
        hourly = data["hourly"]
        assert "time" in hourly
        assert len(hourly["time"]) >= 1
        assert "us_aqi" in hourly

    @pytest.mark.asyncio
    @network
    async def test_fetch_current_tokyo(self):
        from aircheck.client import fetch_air_quality

        data = await fetch_air_quality(35.68, 139.69)
        assert "current" in data
        assert data["current"].get("us_aqi") is not None
