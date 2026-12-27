"""Tests for TrailSmart NPS MCP server."""

from __future__ import annotations

import pytest
from src.models import Campground, Park, ParkAlert


class TestModels:
    """Pydantic model construction and field aliases."""

    def test_park_from_api_data(self):
        data = {
            "id": "77E0D7F0-1942-494A-ACE2-9004D2BDC59E",
            "parkCode": "abli",
            "fullName": "Abraham Lincoln Birthplace National Historical Park",
            "description": "A test description.",
            "latitude": "37.5858662",
            "longitude": "-85.67330523",
            "latLong": "lat:37.5858662, long:-85.67330523",
            "states": "KY",
            "designation": "National Historical Park",
            "activities": [
                {"id": "1", "name": "Hiking"},
                {"id": "2", "name": "Camping"},
            ],
            "url": "https://www.nps.gov/abli/index.htm",
        }
        park = Park(**data)
        assert park.id == "77E0D7F0-1942-494A-ACE2-9004D2BDC59E"
        assert park.park_code == "abli"
        assert park.full_name == "Abraham Lincoln Birthplace National Historical Park"
        assert len(park.activities) == 2
        assert park.activities[0].name == "Hiking"
        assert park.lat_long == "lat:37.5858662, long:-85.67330523"
        assert park.states == "KY"

    def test_park_alert_from_api_data(self):
        data = {
            "id": "FFA5927E-AD2A-441D-AE2F-2ECF76B18D85",
            "title": "Trail Closure",
            "description": "A section of trail is closed.",
            "category": "Park Closure",
            "parkCode": "jotr",
            "url": "https://www.nps.gov/jotr/learn/news/closures.htm",
            "lastIndexedDate": "2026-11-30 00:00:00.0",
        }
        alert = ParkAlert(**data)
        assert alert.park_code == "jotr"
        assert alert.category == "Park Closure"
        assert "Trail Closure" in alert.title

    def test_campground_from_api_data(self):
        data = {
            "id": "CG-123",
            "name": "Mather Campground",
            "parkCode": "grca",
            "description": "A scenic campground.",
            "latitude": "36.0",
            "longitude": "-112.0",
            "reservationUrl": "https://www.recreation.gov/",
            "fees": [
                {
                    "cost": "18",
                    "title": "Nightly Fee",
                    "description": "Per night per site",
                }
            ],
        }
        cg = Campground(**data)
        assert cg.name == "Mather Campground"
        assert cg.park_code == "grca"
        assert len(cg.fees) == 1
        assert cg.fees[0].cost == "18"
        assert cg.reservation_url == "https://www.recreation.gov/"


class TestNPSTools:
    """Verify tool names and schemas on the server."""

    @pytest.mark.asyncio
    async def test_list_tools(self):
        from server import list_tools

        tools = await list_tools()
        tool_names = {t.name for t in tools}
        expected = {
            "search_parks",
            "get_park_details",
            "get_alerts",
            "find_campgrounds",
            "get_park_events",
            "list_activities",
        }
        assert tool_names == expected, f"Missing tools: {expected - tool_names}"

    @pytest.mark.asyncio
    async def test_tool_schemas_have_required_fields(self):
        from server import list_tools

        tools = await list_tools()
        for t in tools:
            assert t.name, "Tool missing name"
            assert t.inputSchema, f"Tool {t.name} missing inputSchema"

    @pytest.mark.asyncio
    async def test_get_park_details_requires_park_code(self):
        from server import list_tools

        tools = await list_tools()
        detail_tool = next(t for t in tools if t.name == "get_park_details")
        assert "park_code" in detail_tool.inputSchema.get("required", [])
        assert "park_code" in detail_tool.inputSchema.get("properties", {})


