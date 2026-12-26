#!/usr/bin/env python3
"""Tests for brewfinder MCP server."""

import json
import os
import sys
import subprocess
from pathlib import Path

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from server import (
    Brewery,
    _brewery_dicts_to_text,
    _haversine,
    _filter_by_distance,
)


# ---------------------------------------------------------------------------
# Brewery dataclass
# ---------------------------------------------------------------------------

SAMPLE_RAW = {
    "id": "ef970757-fe42-416f-931d-722451f1f59c",
    "name": "10 Barrel Brewing Co",
    "brewery_type": "large",
    "address_1": "1501 E St",
    "address_2": None,
    "address_3": None,
    "city": "San Diego",
    "state_province": "California",
    "postal_code": "92101-6618",
    "country": "United States",
    "longitude": -117.129593,
    "latitude": 32.714813,
    "phone": "6195782311",
    "website_url": "http://10barrel.com",
    "state": "California",
    "street": "1501 E St",
}


def test_brewery_from_dict():
    b = Brewery.from_dict(SAMPLE_RAW)
    assert b.id == "ef970757-fe42-416f-931d-722451f1f59c"
    assert b.name == "10 Barrel Brewing Co"
    assert b.brewery_type == "large"
    assert b.city == "San Diego"
    assert b.state_province == "California"
    assert b.postal_code == "92101-6618"
    assert b.latitude == 32.714813
    assert b.longitude == -117.129593
    assert b.phone == "6195782311"
    assert b.website_url == "http://10barrel.com"
    assert b.street == "1501 E St"


def test_brewery_from_dict_missing_fields():
    raw = {
        "id": "abc-123",
        "name": "Test Brewery",
        "brewery_type": "micro",
        "address_1": None,
        "city": "Portland",
        "state_province": "OR",
        "postal_code": "97201",
        "country": "US",
    }
    b = Brewery.from_dict(raw)
    assert b.name == "Test Brewery"
    assert b.latitude is None
    assert b.longitude is None
    assert b.phone is None
    assert b.website_url is None
    assert b.street is None
    assert b.address_1 is None


def test_brewery_summary_contains_name_and_type():
    b = Brewery.from_dict(SAMPLE_RAW)
    s = b.summary()
    assert "10 Barrel Brewing Co" in s
    assert "Large" in s  # brewery_type "large" → "Large"
    assert "San Diego" in s
    assert "California" in s
    assert "6195782311" in s
    assert "10barrel.com" in s
    assert "openstreetmap" in s


def test_brewery_summary_no_website():
    raw = dict(SAMPLE_RAW)
    raw["website_url"] = None
    b = Brewery.from_dict(raw)
    s = b.summary()
    assert "Website:" not in s


# ---------------------------------------------------------------------------
# _brewery_dicts_to_text
# ---------------------------------------------------------------------------


def test_empty_list():
    result = _brewery_dicts_to_text([])
    assert result == "No breweries found matching your criteria."


def test_single_result():
    result = _brewery_dicts_to_text([SAMPLE_RAW])
    assert "Found **1** breweries" in result
    assert "10 Barrel Brewing Co" in result


def test_multiple_results():
    result = _brewery_dicts_to_text([SAMPLE_RAW, SAMPLE_RAW])
    assert "Found **2** breweries" in result


# ---------------------------------------------------------------------------
# _haversine
# ---------------------------------------------------------------------------


def test_haversine_zero_distance():
    d = _haversine(32.71, -117.16, 32.71, -117.16)
    assert d == 0.0


def test_haversine_san_diego_la():
    # San Diego to Los Angeles ~120 miles
    d = _haversine(32.7157, -117.1611, 34.0522, -118.2437)
    assert 100 < d < 140


def test_haversine_sf_la():
    # SF to LA ~380 miles
    d = _haversine(37.7749, -122.4194, 34.0522, -118.2437)
    assert 300 < d < 450


# ---------------------------------------------------------------------------
# _filter_by_distance
# ---------------------------------------------------------------------------


def test_filter_by_distance_keeps_nearby():
    breweries = [
        {"id": "1", "name": "Nearby", "latitude": "32.71", "longitude": "-117.16"},
        {"id": "2", "name": "Far", "latitude": "34.05", "longitude": "-118.24"},
    ]
    result = _filter_by_distance(breweries, 32.71, -117.16, 10)
    assert len(result) == 1
    assert result[0]["name"] == "Nearby"


def test_filter_by_distance_removes_null_coords():
    breweries = [
        {"id": "1", "name": "No Coords", "latitude": None, "longitude": None},
        {"id": "2", "name": "Has Coords", "latitude": "32.71", "longitude": "-117.16"},
    ]
    result = _filter_by_distance(breweries, 32.71, -117.16, 50)
    assert len(result) == 1
    assert result[0]["name"] == "Has Coords"


def test_filter_by_distance_adds_distance_field():
    breweries = [
        {"id": "1", "name": "Exact", "latitude": "32.71", "longitude": "-117.16"},
    ]
    result = _filter_by_distance(breweries, 32.71, -117.16, 50)
    assert "_distance_mi" in result[0]
    assert result[0]["_distance_mi"] == 0.0


# ---------------------------------------------------------------------------
# Server imports and tool definitions (smoke test)
# ---------------------------------------------------------------------------


def test_tool_list_has_expected_tools():
    from server import list_tools

    tools = []
    async def _gather():
        nonlocal tools
        tools = await list_tools()
        return tools

    import asyncio
    asyncio.run(_gather())
    tool_names = [t.name for t in tools]
    assert "find_breweries_by_city" in tool_names
    assert "find_breweries_by_zip" in tool_names
    assert "search_breweries" in tool_names
    assert "get_brewery_by_id" in tool_names
    assert "find_breweries_near_coordinates" in tool_names


# ---------------------------------------------------------------------------
# Integration: verify API actually works
# ---------------------------------------------------------------------------


def test_integration_fetch_portland():
    """Hit the live Open Brewery DB API for Portland, OR."""
    from server import _fetch

    async def _test():
        data = await _fetch("/breweries", {"by_city": "Portland", "by_state": "Oregon", "per_page": 3})
        return data

    import asyncio
    data = asyncio.run(_test())
    assert isinstance(data, list)
    assert len(data) > 0
    assert data[0]["city"] == "Portland" or "Portland" in data[0].get("city", "")


def test_integration_brewery_by_id():
    from server import _fetch

    async def _test():
        data = await _fetch("/breweries/ef970757-fe42-416f-931d-722451f1f59c")
        return data

    import asyncio
    data = asyncio.run(_test())
    assert isinstance(data, dict)
    assert data["name"] == "10 Barrel Brewing Co"


def test_integration_search():
    from server import _fetch

    async def _test():
        data = await _fetch("/breweries", {"by_name": "stone", "per_page": 3})
        return data

    import asyncio
    data = asyncio.run(_test())
    assert isinstance(data, list)
    assert len(data) > 0
    # At least one result should contain "Ston" in the name
    names = [b["name"].lower() for b in data]
    assert any("stone" in n for n in names)