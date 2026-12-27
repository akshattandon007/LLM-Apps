#!/usr/bin/env python3
"""AirCheck — An MCP server for real-time air quality monitoring and health advisories.

Connects to the free Open-Meteo Air Quality API. No API key required.
Get current AQI, pollutant levels (PM2.5, PM10, O3, NO2, CO, SO2),
and health recommendations for any location on Earth.
"""

from mcp.server.fastmcp import FastMCP

from . import client  # Open-Meteo AQ API client

mcp = FastMCP(
    name="AirCheck MCP Server",
    instructions=(
        "Get real-time air quality data for any location using Open-Meteo's free Air Quality API. "
        "No API key required. Returns AQI (US & European), pollutant concentrations, "
        "and plain-English health advisories. Tell users to start with `get_current_air_quality` "
        "with a city name or lat/lon coordinates."
    ),
    dependencies=["httpx"],
)


@mcp.tool(
    name="get_current_air_quality",
    description="Get current air quality data for a location. Returns US AQI, European AQI, and "
    "concentrations for PM2.5, PM10, Ozone, NO2, CO, and SO2. "
    "Includes a plain-English health advisory based on US AQI levels.",
)
async def get_current_air_quality(
    latitude: float,
    longitude: float,
    location_name: str | None = None,
) -> str:
    """Fetch real-time air quality for a given location.

    Args:
        latitude: Latitude (e.g. 40.71 for NYC).
        longitude: Longitude (e.g. -74.01 for NYC).
        location_name: Optional human-readable name for the location (e.g. "New York City").  # noqa: E501

    """
    try:
        data = await client.fetch_air_quality(latitude, longitude)
    except Exception as e:  # ruff: ignore[catch-exception-or-base-exception]  # noqa: BLE001
        return f"Error fetching air quality data: {e}"

    current = data.get("current", {})
    if not current:
        return "No current air quality data available for this location."

    name = location_name or f"{latitude:.4f}, {longitude:.4f}"
    us_aqi = current.get("us_aqi")
    eu_aqi = current.get("european_aqi")
    pm25 = current.get("pm2_5")
    pm10 = current.get("pm10")
    ozone = current.get("ozone")
    no2 = current.get("nitrogen_dioxide")
    co = current.get("carbon_monoxide")
    so2 = current.get("sulphur_dioxide")

    lines = [f"## 🌬️ Air Quality — {name}"]
    lines.append(f"Data as of: {current.get('time', 'recent')}\n")

    # AQI section
    lines.append("### Air Quality Index (AQI)")
    if us_aqi is not None:
        category = _aqi_category(us_aqi)
        lines.append(f"- **US AQI:** {us_aqi} — {category}")
    if eu_aqi is not None:
        eu_cat = _eu_aqi_category(eu_aqi)
        lines.append(f"- **European AQI:** {eu_aqi} — {eu_cat}")
    lines.append("")

    # Pollutants section
    lines.append("### Pollutant Concentrations")
    if pm25 is not None:
        lines.append(
            f"- **PM2.5 (Fine Particles):** {pm25:.1f} µg/m³ — {_pm25_level(pm25)}"
        )
    if pm10 is not None:
        lines.append(
            f"- **PM10 (Coarse Particles):** {pm10:.1f} µg/m³ — {_pm10_level(pm10)}"
        )
    if ozone is not None:
        lines.append(
            f"- **Ozone (O₃):** {ozone:.1f} µg/m³"
            if ozone > 0
            else "- **Ozone (O₃):** Not available"
        )
    if no2 is not None:
        lines.append(f"- **Nitrogen Dioxide (NO₂):** {no2:.1f} µg/m³")
    if so2 is not None:
        lines.append(f"- **Sulphur Dioxide (SO₂):** {so2:.1f} µg/m³")
    if co is not None:
        lines.append(f"- **Carbon Monoxide (CO):** {co:.1f} µg/m³")
    lines.append("")

    # Health advisory
    lines.append("### 🏥 Health Advisory")
    if us_aqi is not None:
        lines.append(_health_advisory(us_aqi))
    else:
        lines.append("Health advisory not available (US AQI data unavailable).")

    return "\n".join(lines)


