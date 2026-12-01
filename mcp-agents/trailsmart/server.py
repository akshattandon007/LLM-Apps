"""TrailSmart — MCP server for National Park Service information.

Provides tools to search parks, get alerts, find campgrounds, and
discover activities across all 475+ NPS units (parks, monuments, historic sites).
"""

from __future__ import annotations

import logging
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from mcp.server import Server, NotificationOptions
from mcp.server.models import InitializationOptions
import mcp.server.stdio
import mcp.types as types

from src.nps import NPSClient
from src.models import Park, ParkAlert, Campground, ParkEvent

env_path = Path(__file__).parent / ".env"
if env_path.exists():
    load_dotenv(env_path)

log = logging.getLogger("trailsmart")
logging.basicConfig(level=logging.INFO, stream=sys.stderr)

app = Server("trailsmart")


def _park_to_text(park: Park) -> str:
    """Format a Park object into readable text."""
    lines = [
        f"**{park.full_name}** ({park.designation or 'Park'})",
        f"📍 {park.states} | 🌐 [{park.park_code}]({park.url})",
        "",
        park.description[:500] + ("..." if len(park.description) > 500 else ""),
    ]
    if park.activities:
        activities = [a.name for a in park.activities[:8]]
        lines.append(f"\n🎯 Activities: {' · '.join(activities)}")
    return "\n".join(lines)


def _alert_to_text(alert: ParkAlert) -> str:
    """Format alert into readable text."""
    emoji_map = {
        "Park Closure": "🔒",
        "Caution": "⚠️",
        "Information": "ℹ️",
        "Danger": "☠️",
    }
    emoji = emoji_map.get(alert.category, "📢")
    return (
        f"{emoji} **{alert.title}**\n"
        f"   Category: {alert.category}\n"
        f"   {alert.description[:300]}"
    )


def _campground_to_text(cg: Campground) -> str:
    """Format campground into readable text."""
    lines = [f"🏕️ **{cg.name}**"]
    if cg.description:
        lines.append(f"   {cg.description[:200]}")
    if cg.fees:
        fees = "; ".join(f"{f.title}: ${f.cost}" for f in cg.fees[:3])
        lines.append(f"   💰 {fees}")
    if cg.reservation_url:
        lines.append(f"   🔗 [Reserve]({cg.reservation_url})")
    if cg.amenities.toilets:
        lines.append(f"   🚻 Toilets: {', '.join(cg.amenities.toilets)}")
    if cg.amenities.potable_water:
        lines.append(f"   🚰 Water: {', '.join(cg.amenities.potable_water)}")
    return "\n".join(lines)


# ── Tool implementations ────────────────────────────────────────────────


async def _search_parks(
    query: str | None = None,
    state_code: str | None = None,
    limit: int = 20,
) -> str:
    """Search for national parks by name, state, or keyword."""
    async with NPSClient() as client:
        parks = await client.search_parks(query=query, state_code=state_code, limit=limit)

    if not parks:
        return "No parks found matching your criteria."

    parts = [f"Found **{len(parks)}** park(s):\n"]
    for p in parks:
        parts.append(_park_to_text(p))
        parts.append("---")
    return "\n".join(parts)


async def _get_park_details(park_code: str) -> str:
    """Get detailed information about a specific park."""
    async with NPSClient() as client:
        park = await client.get_park_details(park_code)

    if not park:
        return f"No park found with code '{park_code}'."

    lines = [
        f"# {park.full_name}",
        f"**Designation:** {park.designation or 'NPS Unit'}",
        f"**States:** {park.states}",
        f"**Coordinates:** {park.lat_long}",
        f"**Website:** {park.url}",
        "",
        "## Description",
        park.description,
    ]

    if park.directions_info:
        lines.extend(["", "## Directions", park.directions_info])

    if park.weather_info:
        lines.extend(["", "## Weather", park.weather_info])

    if park.activities:
        lines.extend(["", "## Activities"])
        for a in park.activities:
            lines.append(f"- {a.name}")

    if park.topics:
        lines.extend(["", "## Topics"])
        for t in park.topics[:10]:
            lines.append(f"- {t.name}")

    if park.entrance_fees:
        lines.extend(["", "## Entrance Fees"])
        for fee in park.entrance_fees[:5]:
            title = fee.get("title", "Fee")
            cost = fee.get("cost", "Free")
            desc = fee.get("description", "")
            lines.append(f"- **{title}**: ${cost} — {desc}")

    if park.operating_hours:
        lines.extend(["", "## Operating Hours"])
        for oh in park.operating_hours:
            if oh.name:
                lines.append(f"\n**{oh.name}:**")
            for day, hours in oh.standard_hours.items():
                if hours:
                    lines.append(f"   {day.title()}: {hours}")

    return "\n".join(lines)


