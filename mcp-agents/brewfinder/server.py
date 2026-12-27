#!/usr/bin/env python3
"""brewfinder — MCP Server for discovering breweries, cideries, and brewpubs.

Uses the free Open Brewery DB API (no API key required).
Exposes tools for an AI agent to help users find local craft beverage spots.
"""

from dataclasses import dataclass
from typing import Any

import httpx
from mcp.server import NotificationOptions, Server
from mcp.server.models import InitializationOptions
from mcp.types import TextContent, Tool

# ---------------------------------------------------------------------------
# API client
# ---------------------------------------------------------------------------

BASE_URL = "https://api.openbrewerydb.org/v1"


@dataclass
class Brewery:
    id: str
    name: str
    brewery_type: str
    address_1: str | None
    city: str
    state_province: str
    postal_code: str
    country: str
    phone: str | None
    website_url: str | None
    latitude: float | None
    longitude: float | None
    street: str | None

    @classmethod
    def from_dict(cls, d: dict) -> "Brewery":
        lat = d.get("latitude")
        lng = d.get("longitude")
        return cls(
            id=d["id"],
            name=d["name"],
            brewery_type=d.get("brewery_type", "unknown"),
            address_1=d.get("address_1"),
            city=d.get("city", ""),
            state_province=d.get("state_province", ""),
            postal_code=d.get("postal_code", ""),
            country=d.get("country", ""),
            phone=d.get("phone"),
            website_url=d.get("website_url"),
            latitude=float(lat) if lat else None,
            longitude=float(lng) if lng else None,
            street=d.get("street"),
        )

    def summary(self) -> str:
        loc = ", ".join(p for p in [self.city, self.state_province] if p)
        addr = self.street or self.address_1 or ""
        lines = [
            f"**{self.name}**",
            f"  Type: {self.brewery_type.replace('_', ' ').title()}",
        ]
        if addr:
            lines.append(f"  Address: {addr}, {loc} {self.postal_code}")
        else:
            lines.append(f"  Location: {loc} {self.postal_code}")
        if self.phone:
            lines.append(f"  Phone: {self.phone}")
        if self.website_url:
            lines.append(f"  Website: {self.website_url}")
        if self.latitude and self.longitude:
            lines.append(
                f"  Map: https://www.openstreetmap.org/?mlat={self.latitude}&mlon={self.longitude}&zoom=15",
            )
        return "\n".join(lines)


def _brewery_dicts_to_text(breweries: list[dict]) -> str:
    """Convert a list of raw brewery dicts to formatted markdown text."""
    if not breweries:
        return "No breweries found matching your criteria."

    parsed = [Brewery.from_dict(b) for b in breweries]
    parts = [f"Found **{len(parsed)}** breweries:\n"]
    for i, b in enumerate(parsed, 1):
        parts.append(f"### {i}. {b.summary()}\n")
    return "\n".join(parts)


async def _fetch(path: str, params: dict[str, Any] | None = None) -> list[dict]:
    """HTTP GET against the Open Brewery DB API."""
    url = f"{BASE_URL}/{path.lstrip('/')}"
    async with httpx.AsyncClient() as client:
        resp = await client.get(url, params=params, timeout=15)
        resp.raise_for_status()
        return resp.json()


# ---------------------------------------------------------------------------
# MCP server
# ---------------------------------------------------------------------------

server = Server("brewfinder")


