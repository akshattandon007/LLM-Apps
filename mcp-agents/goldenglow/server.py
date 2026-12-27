"""Goldenglow MCP Agent — Golden Hour & Outdoor Planning Intelligence.

Exposes MCP tools for sunrise/sunset, golden hour windows, and weather
forecasts using free zero-auth APIs (Sunrise Sunset API + Open-Meteo).
"""

import json
import logging
from datetime import datetime, timedelta
from typing import Any

import requests
from mcp import types
from mcp.server import Server
from mcp.server.models import InitializationOptions

# ── Logging ──────────────────────────────────────────────────────────────
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("goldenglow")

# ── Constants ────────────────────────────────────────────────────────────
SUNRISE_SUNSET_URL = "https://api.sunrise-sunset.org/json"
OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"

WEATHER_CODES = {
    0: "Clear sky ☀️",
    1: "Mainly clear 🌤️",
    2: "Partly cloudy ⛅",
    3: "Overcast ☁️",
    45: "Fog 🌫️",
    48: "Depositing rime fog 🌫️",
    51: "Light drizzle 🌦️",
    53: "Moderate drizzle 🌦️",
    55: "Dense drizzle 🌧️",
    56: "Light freezing drizzle 🌧️",
    57: "Dense freezing drizzle 🌧️",
    61: "Slight rain 🌦️",
    63: "Moderate rain 🌧️",
    65: "Heavy rain 🌧️",
    66: "Light freezing rain 🌧️",
    67: "Heavy freezing rain 🌧️",
    71: "Slight snow 🌨️",
    73: "Moderate snow 🌨️",
    75: "Heavy snow 🌨️",
    77: "Snow grains 🌨️",
    80: "Slight rain showers 🌦️",
    81: "Moderate rain showers 🌧️",
    82: "Violent rain showers 🌧️",
    85: "Slight snow showers 🌨️",
    86: "Heavy snow showers 🌨️",
    95: "Thunderstorm ⛈️",
    96: "Thunderstorm with slight hail ⛈️",
    99: "Thunderstorm with heavy hail ⛈️",
}

ACTIVITY_ADVICE = {
    "photography": "Golden hour is ideal for portraits, landscapes, and cityscapes.",
    "running": "Early morning or evening is best to avoid peak UV and heat.",
    "gardening": "Morning watering is preferred; check rain forecast to save water.",
    "walking": "Any time works — golden hour makes it extra scenic.",
    "cycling": "Avoid midday heat and UV; early morning or late afternoon recommended.",
    "picnic": "Choose times with mild temps and low precipitation chance.",
    "beach": "Check UV index — midday sun can be intense. Golden hour is gorgeous.",
    "sunbathing": "Midday has highest UV — limit exposure. Morning/late afternoon safer.",
    "birdwatching": "Early morning (dawn) is best for bird activity.",
    "stargazing": "Check sunset time and moon phase — new moon near sunset is ideal.",
}

SUN_ALTITUDE_EXPLANATION = (
    "Golden hour occurs when the sun is between 6° below the horizon "
    "(civil twilight) and roughly 6° above it, creating warm, diffuse light. "
    "The exact window varies by latitude and season."
)


def parse_time(time_str: str) -> str:
    """Normalize time string from API (HH:MM:SS AM/PM or ISO)."""
    if not time_str:
        return "N/A"
    try:
        dt = datetime.strptime(time_str.strip(), "%I:%M:%S %p")
        return dt.strftime("%H:%M")
    except ValueError:
        pass
    try:
        dt = datetime.strptime(time_str.strip(), "%Y-%m-%dT%H:%M")
        return dt.strftime("%H:%M")
    except ValueError:
        pass
    try:
        dt = datetime.fromisoformat(time_str.strip())
        return dt.strftime("%H:%M")
    except (ValueError, TypeError):
        return time_str.strip()