async def _get_park_alerts(park_code: str | None = None, limit: int = 20) -> str:
    """Get current alerts, closures, and cautions for one or all parks."""
    async with NPSClient() as client:
        alerts = await client.get_alerts(park_code=park_code, limit=limit)

    if not alerts:
        msg = f"for **{park_code.upper()}**" if park_code else "across all parks"
        return f"No current alerts {msg}."

    header = f"for **{alerts[0].park_code.upper()}**" if park_code else f"across all parks (**{len(alerts)}** alerts)"
    parts = [f"⚠️ Current alerts {header}:\n"]
    for a in alerts:
        parts.append(_alert_to_text(a))
        parts.append("")
    return "\n".join(parts)


async def _find_campgrounds(
    park_code: str | None = None, limit: int = 20
) -> str:
    """Find campgrounds, optionally filtered by park."""
    async with NPSClient() as client:
        campgrounds = await client.get_campgrounds(park_code=park_code, limit=limit)

    if not campgrounds:
        msg = f"at **{park_code.upper()}**" if park_code else "in the system"
        return f"No campgrounds found {msg}."

    parts = [f"🏕️ Found **{len(campgrounds)}** campground(s)"]
    if park_code:
        parts[0] += f" at **{park_code.upper()}**"
    parts.append("")

    for cg in campgrounds:
        parts.append(_campground_to_text(cg))
        parts.append("---")
    return "\n".join(parts)


async def _get_park_events(
    park_code: str | None = None, limit: int = 20
) -> str:
    """Get upcoming events at parks."""
    async with NPSClient() as client:
        events = await client.get_events(park_code=park_code, limit=limit)

    if not events:
        msg = f"for **{park_code.upper()}**" if park_code else "in the system"
        return f"No upcoming events found {msg}."

    parts = [f"📅 Upcoming events (**{len(events)}** found):\n"]
    for e in events:
        date_str = f"{e.start_date}" if e.start_date else "Date TBA"
        if e.end_date and e.end_date != e.start_date:
            date_str += f" – {e.end_date}"
        lines = [
            f"**{e.title}**",
            f"   📅 {date_str}",
            f"   📍 {e.location or 'TBA'}",
        ]
        if e.description:
            lines.append(f"   {e.description[:200]}")
        if e.is_free == "yes":
            lines.append("   🆓 Free!")
        elif e.fee_info:
            lines.append(f"   💰 {e.fee_info}")
        if e.url:
            lines.append(f"   🔗 [More info]({e.url})")
        parts.append("\n".join(lines))
        parts.append("---")
    return "\n".join(parts)


async def _list_activities() -> str:
    """List all recognised park activity categories."""
    async with NPSClient() as client:
        activities = await client.get_activities()

    if not activities:
        return "No activities found."

    parts = ["🎯 Park activity categories:\n"]
    for a in activities:
        parts.append(f"- {a.get('name', 'Unknown')} ({a.get('id', '')})")
    return "\n".join(parts)


# ── Tool registration ───────────────────────────────────────────────────