@mcp.tool(
    name="get_air_quality_forecast",
    description="Get a 5-day air quality forecast for a location. Returns daily US AQI and key "
    "pollutant levels for each day. Helps with planning outdoor activities.",
)
async def get_air_quality_forecast(
    latitude: float,
    longitude: float,
    location_name: str | None = None,
) -> str:
    """Fetch a 5-day air quality forecast for a location.

    The Open-Meteo AQ API returns hourly data; this function aggregates
    hourly values into daily summaries (max AQI, max pollutant levels).

    Args:
        latitude: Latitude (e.g. 40.71 for NYC).
        longitude: Longitude (e.g. -74.01 for NYC).
        location_name: Optional human-readable name (e.g. "New York City").

    """
    try:
        data = await client.fetch_air_quality_forecast(latitude, longitude)
    except Exception as e:  # ruff: ignore[catch-exception-or-base-exception]  # noqa: BLE001
        return f"Error fetching air quality forecast: {e}"

    hourly = data.get("hourly", {})
    if not hourly or not hourly.get("time"):
        return "No forecast data available for this location."

    name = location_name or f"{latitude:.4f}, {longitude:.4f}"
    lines = [f"## 🌬️ Air Quality Forecast — {name}\n"]

    # Aggregate hourly data into daily summaries
    daily_summary = _aggregate_hourly_to_daily(hourly)

    for day_info in daily_summary:
        lines.append(f"### {day_info['label']}")
        if day_info["us_aqi_max"] is not None:
            cat = _aqi_category(day_info["us_aqi_max"])
            lines.append(f"- **Max US AQI:** {day_info['us_aqi_max']} ({cat})")
        if day_info["eu_aqi_max"] is not None:
            lines.append(f"- **Max European AQI:** {day_info['eu_aqi_max']}")
        if day_info["pm25_max"] is not None:
            lines.append(f"- **PM2.5 max:** {day_info['pm25_max']:.1f} µg/m³")
        if day_info["pm10_max"] is not None:
            lines.append(f"- **PM10 max:** {day_info['pm10_max']:.1f} µg/m³")
        lines.append("")

    lines.extend(
        ("---", "_Forecast based on Open-Meteo CAMS atmospheric composition model._")
    )
    return "\n".join(lines)


@mcp.tool(
    name="check_activity_safety",
    description="Check whether outdoor activities are safe based on current air quality. "
    "Takes a location and activity type; returns a recommendation with reasoning.",
)
async def check_activity_safety(
    latitude: float,
    longitude: float,
    activity: str,
) -> str:
    """Get a safety recommendation for outdoor activities based on current air quality.

    Args:
        latitude: Latitude.
        longitude: Longitude.
        activity: Type of activity — "walking", "running", "cycling", "children_play",
                  "outdoor_work", "sports", "sensitive" (for elderly/kids/respiratory conditions).  # noqa: E501

    """
    try:
        data = await client.fetch_air_quality(latitude, longitude)
    except Exception as e:  # ruff: ignore[catch-exception-or-base-exception]  # noqa: BLE001
        return f"Error fetching air quality data: {e}"

    current = data.get("current", {})
    us_aqi = current.get("us_aqi")
    if us_aqi is None:
        return "Could not determine AQI for this location."

    activity_labels = {
        "walking": "🚶 Walking",
        "running": "🏃 Running",
        "cycling": "🚴 Cycling",
        "children_play": "🧒 Children playing outdoors",
        "outdoor_work": "🔧 Outdoor work",
        "sports": "⚽ Outdoor sports",
        "sensitive": "💊 Sensitive groups (elderly, children, respiratory conditions)",
    }
    label = activity_labels.get(activity.lower(), f"'{activity}'")

    rec = _activity_recommendation(us_aqi, activity)
    name = f"{latitude:.4f}, {longitude:.4f}"

    return (
        f"## 🏥 Activity Safety — {name}\n\n"
        f"**Activity:** {label}\n"
        f"**Current US AQI:** {us_aqi} ({_aqi_category(us_aqi)})\n\n"
        f"### Recommendation: {rec['verdict']}\n\n"
        f"{rec['detail']}"
    )