def get_sun_times(lat: float, lon: float, date: str = "today") -> dict[str, Any]:
    """Fetch sunrise, sunset, twilight, and golden hour windows for a location.

    Args:
        lat: Latitude (-90 to 90).
        lon: Longitude (-180 to 180).
        date: Date in YYYY-MM-DD format or 'today'.

    Returns:
        Dict with sun times and golden hour windows.

    """
    params = {"lat": lat, "lng": lon, "formatted": 0, "date": date}
    try:
        resp = requests.get(SUNRISE_SUNSET_URL, params=params, timeout=15)
        resp.raise_for_status()
        data = resp.json()
    except requests.RequestException as e:
        logger.error(f"Sunrise-sunset API error: {e}")
        return {"error": f"Failed to fetch sun times: {e}"}

    if data.get("status") != "OK":
        return {"error": f"API returned status: {data.get('status', 'unknown')}"}

    results = data.get("results", {})
    if not results:
        return {"error": "No results in API response"}

    sunrise = parse_time(results.get("sunrise", ""))
    sunset = parse_time(results.get("sunset", ""))
    civil_twilight_begin = parse_time(results.get("civil_twilight_begin", ""))
    civil_twilight_end = parse_time(results.get("civil_twilight_end", ""))
    solar_noon = parse_time(results.get("solar_noon", ""))
    day_length_sec = results.get("day_length", 0)

    # Calculate golden hour windows
    # Morning golden hour: from civil twilight begin to ~1h after sunrise
    # Evening golden hour: from ~1h before sunset to civil twilight end
    try:
        sunrise_dt = datetime.strptime(
            results["sunrise"].strip(), "%Y-%m-%dT%H:%M:%S%z"
        )
        sunset_dt = datetime.strptime(results["sunset"].strip(), "%Y-%m-%dT%H:%M:%S%z")
        civil_begin_dt = datetime.strptime(
            results["civil_twilight_begin"].strip(),
            "%Y-%m-%dT%H:%M:%S%z",
        )
        civil_end_dt = datetime.strptime(
            results["civil_twilight_end"].strip(),
            "%Y-%m-%dT%H:%M:%S%z",
        )

        morning_golden_start = civil_begin_dt
        morning_golden_end = sunrise_dt + timedelta(hours=1)
        evening_golden_start = sunset_dt - timedelta(hours=1)
        evening_golden_end = civil_end_dt

        morning_duration = (morning_golden_end - morning_golden_start).seconds // 60
        evening_duration = (evening_golden_end - evening_golden_start).seconds // 60

        return {
            "date": date if date != "today" else datetime.now().strftime("%Y-%m-%d"),
            "location": {"lat": lat, "lon": lon},
            "sunrise": sunrise,
            "sunset": sunset,
            "solar_noon": solar_noon,
            "day_length_hours": round(day_length_sec / 3600, 1),
            "civil_twilight_begin": civil_twilight_begin,
            "civil_twilight_end": civil_twilight_end,
            "golden_hour_morning": {
                "start": morning_golden_start.strftime("%H:%M"),
                "end": morning_golden_end.strftime("%H:%M"),
                "duration_minutes": morning_duration,
            },
            "golden_hour_evening": {
                "start": evening_golden_start.strftime("%H:%M"),
                "end": evening_golden_end.strftime("%H:%M"),
                "duration_minutes": evening_duration,
            },
            "sun_altitude_note": SUN_ALTITUDE_EXPLANATION,
        }
    except (ValueError, KeyError) as e:
        logger.warning(f"Could not calculate golden hour: {e}")
        return {
            "date": date,
            "location": {"lat": lat, "lon": lon},
            "sunrise": sunrise,
            "sunset": sunset,
            "solar_noon": solar_noon,
            "day_length_hours": round(day_length_sec / 3600, 1),
            "civil_twilight_begin": civil_twilight_begin,
            "civil_twilight_end": civil_twilight_end,
            "note": "Could not compute precise golden hour windows (fallback to civil twilight).",
        }


