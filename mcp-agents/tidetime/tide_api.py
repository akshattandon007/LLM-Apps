"""NOAA Tides & Currents API client.

Documentation: https://api.tidesandcurrents.noaa.gov/api/prod/
Free, no API key required, no rate limit on reasonable use.
"""

from datetime import date, timedelta
from typing import Any

import httpx

BASE_URL = "https://api.tidesandcurrents.noaa.gov/api/prod/datagetter"

# Standard datums used by NOAA
DATUMS = {
    "MLLW": "Mean Lower Low Water (standard for tide predictions)",
    "MSL": "Mean Sea Level",
    "MHW": "Mean High Water",
    "STND": "Station Datum",
    "NAVD88": "North American Vertical Datum of 1988",
}

UNITS = {
    "english": "feet",
    "metric": "meters",
}

TIME_ZONES = {
    "gmt": "Greenwich Mean Time",
    "lst": "Local Standard Time",
    "lst_ldt": "Local Standard/Local Daylight Time (auto)",
}


async def fetch_tide_predictions(
    station_id: str,
    begin_date: date,
    end_date: date | None = None,
    datum: str = "MLLW",
    units: str = "english",
    time_zone: str = "lst_ldt",
    interval: str = "hilo",
) -> list[dict[str, Any]]:
    """Fetch tide predictions from NOAA.

    Args:
        station_id: NOAA station ID (e.g. "8443970" for Boston).
        begin_date: Start date.
        end_date: End date (defaults to begin_date + 1 day if None).
        datum: Vertical datum (MLLW, MSL, MHW, STND, NAVD88).
        units: "english" (feet) or "metric" (meters).
        time_zone: "gmt", "lst", or "lst_ldt".
        interval: "hilo" (high/low predictions) or "6" (6-minute data).

    Returns:
        List of tide events with time, type (H/L), and predicted level.

    """
    if end_date is None:
        end_date = begin_date + timedelta(days=1)

    params = {
        "station": station_id,
        "product": "predictions",
        "datum": datum,
        "units": units,
        "time_zone": time_zone,
        "format": "json",
        "interval": interval,
        "begin_date": begin_date.strftime("%Y%m%d"),
        "end_date": end_date.strftime("%Y%m%d"),
    }

    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.get(BASE_URL, params=params)
        response.raise_for_status()
        data = response.json()

    predictions = data.get("predictions", [])
    return predictions


async def fetch_current_water_level(
    station_id: str,
    datum: str = "MLLW",
    units: str = "english",
    time_zone: str = "lst_ldt",
) -> dict[str, Any] | None:
    """Fetch the latest observed water level at a station.

    Args:
        station_id: NOAA station ID.
        datum: Vertical datum.
        units: "english" or "metric".
        time_zone: Time zone for the timestamp.

    Returns:
        Latest water level reading, or None if unavailable.

    """
    date.today()
    params = {
        "station": station_id,
        "product": "water_level",
        "datum": datum,
        "units": units,
        "time_zone": time_zone,
        "format": "json",
        "date": "latest",
        "interval": "h",
    }

    async with httpx.AsyncClient(timeout=15.0) as client:
        try:
            response = await client.get(BASE_URL, params=params)
            response.raise_for_status()
            data = response.json()
            levels = data.get("data", [])
            if levels:
                return levels[-1]  # Most recent reading
        except Exception:  # ruff: ignore[catch-exception-or-base-exception]  # noqa: BLE001
            return None
    return None


def format_tide_prediction(prediction: dict[str, Any]) -> str:
    """Format a single tide prediction for display."""
    time_str = prediction.get("t", "?")
    tide_type = "🌊 High" if prediction.get("type") == "H" else "⬇️  Low"
    level = prediction.get("v", "?")
    return f"{tide_type} tide at {time_str} — {level} ft"


def summarize_tide_day(predictions: list[dict[str, Any]]) -> dict[str, Any]:
    """Summarize a day's tide predictions: highs, lows, and range.
    Returns dict with summary info.
    """
    highs = [p for p in predictions if p.get("type") == "H"]
    lows = [p for p in predictions if p.get("type") == "L"]

    range_val = None
    if highs and lows:
        max_high = max(float(p["v"]) for p in highs)
        min_low = min(float(p["v"]) for p in lows)
        range_val = round(max_high - min_low, 2)

    return {
        "high_tides": highs,
        "low_tides": lows,
        "num_highs": len(highs),
        "num_lows": len(lows),
        "range_ft": range_val,
    }
