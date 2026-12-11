#!/usr/bin/env python3
"""
aircheck/client.py — Open-Meteo Air Quality API client.

Fetches current and forecast air quality data from the free Open-Meteo API.
No API key required. Rate limit: ~10,000 calls/day for non-commercial use.

The API only supports hourly and current variables (no daily aggregates).
Forecast endpoints return hourly data; daily aggregation is done server-side.
"""

import httpx
from typing import Any

BASE_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"

# Current-hour pollutants available from Open-Meteo AQ API
CURRENT_PARAMS = (
    "european_aqi,us_aqi,pm2_5,pm10,ozone,nitrogen_dioxide,"
    "carbon_monoxide,sulphur_dioxide"
)

# Hourly variables for forecast — we aggregate these into daily max/avg
HOURLY_PARAMS = "us_aqi,european_aqi,pm2_5,pm10"


async def fetch_air_quality(latitude: float, longitude: float) -> dict[str, Any]:
    """
    Fetch current air quality data for a given lat/lon.

    Returns the full JSON response from Open-Meteo.
    """
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": CURRENT_PARAMS,
    }
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(
            BASE_URL,
            params=params,
            headers={"User-Agent": "AirCheck-MCP/1.0"},
        )
        resp.raise_for_status()
        return resp.json()


async def fetch_air_quality_forecast(
    latitude: float,
    longitude: float,
    forecast_days: int = 5,
) -> dict[str, Any]:
    """
    Fetch hourly air quality forecast for a given lat/lon.

    Returns the full JSON response. Hourly data is then aggregated
    into daily summaries by the caller.

    Args:
        latitude: WGS84 latitude.
        longitude: WGS84 longitude.
        forecast_days: Number of forecast days (1-7, default 5).
    """
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "hourly": HOURLY_PARAMS,
        "forecast_days": str(forecast_days),
    }
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(
            BASE_URL,
            params=params,
            headers={"User-Agent": "AirCheck-MCP/1.0"},
        )
        resp.raise_for_status()
        return resp.json()