def get_weather(lat: float, lon: float, days: int = 1) -> dict[str, Any]:
    """Fetch weather forecast for a location.

    Args:
        lat: Latitude.
        lon: Longitude.
        days: Forecast days (1-7).

    Returns:
        Dict with daily weather data.

    """
    params = {
        "latitude": lat,
        "longitude": lon,
        "daily": [
            "temperature_2m_max",
            "temperature_2m_min",
            "precipitation_sum",
            "precipitation_probability_max",
            "weathercode",
            "sunrise",
            "sunset",
            "uv_index_max",
        ],
        "timezone": "auto",
        "forecast_days": min(max(days, 1), 7),
    }
    try:
        resp = requests.get(OPEN_METEO_URL, params=params, timeout=15)
        resp.raise_for_status()
        data = resp.json()
    except requests.RequestException as e:
        logger.error(f"Open-Meteo API error: {e}")
        return {"error": f"Failed to fetch weather: {e}"}

    daily = data.get("daily", {})
    if not daily:
        return {"error": "No daily data in weather response"}

    dates = daily.get("time", [])
    forecasts = []
    for i, d in enumerate(dates):
        weather_code = (
            daily.get("weathercode", [0])[i]
            if i < len(daily.get("weathercode", []))
            else 0
        )
        forecasts.append(
            {
                "date": d,
                "temp_max_c": daily.get("temperature_2m_max", [None])[i],
                "temp_min_c": daily.get("temperature_2m_min", [None])[i],
                "precipitation_mm": daily.get("precipitation_sum", [None])[i],
                "precipitation_chance_pct": daily.get(
                    "precipitation_probability_max", [None]
                )[i],
                "condition": WEATHER_CODES.get(
                    weather_code, f"Unknown ({weather_code})"
                ),
                "uv_index_max": daily.get("uv_index_max", [None])[i],
                "sunrise": parse_time(
                    daily.get("sunrise", [""])[i]
                    if i < len(daily.get("sunrise", []))
                    else ""
                ),
                "sunset": parse_time(
                    daily.get("sunset", [""])[i]
                    if i < len(daily.get("sunset", []))
                    else ""
                ),
            }
        )

    return {
        "location": {"lat": lat, "lon": lon},
        "timezone": data.get("timezone", "UTC"),
        "forecasts": forecasts,
    }


def get_outdoor_plan(
    lat: float,
    lon: float,
    date: str = "today",
    activity: str = "photography",
) -> dict[str, Any]:
    """Generate a comprehensive outdoor activity plan combining sun and weather data.

    Args:
        lat: Latitude.
        lon: Longitude.
        date: Date in YYYY-MM-DD format or 'today'.
        activity: Type of activity (see ACTIVITY_ADVICE keys).

    Returns:
        Dict with combined plan.

    """
    sun = get_sun_times(lat, lon, date)
    weather = get_weather(lat, lon, 1)

    if "error" in sun:
        return {"error": sun["error"]}

    advice = ACTIVITY_ADVICE.get(activity.lower(), ACTIVITY_ADVICE["photography"])

    # Determine best time recommendation
    best_time = "midday"
    if "golden_hour_morning" in sun:
        best_time = f"Morning golden hour ({sun['golden_hour_morning']['start']}–{sun['golden_hour_morning']['end']})"
    elif "sunrise" in sun and sun["sunrise"] != "N/A":
        best_time = f"Near sunrise ({sun['sunrise']})"

    plan = {
        "activity": activity,
        "advice": advice,
        "best_time": best_time,
        "sun_times": {
            k: v for k, v in sun.items() if k not in ("location", "sun_altitude_note")
        },
    }

    if "error" not in weather:
        plan["weather"] = {k: v for k, v in weather.items() if k != "location"}

    return plan


# ── MCP Server Setup ────────────────────────────────────────────────────

app = Server("goldenglow")