@app.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="search_parks",
            description="Search for national parks, monuments, historic sites by name, "
            "state code, or keyword. Returns name, description, activities, and state.",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Search term — park name, keyword, or topic",
                    },
                    "state_code": {
                        "type": "string",
                        "description": "Two-letter US state code (e.g. CA, WY, UT)",
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Max results (1-100)",
                        "default": 20,
                    },
                },
            },
        ),
        types.Tool(
            name="get_park_details",
            description="Get full details for a specific national park by its park code. "
            "Includes description, directions, weather, fees, operating hours, activities.",
            inputSchema={
                "type": "object",
                "properties": {
                    "park_code": {
                        "type": "string",
                        "description": "Park code (e.g. 'yell' for Yellowstone, 'grca' for Grand Canyon, 'acad' for Acadia). "
                        "Use search_parks first if you don't know the code.",
                    },
                },
                "required": ["park_code"],
            },
        ),
        types.Tool(
            name="get_alerts",
            description="Get current alerts, closures, cautions, and dangers for a park "
            "or across all parks. Critical before a visit.",
            inputSchema={
                "type": "object",
                "properties": {
                    "park_code": {
                        "type": "string",
                        "description": "Optional park code to filter by. Omit for all parks.",
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Max alerts to return",
                        "default": 20,
                    },
                },
            },
        ),
        types.Tool(
            name="find_campgrounds",
            description="Find campgrounds in a park or across the NPS system. "
            "Includes fees, amenities (toilets, water, showers), reservation links.",
            inputSchema={
                "type": "object",
                "properties": {
                    "park_code": {
                        "type": "string",
                        "description": "Optional park code to filter by. Omit to search all parks.",
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Max results",
                        "default": 20,
                    },
                },
            },
        ),
        types.Tool(
            name="get_park_events",
            description="Get upcoming events, ranger programs, educational activities, "
            "and special programs at parks.",
            inputSchema={
                "type": "object",
                "properties": {
                    "park_code": {
                        "type": "string",
                        "description": "Optional park code to filter events.",
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Max results",
                        "default": 20,
                    },
                },
            },
        ),
        types.Tool(
            name="list_activities",
            description="List all recognised park activity categories that can be used "
            "to filter searches (hiking, camping, wildlife watching, astronomy, etc.).",
            inputSchema={
                "type": "object",
                "properties": {},
            },
        ),
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    try:
        if name == "search_parks":
            result = await _search_parks(
                query=arguments.get("query"),
                state_code=arguments.get("state_code"),
                limit=arguments.get("limit", 20),
            )
        elif name == "get_park_details":
            result = await _get_park_details(
                park_code=arguments.get("park_code", ""),
            )
        elif name == "get_alerts":
            result = await _get_park_alerts(
                park_code=arguments.get("park_code"),
                limit=arguments.get("limit", 20),
            )
        elif name == "find_campgrounds":
            result = await _find_campgrounds(
                park_code=arguments.get("park_code"),
                limit=arguments.get("limit", 20),
            )
        elif name == "get_park_events":
            result = await _get_park_events(
                park_code=arguments.get("park_code"),
                limit=arguments.get("limit", 20),
            )
        elif name == "list_activities":
            result = await _list_activities()
        else:
            raise ValueError(f"Unknown tool: {name}")

        return [types.TextContent(type="text", text=result)]
    except Exception as exc:
        log.exception("Error handling tool call %s", name)
        return [types.TextContent(type="text", text=f"Error: {exc}")]


@app.list_prompts()
async def list_prompts() -> list[types.Prompt]:
    return [
        types.Prompt(
            name="plan_park_visit",
            description="Generate a trip-planning checklist for a national park visit.",
            arguments=[
                types.PromptArgument(
                    name="park_code",
                    description="NPS park code (e.g. 'yell', 'grca')",
                    required=True,
                ),
                types.PromptArgument(
                    name="num_days",
                    description="How many days for the trip",
                    required=False,
                ),
            ],
        ),
    ]


@app.get_prompt()
async def get_prompt(
    name: str, arguments: dict[str, str] | None
) -> types.GetPromptResult:
    if name == "plan_park_visit":
        park_code = (arguments or {}).get("park_code", "")
        num_days = (arguments or {}).get("num_days", "3")
        return types.GetPromptResult(
            messages=[
                types.PromptMessage(
                    role="user",
                    content=types.TextContent(
                        type="text",
                        text=f"I'm planning a {num_days}-day trip to the national park with code "
                        f"'{park_code}'. Help me plan! Use the tools to:\n"
                        f"1. Get full park details (description, weather, fees, hours)\n"
                        f"2. Check current alerts and closures\n"
                        f"3. Find campgrounds or lodging info\n"
                        f"4. Find upcoming events during my visit\n"
                        f"5. Suggest an itinerary based on the park's activities\n\n"
                        f"Give me a complete trip-planning brief with practical advice.",
                    ),
                ),
            ],
        )

    raise ValueError(f"Unknown prompt: {name}")


async def main() -> None:
    """Run the MCP server over stdio."""
    async with mcp.server.stdio.stdio_server() as (read, write):
        await app.run(
            read,
            write,
            app.initialization_options,
        )


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())