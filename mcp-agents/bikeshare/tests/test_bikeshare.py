#!/usr/bin/env python3
"""Tests for the BikeShare MCP server."""

import pytest
from bikeshare import _city_not_found, _haversine_km, _resolve_city

# ── Helpers ──────────────────────────────────────────────


def _network_available() -> bool:
    """Quick check if external HTTP is reachable."""
    import socket

    try:
        socket.create_connection(("8.8.8.8", 53), timeout=2)
        return True
    except (TimeoutError, OSError):
        return False


network = pytest.mark.skipif(not _network_available(), reason="Network unavailable")


# ── Unit Tests ───────────────────────────────────────────


class TestHaversine:
    """Distance calculations."""

    def test_known_distance(self):
        # NYC to Chicago ~1145 km
        dist = _haversine_km(40.7128, -74.0060, 41.8781, -87.6298)
        assert 1100 < dist < 1200, f"Expected ~1145, got {dist}"

    def test_zero_distance(self):
        dist = _haversine_km(40.7128, -74.0060, 40.7128, -74.0060)
        assert dist == 0.0

    def test_small_distance(self):
        # ~1 degree lat ~ 111 km
        dist = _haversine_km(40.0, -74.0, 40.5, -74.0)
        assert 50 < dist < 60, f"Expected ~55.5, got {dist}"


class TestCityResolution:
    """City name matching."""

    def test_exact_match(self):
        info = _resolve_city("new_york_city")
        assert info is not None
        assert info["name"] == "New York City"

    def test_display_name_match(self):
        info = _resolve_city("New York City")
        assert info is not None
        assert info["system_name"] == "Citi Bike"

    def test_case_insensitive(self):
        info = _resolve_city("chicago")
        assert info is not None
        assert info["name"] == "Chicago"

    def test_partial_match(self):
        info = _resolve_city("francisco")
        assert info is not None
        assert "San Francisco" in info["name"]

    def test_not_found(self):
        info = _resolve_city("nonexistent_city_xyz")
        assert info is None

    def test_not_found_message(self):
        msg = _city_not_found("Somewhere")
        assert "Somewhere" in msg
        assert "list_cities" in msg


class TestSystemsModule:
    """Curated city list integrity."""

    def test_all_cities_have_required_fields(self):
        from bikeshare.systems import CITIES

        for key, info in CITIES.items():
            assert "name" in info, f"{key} missing name"
            assert "country" in info, f"{key} missing country"
            assert "system_name" in info, f"{key} missing system_name"
            assert "gbfs_url" in info, f"{key} missing gbfs_url"
            assert info["gbfs_url"].startswith("http"), f"{key} invalid URL"

    def test_cities_count(self):
        from bikeshare.systems import CITIES

        assert len(CITIES) >= 30, f"Expected 30+ cities, got {len(CITIES)}"

    def test_gbfs_urls_unique(self):
        from bikeshare.systems import CITIES

        urls = [info["gbfs_url"] for info in CITIES.values()]
        assert len(urls) == len(set(urls)), "Duplicate GBFS URLs found"


class TestGBFSClient:
    """Real API integration tests (skip if offline)."""

    @pytest.mark.asyncio
    @network
    async def test_fetch_nyc(self):
        from bikeshare.gbfs import fetch_city_stations

        stations = await fetch_city_stations(
            "https://gbfs.citibikenyc.com/gbfs/gbfs.json",
        )
        assert len(stations) > 100, f"Expected 100+ NYC stations, got {len(stations)}"
        # Check merged fields
        s = stations[0]
        assert "station_id" in s
        assert "name" in s
        assert "lat" in s
        assert "lon" in s
        assert "num_bikes_available" in s
        assert "num_docks_available" in s

    @pytest.mark.asyncio
    @network
    async def test_fetch_chicago(self):
        from bikeshare.gbfs import fetch_city_stations

        stations = await fetch_city_stations(
            "https://gbfs.divvybikes.com/gbfs/gbfs.json",
        )
        assert len(stations) > 100, (
            f"Expected 100+ Chicago stations, got {len(stations)}"
        )

    @pytest.mark.asyncio
    @network
    async def test_fetch_paris(self):
        pytest.skip("European GBFS hosts not resolvable from this VPS")

    @pytest.mark.asyncio
    @network
    async def test_fetch_london(self):
        pytest.skip("European GBFS hosts not resolvable from this VPS")