@app.list_tools()
async def list_tools() -> list[types.Tool]:
    """Declare available tools."""
    return [
        types.Tool(
            name="get_sun_times",
            description="Get sunrise, sunset, twilight, and golden hour windows for a location and date.",
            inputSchema={
                "type": "object",
                "properties": {
                    "lat": {
                        "type": "number",
                        "description": "Latitude (-90 to 90)",
                    },
                    "lon": {
                        "type": "number",
                        "description": "Longitude (-180 to 180)",
                    },
                    "date": {
                        "type": "string",
                        "description": "Date in YYYY-MM-DD format or 'today' (default: today)",
                        "default": "today",
                    },
                },
                "required": ["lat", "lon"],
            },
        ),
        types.Tool(
            name="get_weather",
            description="Get weather forecast (temp, precipitation, UV, conditions) for a location.",
            inputSchema={
                "type": "object",
                "properties": {
                    "lat": {
                        "type": "number",
                        "description": "Latitude (-90 to 90)",
                    },
                    "lon": {
                        "type": "number",
                        "description": "Longitude (-180 to 180)",
                    },
                    "days": {
                        "type": "integer",
                        "description": "Number of forecast days (1-7, default: 1)",
                        "default": 1,
                    },
                },
                "required": ["lat", "lon"],
            },
        ),
        types.Tool(
            name="plan_outdoor_activity",
            description="Get a complete outdoor activity plan with golden hour timing, weather, and tailored advice.",
            inputSchema={
                "type": "object",
                "properties": {
                    "lat": {
                        "type": "number",
                        "description": "Latitude (-90 to 90)",
                    },
                    "lon": {
                        "type": "number",
                        "description": "Longitude (-180 to 180)",
                    },
                    "date": {
                        "type": "string",
                        "description": "Date in YYYY-MM-DD format or 'today' (default: today)",
                        "default": "today",
                    },
                    "activity": {
                        "type": "string",
                        "description": "Activity type: photography, running, gardening, walking, cycling, picnic, beach, sunbathing, birdwatching, stargazing",
                        "default": "photography",
                    },
                },
                "required": ["lat", "lon"],
            },
        ),
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    """Route tool calls to the appropriate handler."""
    try:
        if name == "get_sun_times":
            result = get_sun_times(
                lat=arguments["lat"],
                lon=arguments["lon"],
                date=arguments.get("date", "today"),
            )
        elif name == "get_weather":
            result = get_weather(
                lat=arguments["lat"],
                lon=arguments["lon"],
                days=arguments.get("days", 1),
            )
        elif name == "plan_outdoor_activity":
            result = get_outdoor_plan(
                lat=arguments["lat"],
                lon=arguments["lon"],
                date=arguments.get("date", "today"),
                activity=arguments.get("activity", "photography"),
            )
        else:
            raise ValueError(f"Unknown tool: {name}")

        if "error" in result:
            return [
                types.TextContent(
                    type="text",
                    text=f"⚠️ {result['error']}",
                )
            ]

        return [
            types.TextContent(
                type="text",
                text=json.dumps(result, indent=2),
            )
        ]

    except KeyError as e:
        return [
            types.TextContent(
                type="text",
                text=f"⚠️ Missing required argument: {e}",
            )
        ]
    except Exception as e:
        logger.exception(f"Error handling tool {name}")
        return [
            types.TextContent(
                type="text",
                text=f"⚠️ Unexpected error: {e}",
            )
        ]


@app.list_prompts()
async def list_prompts() -> list[types.Prompt]:
    """Declare available prompts."""
    return [
        types.Prompt(
            name="plan_outing",
            description="Generate a complete outdoor outing plan with golden hour and weather.",
            arguments=[
                types.PromptArgument(
                    name="lat",
                    description="Latitude",
                    required=True,
                ),
                types.PromptArgument(
                    name="lon",
                    description="Longitude",
                    required=True,
                ),
                types.PromptArgument(
                    name="date",
                    description="Date (YYYY-MM-DD or 'today')",
                    required=False,
                ),
                types.PromptArgument(
                    name="activity",
                    description="Type of activity",
                    required=False,
                ),
            ],
        ),
    ]


@app.get_prompt()
async def get_prompt(
    name: str,
    arguments: dict | None = None,
) -> types.GetPromptResult:
    """Return a prompt template for the given named prompt."""
    if name != "plan_outing":
        raise ValueError(f"Unknown prompt: {name}")

    args = arguments or {}
    lat = args.get("lat", "51.5")
    lon = args.get("lon", "-0.13")
    date = args.get("date", "today")
    activity = args.get("activity", "photography")

    return types.GetPromptResult(
        description=f"Outing plan for {activity} at {lat},{lon} on {date}",
        messages=[
            types.PromptMessage(
                role="user",
                content=types.TextContent(
                    type="text",
                    text=(
                        f"I'm planning a {activity} outing at coordinates ({lat}, {lon}) "
                        f"on {date}. Can you check the golden hour times, weather, "
                        f"and give me a recommendation for the best time to go?"
                    ),
                ),
            ),
        ],
    )


# ── Main Entry Point ────────────────────────────────────────────────────


def main():
    """Run the MCP server via stdio transport."""
    from mcp.server.stdio import stdio_server

    async def _run():
        async with stdio_server() as (read_stream, write_stream):
            await app.run(
                read_stream,
                write_stream,
                InitializationOptions(
                    server_name="goldenglow",
                    server_version="1.0.0",
                ),
            )

    import asyncio

    asyncio.run(_run())


if __name__ == "__main__":
    main()
