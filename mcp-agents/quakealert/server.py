"""
QuakeAlert MCP Server — Real-time earthquake information and safety guidance.

Tools exposed to LLMs:
  - nearby_quakes        Find recent earthquakes near a location
  - quake_details         Get detailed info on a specific event
  - significant_quakes    List significant earthquakes globally
  - quake_stats           Statistical summary of recent earthquake activity
  - quake_safety_tips     Earthquake preparedness and safety guidance
  - tsunami_risk          Check if a recent quake had tsunami warnings
  - list_supported_locations  List supported city names
"""

from __future__ import annotations

import time
from typing import Any

import httpx
from mcp.server.fastmcp import FastMCP

from safety import get_tips
from usgs_client import EarthquakeEvent, USGSClient, get_client

# ---------------------------------------------------------------------------
# Server setup
# ---------------------------------------------------------------------------

mcp = FastMCP(
    "QuakeAlert",
    instructions="Real-time earthquake information, monitoring, and safety guidance using USGS data.",
)

# ---------------------------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------------------------


def _magnitude_emoji(mag: float) -> str:
    if mag >= 7.0:
        return "🔴"
    if mag >= 6.0:
        return "🟠"
    if mag >= 5.0:
        return "🟡"
    if mag >= 4.0:
        return "🟢"
    if mag >= 3.0:
        return "🔵"
    return "⚪"


def _event_to_text(event: EarthquakeEvent, detailed: bool = False) -> str:
    """Format an EarthquakeEvent as readable text."""
    emoji = _magnitude_emoji(event.magnitude)
    lines = [
        f"{emoji} **M{event.magnitude}** — {event.place}",
        f"   🕐 {event.time_formatted}",
        f"   📍 {event.latitude:.3f}°, {event.longitude:.3f}°",
        f"   📏 Depth: {event.depth_km:.1f} km",
        f"   📊 {event.magnitude_label} earthquake",
    ]
    if detailed:
        if event.alert_level:
            lines.append(f"   🚨 Alert level: {event.alert_level}")
        if event.tsunami_warning:
            lines.append("   🌊 **TSUNAMI WARNING** — This event triggered a tsunami evaluation!")
        if event.felt_reports is not None:
            lines.append(f"   👥 Felt reports: {event.felt_reports}")
        if event.cdi is not None:
            lines.append(f"   📊 Community intensity (CDI): {event.cdi}")
        if event.mmi is not None:
            lines.append(f"   📊 Max estimated intensity (MMI): {event.mmi}")
        lines.append(f"   🔗 {event.url}")
        lines.append(f"   🆔 Event ID: {event.id}")
        lines.append(f"   📋 Status: {event.status}")
        lines.append(f"   🔢 Significance: {event.significance}/1000")
    return "\n".join(lines)


