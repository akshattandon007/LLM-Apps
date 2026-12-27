"""TideTime — MCP Server for NOAA Coastal Tide Predictions.

Provides tools to:
- Look up tide predictions for US coastal locations
- Find the nearest NOAA tide station
- Get current water levels
- Search locations by name or region
"""

from datetime import date, datetime, timedelta

from mcp.server import FastMCP
from stations import (
    get_station,
    list_regions,
    list_stations_by_region,
    search_stations,
)
from tide_api import (
    fetch_current_water_level,
    fetch_tide_predictions,
    format_tide_prediction,
    summarize_tide_day,
)

# Create the MCP server
mcp = FastMCP(
    "TideTime", description="Coastal tide predictions for US locations using NOAA data"
)


# ── Helper ──────────────────────────────────────────────────────────────


def _today_str() -> str:
    return date.today().strftime("%Y-%m-%d")


def _format_date(date_str: str) -> date:
    """Parse YYYY-MM-DD or YYYYMMDD date string."""
    if "-" in date_str:
        return date.fromisoformat(date_str)
    return datetime.strptime(date_str, "%Y%m%d").date()


# ── Tools ───────────────────────────────────────────────────────────────


@mcp.tool()
async def get_tides(
    location: str,
    date_str: str | None = None,
    days: int = 1,
    units: str = "english",
) -> str:
    """Get tide predictions for a coastal location.

    Args:
        location: City or station name (e.g. "boston", "san francisco", "miami").
        date_str: Date in YYYY-MM-DD format (defaults to today).
        days: Number of days of predictions (1-7, default 1).
        units: "english" (feet) or "metric" (meters).

    """
    # Look up station
    station = get_station(location)
    if station is None:
        results = search_stations(location)
        if not results:
            regions = ", ".join(list_regions())
            return (
                f"Location '{location}' not found. "
                f"Try searching with `search_locations` first.\n"
                f"Available regions: {regions}"
            )
        if len(results) == 1:
            station = results[0]
        else:
            choices = "\n".join(f"  • {r['name']} ({r['key']})" for r in results)
            return f"Multiple matches for '{location}'. Please be more specific:\n{choices}"

    # Parse date
    today = date.today()
    if date_str:
        try:
            start_date = _format_date(date_str)
        except ValueError:
            return f"Invalid date format '{date_str}'. Use YYYY-MM-DD."
    else:
        start_date = today

    if days < 1 or days > 7:
        days = 1

    end_date = start_date + timedelta(days=days - 1)

    # Fetch predictions
    try:
        predictions = await fetch_tide_predictions(
            station_id=station["id"],
            begin_date=start_date,
            end_date=end_date + timedelta(days=1),  # NOAA needs end date exclusive
            units=units,
        )
    except Exception as e:  # ruff: ignore[catch-exception-or-base-exception]  # noqa: BLE001
        return f"⚠️  Error fetching tide data for {station['name']}: {e}"

    if not predictions:
        return f"No tide predictions available for {station['name']} on {start_date}."

    unit_label = "ft" if units == "english" else "m"

    lines = [
        f"🌊 **Tide Predictions — {station['name']}**",
        f"📍 Station: {station['id']} ({station['region']})",
        f"📅 {start_date.strftime('%b %d, %Y')}"
        + (f" – {end_date.strftime('%b %d, %Y')}" if days > 1 else ""),
        f"📐 Datum: MLLW ({unit_label})",
        "",
    ]

    # Group by date
    from collections import defaultdict

    by_date: dict[str, list] = defaultdict(list)
    for p in predictions:
        # Extract date from time string
        t = p.get("t", "")
        d = t[:10] if " " in t else t[:8]
        by_date[d].append(p)

    for d in sorted(by_date.keys()):
        day_preds = by_date[d]
        summary = summarize_tide_day(day_preds)

        try:
            parsed = (
                datetime.strptime(d, "%Y-%m-%d").strftime("%b %d")
                if "-" in d
                else datetime.strptime(d, "%Y%m%d").strftime("%b %d")
            )
        except ValueError:
            parsed = d

        lines.append(f"─── **{parsed}** ───")

        for p in day_preds:
            lines.append(f"  {format_tide_prediction(p)}")

        if summary["range_ft"] is not None:
            lines.append(f"  📊 Tidal range: {summary['range_ft']} {unit_label}")

        lines.append("")

    if len(predictions) > 0:
        lines.append(
            "ℹ️  Data from NOAA Tides & Currents (api.tidesandcurrents.noaa.gov)"
        )

    return "\n".join(lines)


@mcp.tool()
async def search_locations(query: str) -> str:
    """Search for tide stations by city name, state, or region.

    Args:
        query: Partial name to search (e.g. "san", "florida", "gulf").

    """
    results = search_stations(query)
    if not results:
        return f"No stations found matching '{query}'."

    lines = [f"🔍 **Stations matching '{query}'** ({len(results)} found):", ""]
    for r in results:
        lines.append(
            f"  • **{r['name']}** — `{r['key']}` (ID: {r['id']}, {r['region']})"
        )

    return "\n".join(lines)


@mcp.tool()
async def list_stations(region: str | None = None) -> str:
    """List all available tide stations, optionally filtered by region.

    Args:
        region: Filter by region (e.g. "West Coast", "Southeast", "Gulf Coast", "Northeast", etc.).  # noqa: E501
                Omit to list all regions.

    """
    if region:
        stations = list_stations_by_region(region)
        if not stations:
            avail = ", ".join(list_regions())
            return f"Region '{region}' not found. Available regions: {avail}"
        lines = [f"📍 **{region} Stations** ({len(stations)}):", ""]
        for s in stations:
            lines.append(f"  • **{s['name']}** — `{s['key']}` (ID: {s['id']})")
    else:
        regions = list_regions()
        lines = ["🗺️ **Available Regions**:", ""]
        for r in regions:
            stations = list_stations_by_region(r)
            lines.append(f"  • **{r}** — {len(stations)} stations")
        lines.append("")
        lines.append('Use `list_stations(region="...")` to see stations in a region.')

    return "\n".join(lines)


@mcp.tool()
async def current_water_level(location: str, units: str = "english") -> str:
    """Get the latest observed water level at a coastal location.

    Args:
        location: City or station name.
        units: "english" (feet) or "metric" (meters).

    """
    station = get_station(location)
    if station is None:
        results = search_stations(location)
        if not results:
            return f"Location '{location}' not found. Try `search_locations` first."
        if len(results) == 1:
            station = results[0]
        else:
            choices = "\n".join(f"  • {r['name']} ({r['key']})" for r in results)
            return f"Multiple matches:\n{choices}"

    level = await fetch_current_water_level(
        station_id=station["id"],
        units=units,
    )

    if level is None:
        return f"No real-time water level data available for {station['name']}."

    unit_label = "ft" if units == "english" else "m"
    return (
        f"📏 **Current Water Level — {station['name']}**\n"
        f"📍 Station: {station['id']}\n"
        f"🌊 Level: {level.get('v', '?')} {unit_label} at {level.get('t', '?')}\n"
        f"📐 Datum: MLLW"
    )


# ── Run ─────────────────────────────────────────────────────────────────


def main():
    """Run the TideTime MCP server."""
    mcp.run()


if __name__ == "__main__":
    main()
