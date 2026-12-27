#!/usr/bin/env python3
"""BikeShare — An MCP server for real-time bike and scooter share station availability.

Connects to GBFS (General Bikeshare Feed Specification) feeds from 300+ cities
worldwide. No API key required.
"""

from mcp.server.fastmcp import FastMCP

from . import (
    gbfs,  # GBFS API client
    systems,  # curated city list
)

mcp = FastMCP(
    name="BikeShare MCP Server",
    instructions=(
        "Find bike and scooter share stations in cities worldwide using real-time GBFS data. "
        "No API key required. Supports 30+ cities out of the box — tell users to check `list_cities` first."
    ),
    dependencies=["httpx"],
)


@mcp.tool(
    name="list_cities",
    description="List all supported bike/scooter share cities and their systems. Returns city name, system name, and country.",
)
async def list_cities() -> str:
    """Return a formatted list of all supported cities."""
    lines = []
    for city_key, info in sorted(systems.CITIES.items(), key=lambda x: x[1]["name"]):
        lines.append(
            f"- **{info['name']}** ({info['country']}) — {info['system_name']}"
        )
    return "## Supported Bike/Scooter Share Cities\n\n" + "\n".join(lines)


@mcp.tool(
    name="get_city_stations",
    description="Get ALL stations with real-time availability for a given city. Returns station name, address, coordinates, "
    "bikes available, e-bikes available, docks available, and total capacity.",
)
async def get_city_stations(city_name: str) -> str:
    """Fetch all stations with real-time availability for a city.

    Args:
        city_name: City name (e.g. "New York City", "Chicago", "London"). Case-insensitive, partial match allowed.  # noqa: E501

    """
    city_info = _resolve_city(city_name)
    if not city_info:
        return _city_not_found(city_name)

    try:
        stations = await gbfs.fetch_city_stations(city_info["gbfs_url"])
    except Exception as e:  # ruff: ignore[catch-exception-or-base-exception]  # noqa: BLE001
        return f"Error fetching data for {city_info['name']}: {e}"

    if not stations:
        return f"No stations found for {city_info['name']}."

    lines = [f"## 🚲 {city_info['name']} — {city_info['system_name']}"]
    lines.append(f"Total stations with real-time data: **{len(stations)}**\n")

    for s in stations:
        b = s.get("num_bikes_available", 0)
        eb = s.get("num_ebikes_available", 0)
        d = s.get("num_docks_available", 0)
        cap = s.get("capacity", "?")
        status_parts = []
        if b > 0:
            status_parts.append(f"🚲 {b} bike{'s' if b != 1 else ''}")
        if eb > 0:
            status_parts.append(f"⚡ {eb} e-bike{'s' if eb != 1 else ''}")
        if d is not None:
            status_parts.append(f"🅿️ {d} dock{'s' if d != 1 else ''} open")

        status = " | ".join(status_parts) if status_parts else "No availability data"
        name = s.get("name", f"Station {s.get('station_id', '?')}")
        lat = s.get("lat", "?")
        lon = s.get("lon", "?")
        lines.extend(
            (f"- **{name}**", f"  📍 {lat}, {lon}  |  Capacity: {cap}  |  {status}")
        )

    return "\n".join(lines)