# ── Helpers ────────────────────────────────────────────────


def _aqi_category(us_aqi: float) -> str:
    """Convert US AQI to descriptive category."""
    if us_aqi <= 50:
        return "✅ Good"
    if us_aqi <= 100:
        return "⚠️ Moderate"
    if us_aqi <= 150:
        return "⚠️⚠️ Unhealthy for Sensitive Groups"
    if us_aqi <= 200:
        return "🔴 Unhealthy"
    if us_aqi <= 300:
        return "🔴🔴 Very Unhealthy"
    return "☠️ Hazardous"


def _eu_aqi_category(eaqi: float) -> str:
    """Convert European AQI to descriptive category."""
    if eaqi <= 20:
        return "Very Low"
    if eaqi <= 40:
        return "Low"
    if eaqi <= 60:
        return "Medium"
    if eaqi <= 80:
        return "High"
    return "Very High"


def _pm25_level(ugm3: float) -> str:
    """PM2.5 level description (WHO guidelines)."""
    if ugm3 <= 5:
        return "✅ Excellent"
    if ugm3 <= 15:
        return "⚠️ Fair"
    if ugm3 <= 35:
        return "⚠️⚠️ Poor"
    return "🔴 Very Poor"


def _pm10_level(ugm3: float) -> str:
    """PM10 level description (WHO guidelines)."""
    if ugm3 <= 15:
        return "✅ Excellent"
    if ugm3 <= 45:
        return "⚠️ Fair"
    if ugm3 <= 100:
        return "⚠️⚠️ Poor"
    return "🔴 Very Poor"


def _health_advisory(us_aqi: float) -> str:
    """Generate a plain-English health advisory."""
    if us_aqi <= 50:
        return (
            "Air quality is satisfactory and poses little or no health risk. "
            "Enjoy outdoor activities normally."
        )
    if us_aqi <= 100:
        return (
            "Air quality is acceptable. However, for a small number of people "
            "who are unusually sensitive to air pollution, consider limiting "
            "prolonged outdoor exertion."
        )
    if us_aqi <= 150:
        return (
            "Members of sensitive groups (children, elderly, people with respiratory "
            "or heart conditions) should reduce prolonged or heavy outdoor exertion. "
            "Everyone else is less likely to be affected."
        )
    if us_aqi <= 200:
        return (
            "Everyone should limit prolonged outdoor exertion. Sensitive groups "
            "should avoid outdoor activities. Consider wearing a mask if you must "
            "be outside for extended periods."
        )
    if us_aqi <= 300:
        return (
            "Avoid all outdoor physical activities. Sensitive groups should remain "
            "indoors. Everyone else should significantly limit outdoor exertion. "
            "Keep windows closed and run air purifiers if available."
        )
    return (
        "HEALTH EMERGENCY — Everyone should stay indoors with windows closed. "
        "Avoid any outdoor activity. Use air purifiers and N95 masks if you must "
        "go outside. Check local emergency alerts."
    )