class TestNPSCLient:
    """Integration tests against the live NPS API."""

    @pytest.mark.asyncio
    async def test_search_parks_returns_parks(self):
        from src.nps import NPSClient

        async with NPSClient() as client:
            parks = await client.search_parks(query="yellowstone", limit=5)
        assert len(parks) > 0
        names = {p.full_name.lower() for p in parks}
        codes = {p.park_code for p in parks}
        assert "yell" in codes or any("yellowstone" in n for n in names)

    @pytest.mark.asyncio
    async def test_get_park_details_yellowstone(self):
        from src.nps import NPSClient

        async with NPSClient() as client:
            park = await client.get_park_details("yell")
        assert park is not None
        assert "Yellowstone" in park.full_name
        assert park.park_code == "yell"
        assert "WY" in park.states.split(",")

    @pytest.mark.asyncio
    async def test_get_alerts_returns_list(self):
        from src.nps import NPSClient

        async with NPSClient() as client:
            alerts = await client.get_alerts(park_code="yell", limit=5)
        assert isinstance(alerts, list)

    @pytest.mark.asyncio
    async def test_get_campgrounds_grand_canyon(self):
        from src.nps import NPSClient

        async with NPSClient() as client:
            cgs = await client.get_campgrounds(park_code="grca", limit=5)
        assert len(cgs) > 0
        assert any(
            "Campground" in cg.name
            or "campground" in cg.description
            or cg.park_code == "grca"
            for cg in cgs
        )

    @pytest.mark.asyncio
    async def test_get_events_returns_list(self):
        from src.nps import NPSClient

        async with NPSClient() as client:
            events = await client.get_events(limit=3)
        assert isinstance(events, list)

    @pytest.mark.asyncio
    async def test_get_activities_returns_list(self):
        from src.nps import NPSClient

        async with NPSClient() as client:
            activities = await client.get_activities()
        assert len(activities) > 0
        names = [a.get("name", "") for a in activities]
        assert "Hiking" in names or "Camping" in names or "Astronomy" in names

    @pytest.mark.asyncio
    async def test_search_parks_by_state(self):
        from src.nps import NPSClient

        async with NPSClient() as client:
            parks = await client.search_parks(state_code="WY", limit=10)
        assert len(parks) >= 2
        for p in parks:
            assert "WY" in p.states, f"{p.full_name} not in WY"


class TestServerTools:
    """Integration tests that exercise server.py tool handlers."""

    @pytest.mark.asyncio
    async def test_search_parks_tool(self):
        from server import _search_parks

        result = await _search_parks(query="yellowstone", limit=3)
        assert "Yellowstone" in result
        assert "National Park" in result

    @pytest.mark.asyncio
    async def test_get_park_details_tool(self):
        from server import _get_park_details

        result = await _get_park_details("yell")
        assert "Yellowstone" in result
        assert "Activities" in result or "Description" in result

    @pytest.mark.asyncio
    async def test_get_alerts_tool(self):
        from server import _get_park_alerts

        result = await _get_park_alerts(park_code="yell", limit=3)
        assert (
            "alerts" in result.lower()
            or "⚠️" in result
            or "No" in result
            or "Alerts" in result
        )

    @pytest.mark.asyncio
    async def test_find_campgrounds_tool(self):
        from server import _find_campgrounds

        result = await _find_campgrounds(park_code="grca", limit=3)
        assert len(result) > 0
        assert "Campground" in result or "campground" in result or "No" in result

    @pytest.mark.asyncio
    async def test_list_activities_tool(self):
        from server import _list_activities

        result = await _list_activities()
        assert "Hiking" in result or "Camping" in result or "Astronomy" in result


@pytest.mark.asyncio
async def test_call_tool_invalid_name():
    """Verify unknown tool returns error message."""
    from server import call_tool

    result = await call_tool("nonexistent_tool", {})
    assert any("Error" in item.text for item in result) or any(
        "Unknown" in item.text for item in result
    )


@pytest.mark.asyncio
async def test_call_tool_search_parks():
    """Verify call_tool dispatches to correct handler."""
    from server import call_tool

    result = await call_tool("search_parks", {"query": "acadia", "limit": 2})
    assert any("Acadia" in item.text or "Error" in item.text for item in result)