def _format_stats(events: list[EarthquakeEvent], region_desc: str) -> str:
    """Format summary statistics for a list of events."""
    if not events:
        return f"No earthquakes found for {region_desc} in the requested period."

    mags = [e.magnitude for e in events]
    largest = max(events, key=lambda e: e.magnitude)
    tsunami = sum(1 for e in events if e.tsunami_warning)

    lines = [
        f"## 📊 Earthquake Summary — {region_desc}\n",
        f"**Total events:** {len(events)}",
        f"**Magnitude range:** M{min(mags):.1f} — M{max(mags):.1f}",
        f"**Average magnitude:** M{sum(mags)/len(mags):.1f}",
        f"**Tsunami warnings issued:** {tsunami}",
        "",
        "**Largest event:**",
        _event_to_text(largest, detailed=True),
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Location resolution
# ---------------------------------------------------------------------------

# Fallback coordinates for common cities
FALLBACK_COORDS: dict[str, tuple[float, float]] = {
    "tokyo": (35.6762, 139.6503),
    "los angeles": (34.0522, -118.2437),
    "san francisco": (37.7749, -122.4194),
    "new york": (40.7128, -74.0060),
    "london": (51.5074, -0.1278),
    "paris": (48.8566, 2.3522),
    "sydney": (-33.8688, 151.2093),
    "beijing": (39.9042, 116.4074),
    "mumbai": (19.0760, 72.8777),
    "mexico city": (19.4326, -99.1332),
    "jakarta": (-6.2088, 106.8456),
    "anchorage": (61.2181, -149.9003),
    "portland": (45.5152, -122.6784),
    "seattle": (47.6062, -122.3321),
    "chicago": (41.8781, -87.6298),
    "denver": (39.7392, -104.9903),
    "honolulu": (21.3069, -157.8583),
    "kathmandu": (27.7172, 85.3240),
    "santiago": (-33.4489, -70.6693),
    "nepal": (28.3949, 84.1240),
}


def _resolve_location(location: str) -> tuple[float, float]:
    """
    Resolve a location string to (latitude, longitude).

    Accepts "lat,lon" pairs or city names (via Open-Meteo Geocoding API).
    """
    # Try "lat,lon" format first
    if "," in location:
        parts = location.split(",")
        if len(parts) == 2:
            try:
                lat = float(parts[0].strip())
                lon = float(parts[1].strip())
                if -90 <= lat <= 90 and -180 <= lon <= 180:
                    return lat, lon
            except ValueError:
                pass

    # Check fallback dictionary
    key = location.strip().lower()
    if key in FALLBACK_COORDS:
        return FALLBACK_COORDS[key]

    # Resolve city name via Open-Meteo Geocoding (free, zero-auth)
    try:
        resp = httpx.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": location, "count": 1, "language": "en", "format": "json"},
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
        if "results" in data and data["results"]:
            result = data["results"][0]
            return float(result["latitude"]), float(result["longitude"])
    except Exception:
        pass

    # Last resort: return a default (US west coast — seismic zone)
    return (34.05, -118.25)  # Los Angeles area


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------


@mcp.tool()
def nearby_quakes(
    location: str,
    radius_km: float = 200,
    min_magnitude: float = 2.5,
    days: int = 7,
    limit: int = 20,
) -> str:
    """
    Find recent earthquakes near a city or region.

    Parameters
    ----------
    location : str
        City name, "lat,lon" coordinates (e.g. "Tokyo" or "34.05,-118.25").
    radius_km : float
        Search radius in km from the location (default 200).
    min_magnitude : float
        Minimum magnitude (default 2.5, use 0 for all).
    days : int
        How many days back to search (default 7, max 30).
    limit : int
        Maximum number of results (default 20, max 50).
    """
    client = get_client()
    lat, lon = _resolve_location(location)

    try:
        events = client.recent_quakes(
            latitude=lat,
            longitude=lon,
            radius_km=radius_km,
            min_magnitude=min_magnitude,
            days=min(days, 30),
            limit=min(limit, 50),
        )
    except Exception as exc:
        return f"❌ Error fetching earthquake data: {exc}"

    if not events:
        return (
            f"No M{min_magnitude}+ earthquakes found within {radius_km} km of "
            f"**{location}** in the last {days} day(s)."
        )

    lines = [
        f"## 🌍 Recent Earthquakes Near {location}",
        f"*M{min_magnitude}+, radius {radius_km} km, last {days} day(s)*\n",
    ]
    for i, ev in enumerate(events, 1):
        lines.append(f"**{i}.** {_event_to_text(ev)}")
        lines.append("")

    lines.append(f"---\n_{len(events)} event(s) found. Use `quake_details` for more on any event._")
    return "\n".join(lines)


@mcp.tool()
def quake_details(event_id: str) -> str:
    """
    Get detailed information about a specific earthquake event by its USGS ID.

    Parameters
    ----------
    event_id : str
        The USGS event ID (e.g. "us7000n0z1", "nc75055111"). Found via `nearby_quakes`.
    """
    client = get_client()
    try:
        event = client.get_event(event_id)
    except Exception as exc:
        return f"❌ Error fetching event details: {exc}"

    if event is None:
        return f"❌ No earthquake found with ID **{event_id}**. Check the ID and try again."

    updated_str = time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime(event.updated / 1000))
    lines = [
        f"## 🔍 Earthquake Details — {event.id}",
        _event_to_text(event, detailed=True),
        "",
        "### Event Timeline",
        f"- **Occurred:** {event.time_formatted}",
        f"- **Last updated:** {updated_str}",
        "",
        "### Did You Feel It?",
        "Report your experience to USGS: https://earthquake.usgs.gov/earthquakes/eventpage/"
        + event.id + "/dyfi",
    ]
    return "\n".join(lines)


@mcp.tool()
def significant_quakes(days: int = 7, limit: int = 20) -> str:
    """
    List significant earthquakes worldwide (typically M4.5+ or felt events).

    Parameters
    ----------
    days : int
        How many days back to search (default 7, max 30).
    limit : int
        Maximum number of results (default 20, max 50).
    """
    client = get_client()
    try:
        events = client.significant_quakes(days=min(days, 30))
        events = events[: min(limit, 50)]
    except Exception as exc:
        return f"❌ Error fetching significant earthquakes: {exc}"

    if not events:
        return f"No significant earthquakes reported globally in the last {days} day(s)."

    lines = [
        f"## 🌍 Significant Earthquakes — Past {days} Day(s)",
        "*Events M4.5+ or that were felt*\n",
    ]
    for i, ev in enumerate(events, 1):
        lines.append(f"**{i}.** {_event_to_text(ev)}")
        lines.append("")

    lines.append(f"---\n_{len(events)} event(s) found worldwide._")
    return "\n".join(lines)