@server.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="find_breweries_by_city",
            description=(
                "Find breweries, cideries, and brewpubs in a given city and state. "
                "Returns name, address, type, phone, website, and map link for each."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "City name (e.g. 'Portland', 'Austin')",
                    },
                    "state": {
                        "type": "string",
                        "description": "State or province name (e.g. 'Oregon', 'Texas')",
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Max results to return (default 10, max 50)",
                        "default": 10,
                    },
                },
                "required": ["city"],
            },
        ),
        Tool(
            name="find_breweries_by_zip",
            description=(
                "Find breweries near a US ZIP code. "
                "Returns name, address, type, phone, website for each."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "postal_code": {
                        "type": "string",
                        "description": "US ZIP code (e.g. '90210')",
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Max results (default 10, max 50)",
                        "default": 10,
                    },
                },
                "required": ["postal_code"],
            },
        ),
        Tool(
            name="search_breweries",
            description=(
                "Search for breweries by name or partial name. Useful when you "
                "know the brewery name but not its location. Returns matching "
                "breweries with location and contact info."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Search query — brewery name or partial name",
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Max results (default 10, max 50)",
                        "default": 10,
                    },
                },
                "required": ["query"],
            },
        ),
        Tool(
            name="get_brewery_by_id",
            description=(
                "Get full details for a specific brewery by its Open Brewery DB ID."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "brewery_id": {
                        "type": "string",
                        "description": "Open Brewery DB ID (UUID format, e.g. 'ef970757-fe42-416f-931d-722451f1f59c')",
                    },
                },
                "required": ["brewery_id"],
            },
        ),
        Tool(
            name="find_breweries_near_coordinates",
            description=(
                "Find breweries near a specific latitude/longitude coordinate pair. "
                "Useful when the user shares their current location."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "latitude": {
                        "type": "number",
                        "description": "Latitude in decimal degrees",
                    },
                    "longitude": {
                        "type": "number",
                        "description": "Longitude in decimal degrees",
                    },
                    "radius_miles": {
                        "type": "integer",
                        "description": "Search radius in miles (default 25)",
                        "default": 25,
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Max results (default 10, max 50)",
                        "default": 10,
                    },
                },
                "required": ["latitude", "longitude"],
            },
        ),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    try:
        if name == "find_breweries_by_city":
            city = arguments["city"]
            state = arguments.get("state", "")
            limit = min(arguments.get("limit", 10), 50)
            params: dict[str, Any] = {
                "by_city": city,
                "per_page": limit,
            }
            if state:
                params["by_state"] = state
            data = await _fetch("breweries", params)
            return [TextContent(type="text", text=_brewery_dicts_to_text(data))]

        if name == "find_breweries_by_zip":
            postal_code = arguments["postal_code"]
            limit = min(arguments.get("limit", 10), 50)
            data = await _fetch(
                "breweries",
                {"by_postal": postal_code, "per_page": limit},
            )
            return [TextContent(type="text", text=_brewery_dicts_to_text(data))]

        if name == "search_breweries":
            query = arguments["query"]
            limit = min(arguments.get("limit", 10), 50)
            data = await _fetch(
                "breweries",
                {"by_name": query, "per_page": limit},
            )
            return [TextContent(type="text", text=_brewery_dicts_to_text(data))]

        if name == "get_brewery_by_id":
            brewery_id = arguments["brewery_id"]
            data = await _fetch(f"breweries/{brewery_id}")
            # single object not list
            return [
                TextContent(
                    type="text",
                    text=_brewery_dicts_to_text(
                        [data] if isinstance(data, dict) else data,
                    ),
                ),
            ]

        if name == "find_breweries_near_coordinates":
            lat = arguments["latitude"]
            lon = arguments["longitude"]
            radius = arguments.get("radius_miles", 25)
            limit = min(arguments.get("limit", 10), 50)
            # Open Brewery DB doesn't support coord search natively,
            # so we fetch by state or all and filter client-side.
            # Fetch a large batch and filter by distance.
            data = await _fetch("breweries", {"per_page": 200})
            filtered = _filter_by_distance(data, lat, lon, radius)
            filtered.sort(
                key=lambda b: _haversine(
                    lat,
                    lon,
                    float(b.get("latitude", 0) or 0),
                    float(b.get("longitude", 0) or 0),
                ),
            )
            return [
                TextContent(
                    type="text",
                    text=_brewery_dicts_to_text(filtered[:limit]),
                ),
            ]

        raise ValueError(f"Unknown tool: {name}")

    except httpx.HTTPStatusError as e:
        return [
            TextContent(
                type="text",
                text=f"API error: {e.response.status_code} — {e.response.text[:200]}",
            ),
        ]
    except Exception as e:  # ruff: ignore[catch-exception-or-base-exception]  # noqa: BLE001
        return [TextContent(type="text", text=f"Error: {e}")]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Distance in miles between two lat/lon points."""
    import math

    R = 3958.8  # Earth radius in miles
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2) ** 2
    )
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _filter_by_distance(
    breweries: list[dict],
    lat: float,
    lon: float,
    radius_miles: int,
) -> list[dict]:
    """Keep only breweries within radius of the given point."""
    result = []
    for b in breweries:
        b_lat = b.get("latitude")
        b_lon = b.get("longitude")
        if b_lat is None or b_lon is None:
            continue
        try:
            dist = _haversine(lat, lon, float(b_lat), float(b_lon))
            if dist <= radius_miles:
                b["_distance_mi"] = round(dist, 1)
                result.append(b)
        except (ValueError, TypeError):
            continue
    return result


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------


def main():
    """Run the MCP server over stdio transport (for MCP CLI / agent runtime)."""
    from mcp.server.stdio import stdio_server

    async def _run():
        async with stdio_server() as (read, write):
            await server.run(
                read,
                write,
                InitializationOptions(
                    server_name="brewfinder",
                    server_version="1.0.0",
                    capabilities=server.get_capabilities(
                        NotificationOptions(),
                    ),
                ),
            )

    import asyncio

    asyncio.run(_run())


if __name__ == "__main__":
    main()