@mcp.tool(
    name="find_nearby",
    description="Find bike/scooter share stations near a given latitude/longitude within a radius. "
    "Returns stations sorted by distance with real-time availability.",
)
async def find_nearby(
    city_name: str, latitude: float, longitude: float, radius_km: float = 1.0
) -> str:
    """Find nearby bike/scooter share stations.

    Args:
        city_name: City name (e.g. "New York City", "Chicago"). Case-insensitive.
        latitude: Latitude of the search center point.
        longitude: Longitude of the search center point.
        radius_km: Search radius in kilometers (default 1.0, max 10.0).

    """
    radius_km = min(max(radius_km, 0.1), 10.0)
    city_info = _resolve_city(city_name)
    if not city_info:
        return _city_not_found(city_name)

    try:
        stations = await gbfs.fetch_city_stations(city_info["gbfs_url"])
    except Exception as e:  # ruff: ignore[catch-exception-or-base-exception]  # noqa: BLE001
        return f"Error fetching data for {city_info['name']}: {e}"

    # Filter and sort by distance
    nearby = []
    for s in stations:
        slat = s.get("lat")
        slon = s.get("lon")
        if slat is None or slon is None:
            continue
        dist = _haversine_km(latitude, longitude, slat, slon)
        if dist <= radius_km:
            nearby.append((dist, s))

    nearby.sort(key=lambda x: x[0])

    if not nearby:
        return f"No stations within {radius_km} km of ({latitude}, {longitude}) in {city_info['name']}."

    lines = [f"## 🚲 Nearby Stations in {city_info['name']}"]
    lines.append(
        f"Within **{radius_km} km** of ({latitude:.4f}, {longitude:.4f}) — **{len(nearby)}** station{'s' if len(nearby) != 1 else ''}\n"
    )

    for dist_m, s in nearby:
        dist = dist_m
        status_parts = []
        b = s.get("num_bikes_available", 0)
        eb = s.get("num_ebikes_available", 0)
        d = s.get("num_docks_available", 0)
        cap = s.get("capacity", "?")
        if b > 0:
            status_parts.append(f"🚲 {b} bike{'s' if b != 1 else ''}")
        if eb > 0:
            status_parts.append(f"⚡ {eb} e-bike{'s' if eb != 1 else ''}")
        if d is not None:
            status_parts.append(f"🅿️ {d} open dock{'s' if d != 1 else ''}")

        status = " | ".join(status_parts) if status_parts else "No real-time data"
        name = s.get("name", f"Station {s.get('station_id', '?')}")
        lines.extend(
            (
                f"- **{name}** — {dist:.2f} km",
                f"  📍 {s.get('lat', '?'):.4f}, {s.get('lon', '?'):.4f}  |  Cap: {cap}  |  {status}",
            )
        )

    return "\n".join(lines)


@mcp.tool(
    name="get_station_details",
    description="Get detailed information about a specific bike/scooter share station, "
    "including real-time availability, location, and capacity.",
)
async def get_station_details(city_name: str, station_id: str) -> str:
    """Get details for a specific station.

    Args:
        city_name: City name (e.g. "New York City", "Chicago").
        station_id: The station ID from the system.

    """
    city_info = _resolve_city(city_name)
    if not city_info:
        return _city_not_found(city_name)

    try:
        stations = await gbfs.fetch_city_stations(city_info["gbfs_url"])
    except Exception as e:  # ruff: ignore[catch-exception-or-base-exception]  # noqa: BLE001
        return f"Error fetching data for {city_info['name']}: {e}"

    for s in stations:
        if s.get("station_id") == station_id:
            lines = [f"## 🚲 Station Details — {s.get('name', 'Unknown')}"]
            lines.extend(
                (
                    f"**System:** {city_info['system_name']} ({city_info['name']})\n",
                    f"- **Station ID:** `{s.get('station_id', '?')}`",
                    f"- **Location:** {s.get('lat', '?')}, {s.get('lon', '?')}",
                    f"- **Capacity:** {s.get('capacity', 'Not listed')}",
                    "",
                    "### Real-Time Availability",
                    f"- 🚲 Regular bikes available: **{s.get('num_bikes_available', 0)}**",
                    f"- ⚡ E-bikes available: **{s.get('num_ebikes_available', 0)}**",
                    f"- 🅿️ Open docks: **{s.get('num_docks_available', 0)}**",
                    f"- 🔧 Disabled bikes: {s.get('num_bikes_disabled', 0)}",
                    f"- 🔧 Disabled docks: {s.get('num_docks_disabled', 0)}",
                )
            )
            if s.get("is_renting") is not None:
                status = "✅ Open" if s.get("is_renting") else "❌ Closed"
                lines.append(f"- **Station status:** {status}")
            if s.get("address"):
                lines.append(f"- **Address:** {s['address']}")
            if s.get("short_name"):
                lines.append(f"- **Short name:** {s['short_name']}")
            return "\n".join(lines)

    return f"Station with ID `{station_id}` not found in {city_info['name']}. Use `get_city_stations` to find station IDs."


# ── Helpers ────────────────────────────────────────────────


def _resolve_city(query: str) -> dict | None:
    """Find a city by name (case-insensitive, partial match)."""
    q = query.lower().strip()
    # Exact match first
    for key, info in systems.CITIES.items():
        if key.lower() == q or info["name"].lower() == q:
            return info
    # Partial match
    for key, info in systems.CITIES.items():
        if q in key.lower() or q in info["name"].lower():
            return info
    return None


def _city_not_found(query: str) -> str:
    """Return a helpful message when a city isn't found."""
    all_cities = [info["name"] for info in systems.CITIES.values()]
    return (
        f"City '{query}' not found in the supported list.\n\n"
        f"Supported cities: {', '.join(sorted(all_cities))}\n\n"
        f"Use `list_cities` to see all available cities."
    )


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Haversine distance in km between two lat/lon points."""
    import math

    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c


def main():
    """Run the MCP server over stdio."""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