def _activity_recommendation(us_aqi: float, activity: str) -> dict:
    """Generate activity-specific safety recommendation."""
    act = activity.lower()

    # Sensitive groups are more cautious
    is_sensitive = act == "sensitive"

    if us_aqi <= 50:
        return {
            "verdict": "✅ Safe",
            "detail": "Air quality is good. No restrictions on this activity.",
        }

    if us_aqi <= 100:
        if is_sensitive:
            return {
                "verdict": "⚠️ Caution",
                "detail": "Consider reducing time spent on this activity if you're sensitive to air pollution.",
            }
        return {
            "verdict": "✅ Generally Safe",
            "detail": "Air quality is moderate. Most people can continue normally, but watch for symptoms.",
        }

    if us_aqi <= 150:
        if is_sensitive:
            return {
                "verdict": "⚠️ Avoid",
                "detail": "Avoid this activity. Air quality is unhealthy for sensitive groups.",
            }
        return {
            "verdict": "⚠️ Limit",
            "detail": "Reduce duration and intensity. Take frequent breaks indoors.",
        }

    if us_aqi <= 200:
        return {
            "verdict": "🔴 Avoid",
            "detail": "Avoid this activity entirely. Air quality is unhealthy for everyone.",
        }

    return {
        "verdict": "☠️ Do Not Go Out",
        "detail": "Stay indoors. This is a health emergency level.",
    }


def _format_day(iso_date: str) -> str:
    """Format ISO date string to a human-readable day label."""
    from datetime import datetime

    try:
        dt = datetime.fromisoformat(iso_date)
        today = datetime.now()
        diff = (dt.date() - today.date()).days
        if diff == 0:
            return "Today"
        if diff == 1:
            return "Tomorrow"
        if diff == 2:
            return "Day After Tomorrow"
        return dt.strftime("%A, %b %d")
    except (ValueError, TypeError):
        return iso_date


def _aggregate_hourly_to_daily(hourly: dict) -> list[dict]:
    """Aggregate hourly AQ forecast data into daily summaries.

    Open-Meteo returns hourly data. This function groups hourly timestamps
    by calendar day and computes max values for AQI and pollutants.

    Args:
        hourly: The hourly dict from Open-Meteo response, with "time" array
                and variable arrays (us_aqi, european_aqi, pm2_5, pm10).

    Returns:
        List of dicts, one per day: {label, us_aqi_max, eu_aqi_max, pm25_max, pm10_max}

    """
    from datetime import datetime

    times = hourly.get("time", [])
    us_aqi = hourly.get("us_aqi", [])
    eu_aqi = hourly.get("european_aqi", [])
    pm25 = hourly.get("pm2_5", [])
    pm10 = hourly.get("pm10", [])

    if not times:
        return []

    # Group by date
    daily_buckets: dict[str, dict] = {}
    for i, t_str in enumerate(times):
        try:
            dt = datetime.fromisoformat(t_str)
            day_key = dt.strftime("%Y-%m-%d")
        except (ValueError, TypeError):
            continue

        if day_key not in daily_buckets:
            daily_buckets[day_key] = {
                "date": day_key,
                "us_aqi_max": None,
                "eu_aqi_max": None,
                "pm25_max": None,
                "pm10_max": None,
            }

        bucket = daily_buckets[day_key]

        if i < len(us_aqi) and us_aqi[i] is not None:
            val = us_aqi[i]
            if bucket["us_aqi_max"] is None or val > bucket["us_aqi_max"]:
                bucket["us_aqi_max"] = val

        if i < len(eu_aqi) and eu_aqi[i] is not None:
            val = eu_aqi[i]
            if bucket["eu_aqi_max"] is None or val > bucket["eu_aqi_max"]:
                bucket["eu_aqi_max"] = val

        if i < len(pm25) and pm25[i] is not None:
            val = pm25[i]
            if bucket["pm25_max"] is None or val > bucket["pm25_max"]:
                bucket["pm25_max"] = val

        if i < len(pm10) and pm10[i] is not None:
            val = pm10[i]
            if bucket["pm10_max"] is None or val > bucket["pm10_max"]:
                bucket["pm10_max"] = val

    # Sort by date and format labels
    result = []
    for key in sorted(daily_buckets.keys()):
        bucket = daily_buckets[key]
        bucket["label"] = _format_day(key)
        result.append(bucket)

    return result


def main():
    """Run the MCP server over stdio."""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