@mcp.tool()
def quake_stats(
    location: str | None = None,
    radius_km: float = 500,
    days: int = 30,
    min_magnitude: float = 0,
) -> str:
    """
    Get statistical summary of recent earthquake activity.

    Parameters
    ----------
    location : str, optional
        City name or "lat,lon" to filter by region. Omit for global stats.
    radius_km : float
        Search radius in km (default 500, used only if location provided).
    days : int
        How many days back to analyze (default 30, max 365).
    min_magnitude : float
        Minimum magnitude to include (default 0 = all).
    """
    client = get_client()

    try:
        if location:
            lat, lon = _resolve_location(location)
            events = client.recent_quakes(
                latitude=lat,
                longitude=lon,
                radius_km=radius_km,
                min_magnitude=min_magnitude,
                days=min(days, 365),
                limit=20000,
            )
            region_desc = f"{location} region ({radius_km} km radius)"
        else:
            events = client.recent_quakes(
                min_magnitude=min_magnitude,
                days=min(days, 365),
                limit=20000,
            )
            region_desc = "worldwide"
    except Exception as exc:
        return f"❌ Error computing statistics: {exc}"

    return _format_stats(events, region_desc)


@mcp.tool()
def quake_safety_tips(topic: str | None = None) -> str:
    """
    Get earthquake safety and preparedness information.

    Parameters
    ----------
    topic : str, optional
        One of: "before", "during_indoors", "during_outdoors", "after", "mythbusters".
        Omit to get all sections.
    """
    valid_topics = {"before", "during_indoors", "during_outdoors", "after", "mythbusters"}
    if topic is not None and topic not in valid_topics:
        return (
            f"❌ Unknown topic '{topic}'. Choose from: "
            + ", ".join(sorted(valid_topics))
        )
    return get_tips(topic)


@mcp.tool()
def tsunami_risk(days: int = 7, min_magnitude: float = 6.0) -> str:
    """
    Check recent earthquakes that triggered tsunami warnings or evaluations.

    Parameters
    ----------
    days : int
        How many days back to search (default 7, max 30).
    min_magnitude : float
        Minimum magnitude filter (default 6.0 — tsunamis typically need M6.5+).
    """
    client = get_client()
    try:
        events = client.recent_quakes(
            min_magnitude=min_magnitude,
            days=min(days, 30),
            limit=200,
        )
        tsunami_events = [e for e in events if e.tsunami_warning]
    except Exception as exc:
        return f"❌ Error checking tsunami risk: {exc}"

    if not tsunami_events:
        if not events:
            return f"No M{min_magnitude}+ earthquakes detected in the last {days} day(s)."
        return (
            f"✅ **No tsunami warnings** — {len(events)} M{min_magnitude}+ earthquake(s) detected "
            f"in the last {days} day(s), none triggered a tsunami evaluation."
        )

    lines = [
        f"## 🌊 Tsunami Risk Assessment — Past {days} Day(s)",
        f"⚠️ **{len(tsunami_events)} event(s) triggered tsunami evaluations**\n",
    ]
    for ev in tsunami_events:
        lines.append(_event_to_text(ev, detailed=True))
        lines.append("")

    lines.append(
        "**Tsunami safety:** If you're near the coast and felt strong shaking lasting 20+ seconds, "
        "move to high ground immediately. Do NOT wait for an official warning."
    )
    return "\n".join(lines)


@mcp.tool()
def list_supported_locations(query: str = "") -> str:
    """
    List supported city names for location-based queries, or search by name.

    Parameters
    ----------
    query : str
        Optional partial name to filter by (e.g. "san").
    """
    if query:
        q = query.lower()
        matched = {k: v for k, v in FALLBACK_COORDS.items() if q in k.lower()}
    else:
        matched = FALLBACK_COORDS

    if not matched:
        return f"No supported cities matching '{query}'. Try a direct city name or 'lat,lon' coordinates."

    lines = ["## 🏙️ Supported Locations\n"]
    for name, (lat, lon) in sorted(matched.items()):
        lines.append(f"- **{name.title()}** — {lat:.4f}°, {lon:.4f}°")
    lines.append(
        "\n*You can also use any city name (resolved via Open-Meteo) or direct `lat,lon` coordinates.*"
    )
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    mcp.run(transport="stdio")
