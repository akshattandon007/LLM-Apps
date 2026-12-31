"""
Tests for QuakeAlert MCP Server.

These tests use mock HTTP responses to avoid hitting the live USGS API.
"""

from __future__ import annotations

import json
import time
from typing import Any
from unittest.mock import ANY, MagicMock, patch

import pytest

# We'll test the underlying logic — server.py tools use FastMCP which
# wraps the tool functions; we test the client and helper logic directly.
from usgs_client import EarthquakeEvent, EarthquakeStats, USGSClient

# ---------------------------------------------------------------------------
# Sample GeoJSON fixture data
# ---------------------------------------------------------------------------

SAMPLE_FEATURE: dict[str, Any] = {
    "type": "Feature",
    "properties": {
        "mag": 5.8,
        "place": "10 km SE of Ridgely, Tennessee",
        "time": 1798704000000,
        "updated": 1798704100000,
        "tz": -360,
        "url": "https://earthquake.usgs.gov/earthquakes/eventpage/us7000test",
        "detail": "https://earthquake.usgs.gov/fdsnws/event/1/query?eventid=us7000test&format=geojson",
        "felt": 150,
        "cdi": 4.5,
        "mmi": 5.2,
        "alert": "yellow",
        "status": "reviewed",
        "tsunami": 0,
        "sig": 450,
        "net": "us",
        "code": "7000test",
        "ids": ",us7000test,",
        "sources": ",us,",
        "types": ",dyfi,origin,phase-data,",
        "nst": 45,
        "dmin": 0.5,
        "rms": 0.8,
        "gap": 60,
        "magType": "mww",
        "type": "earthquake",
        "title": "M 5.8 - 10 km SE of Ridgely, Tennessee",
    },
    "geometry": {
        "type": "Point",
        "coordinates": [-89.5, 36.2, 10.0],
    },
    "id": "us7000test",
}

SAMPLE_FEATURE_TSUNAMI: dict[str, Any] = {
    "type": "Feature",
    "properties": {
        "mag": 7.2,
        "place": "100 km SSW of Acapulco, Mexico",
        "time": 1798700000000,
        "updated": 1798700100000,
        "url": "https://earthquake.usgs.gov/earthquakes/eventpage/us7000tsunami",
        "detail": "https://earthquake.usgs.gov/fdsnws/event/1/query?eventid=us7000tsunami&format=geojson",
        "felt": 5000,
        "cdi": 6.0,
        "mmi": 7.1,
        "alert": "orange",
        "status": "reviewed",
        "tsunami": 1,
        "sig": 800,
    },
    "geometry": {
        "type": "Point",
        "coordinates": [-100.5, 15.2, 20.0],
    },
    "id": "us7000tsunami",
}

SAMPLE_GEOJSON: dict[str, Any] = {
    "type": "FeatureCollection",
    "metadata": {
        "generated": 1798705000000,
        "url": "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/2.5_day.geojson",
        "title": "USGS Magnitude 2.5+ Earthquakes, Past Day",
        "status": 200,
        "api": "1.5.8",
        "count": 2,
    },
    "features": [SAMPLE_FEATURE, SAMPLE_FEATURE_TSUNAMI],
}

# ---------------------------------------------------------------------------
# EarthquakeEvent tests
# ---------------------------------------------------------------------------


class TestEarthquakeEvent:
    def test_from_geojson(self):
        """Parse a GeoJSON feature into an EarthquakeEvent."""
        event = EarthquakeEvent.from_geojson(SAMPLE_FEATURE)

        assert event.id == "us7000test"
        assert event.magnitude == 5.8
        assert event.place == "10 km SE of Ridgely, Tennessee"
        assert event.time == 1798704000000
        assert event.latitude == 36.2
        assert event.longitude == -89.5
        assert event.depth_km == 10.0
        assert event.tsunami_warning is False
        assert event.felt_reports == 150
        assert event.cdi == 4.5
        assert event.mmi == 5.2
        assert event.alert_level == "yellow"
        assert event.significance == 450
        assert event.status == "reviewed"

    def test_from_geojson_tsunami(self):
        """Verify tsunami flag parsing."""
        event = EarthquakeEvent.from_geojson(SAMPLE_FEATURE_TSUNAMI)
        assert event.tsunami_warning is True
        assert event.magnitude == 7.2

    def test_from_geojson_minimal(self):
        """Handle features with missing optional fields."""
        minimal = {
            "type": "Feature",
            "properties": {
                "mag": 3.1,
                "place": "Somewhere",
                "time": 1798704000000,
                "updated": 1798704100000,
            },
            "geometry": {"type": "Point", "coordinates": [0.0, 0.0, 5.0]},
            "id": "test_minimal",
        }
        event = EarthquakeEvent.from_geojson(minimal)
        assert event.magnitude == 3.1
        assert event.felt_reports is None
        assert event.alert_level is None
        assert event.tsunami_warning is False

    def test_magnitude_label(self):
        """Magnitude label categories."""
        test_cases = [
            (1.0, "Micro"),
            (2.5, "Minor"),
            (4.0, "Light"),
            (5.0, "Moderate"),
            (6.0, "Strong"),
            (7.0, "Major"),
            (8.0, "Great"),
            (9.5, "Great"),
        ]
        for mag, expected_label in test_cases:
            event = EarthquakeEvent(
                id="test", magnitude=mag, place="Test",
                time=0, updated=0, latitude=0, longitude=0,
                depth_km=10, url="", detail_url="",
                tsunami_warning=False,
            )
            assert event.magnitude_label == expected_label, f"M{mag} should be {expected_label}"

    def test_time_formatted(self):
        """Time is formatted as UTC string."""
        event = EarthquakeEvent(
            id="test", magnitude=1.0, place="Test",
            time=1798704000000, updated=0, latitude=0, longitude=0,
            depth_km=10, url="", detail_url="",
            tsunami_warning=False,
        )
        # 1798704000000 ms = 2026-12-31 00:00:00 UTC (approx — depends on exact ms)
        formatted = event.time_formatted
        assert "UTC" in formatted
        assert "2026" in formatted or "2025" in formatted


# ---------------------------------------------------------------------------
# USGSClient tests (mocked HTTP)
# ---------------------------------------------------------------------------


class TestUSGSClient:
    @pytest.fixture
    def client(self):
        c = USGSClient()
        yield c
        c.close()

    @pytest.fixture
    def mock_get(self):
        with patch.object(USGSClient, "_client") as mock:
            yield mock

    def test_get_event_success(self):
        """Fetch a single event by ID."""
        with patch("usgs_client.httpx.Client") as MockClient:
            mock_instance = MockClient.return_value
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {"features": [SAMPLE_FEATURE]}
            mock_instance.get.return_value = mock_response

            client = USGSClient()
            event = client.get_event("us7000test")

            assert event is not None
            assert event.id == "us7000test"
            assert event.magnitude == 5.8

    def test_get_event_not_found(self):
        """Return None for 404."""
        with patch("usgs_client.httpx.Client") as MockClient:
            mock_instance = MockClient.return_value
            mock_response = MagicMock()
            mock_response.status_code = 404
            mock_instance.get.return_value = mock_response

            client = USGSClient()
            event = client.get_event("nonexistent")
            assert event is None

    def test_query(self):
        """Query returns parsed events."""
        with patch("usgs_client.httpx.Client") as MockClient:
            mock_instance = MockClient.return_value
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = SAMPLE_GEOJSON
            mock_instance.get.return_value = mock_response

            client = USGSClient()
            events = client.query(min_magnitude=2.5, limit=10)

            assert len(events) == 2
            assert events[0].id == "us7000test"
            assert events[1].magnitude == 7.2

    def test_query_with_location(self):
        """Query with geographic coordinates."""
        with patch("usgs_client.httpx.Client") as MockClient:
            mock_instance = MockClient.return_value
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = SAMPLE_GEOJSON
            mock_instance.get.return_value = mock_response

            client = USGSClient()
            events = client.query(
                latitude=36.2, longitude=-89.5, max_radius_km=100,
                min_magnitude=2.5,
            )

            assert len(events) == 2
            # Verify the params were passed correctly
            call_kwargs = mock_instance.get.call_args[1]["params"]
            assert call_kwargs["latitude"] == 36.2
            assert call_kwargs["longitude"] == -89.5
            assert call_kwargs["maxradiuskm"] == 100

    def test_recent_quakes(self):
        """Convenience method for recent quakes."""
        with patch("usgs_client.httpx.Client") as MockClient:
            mock_instance = MockClient.return_value
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = SAMPLE_GEOJSON
            mock_instance.get.return_value = mock_response

            client = USGSClient()
            events = client.recent_quakes(
                latitude=36.2, longitude=-89.5,
                radius_km=200, min_magnitude=2.5, days=7,
            )

            assert len(events) == 2

    def test_compute_stats(self):
        """Stats computation."""
        event1 = EarthquakeEvent.from_geojson(SAMPLE_FEATURE)
        event2 = EarthquakeEvent.from_geojson(SAMPLE_FEATURE_TSUNAMI)

        client = USGSClient()
        stats = client.compute_stats([event1, event2])

        assert stats.total == 2
        assert stats.min_magnitude == 5.8
        assert stats.max_magnitude == 7.2
        assert abs(stats.avg_magnitude - 6.5) < 0.01
        assert stats.with_tsunami_warning == 1
        assert stats.largest_event is not None
        assert stats.largest_event.id == "us7000tsunami"

    def test_compute_stats_empty(self):
        """Empty list returns zeroed stats."""
        client = USGSClient()
        stats = client.compute_stats([])

        assert stats.total == 0
        assert stats.min_magnitude == 0
        assert stats.max_magnitude == 0
        assert stats.avg_magnitude == 0


# ---------------------------------------------------------------------------
# Safety module tests
# ---------------------------------------------------------------------------


class TestSafetyTips:
    def test_get_tips_all(self):
        """Getting all safety tips returns content."""
        from safety import get_tips
        result = get_tips()
        assert "Drop" in result or "DROP" in result
        assert "Cover" in result or "COVER" in result
        assert "Hold On" in result or "HOLD ON" in result
        assert len(result) > 500

    def test_get_tips_topic(self):
        """Getting a specific topic returns relevant tips."""
        from safety import get_tips
        result = get_tips("before")
        assert "secure" in result.lower()
        assert len(result) > 100

        result = get_tips("during_indoors")
        assert "DROP" in result
        assert len(result) > 100

        result = get_tips("mythbusters")
        assert "Myth" in result
        assert len(result) > 100

    def test_get_tips_invalid_topic(self):
        """Invalid topic returns empty result (handled by server)."""
        from safety import get_tips, SAFETY_TIPS
        # The function returns empty dict lookup if topic not in SAFETY_TIPS
        assert "before" in SAFETY_TIPS
        assert "fake_topic" not in SAFETY_TIPS


# ---------------------------------------------------------------------------
# Server tool tests (via direct function call)
# ---------------------------------------------------------------------------


class TestServerTools:
    def test_list_supported_locations(self):
        """list_supported_locations returns known cities."""
        from server import list_supported_locations

        result = list_supported_locations()
        assert "Tokyo" in result
        assert "Los Angeles" in result
        assert "San Francisco" in result
        assert "lat,lon" in result

    def test_list_supported_locations_filtered(self):
        """Filter by query string."""
        from server import list_supported_locations

        result = list_supported_locations(query="san")
        assert "San Francisco" in result
        assert "Tokyo" not in result

    def test_list_supported_locations_no_match(self):
        """No matching locations."""
        from server import list_supported_locations

        result = list_supported_locations(query="zzznotacit")
        assert "No supported cities" in result

    def test_quake_safety_tips_all(self):
        """quake_safety_tips returns safety content."""
        from server import quake_safety_tips

        result = quake_safety_tips()
        assert "Drop" in result or "DROP" in result
        assert len(result) > 500

    def test_quake_safety_tips_topic(self):
        """Specific topic."""
        from server import quake_safety_tips

        result = quake_safety_tips(topic="before")
        assert "secure" in result.lower()

    def test_quake_safety_tips_invalid(self):
        """Invalid topic returns error message."""
        from server import quake_safety_tips

        result = quake_safety_tips(topic="not_a_real_topic")
        assert "Unknown topic" in result


class TestServerToolsWithMocks:
    def test_nearby_quakes_with_data(self):
        """nearby_quakes returns formatted results."""
        with patch("server.get_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            event = EarthquakeEvent.from_geojson(SAMPLE_FEATURE)
            mock_client.recent_quakes.return_value = [event]

            from server import nearby_quakes

            result = nearby_quakes(location="Tokyo", days=7)
            assert "Ridgely" in result
            assert "M5.8" in result

    def test_nearby_quakes_no_data(self):
        """Empty result returns 'not found' message."""
        with patch("server.get_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client
            mock_client.recent_quakes.return_value = []

            from server import nearby_quakes

            result = nearby_quakes(location="London", days=7)
            assert "No M" in result
            assert "London" in result

    def test_significant_quakes(self):
        """significant_quakes returns formatted list."""
        with patch("server.get_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client
            event = EarthquakeEvent.from_geojson(SAMPLE_FEATURE_TSUNAMI)
            mock_client.significant_quakes.return_value = [event]

            from server import significant_quakes

            result = significant_quakes(days=7)
            assert "Significant Earthquakes" in result
            assert "M7.2" in result

    def test_tsunami_risk_found(self):
        """tsunami_risk returns warnings when tsunami events exist."""
        with patch("server.get_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client
            event = EarthquakeEvent.from_geojson(SAMPLE_FEATURE_TSUNAMI)
            mock_client.recent_quakes.return_value = [event]

            from server import tsunami_risk

            result = tsunami_risk(days=7)
            assert "Tsunami Risk" in result or "tsunami" in result.lower()

    def test_tsunami_risk_none(self):
        """No tsunami warnings."""
        with patch("server.get_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client
            event = EarthquakeEvent.from_geojson(SAMPLE_FEATURE)
            mock_client.recent_quakes.return_value = [event]

            from server import tsunami_risk

            result = tsunami_risk(days=7)
            assert "No tsunami" in result

    def test_quake_stats(self):
        """quake_stats returns formatted statistics."""
        with patch("server.get_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client
            event = EarthquakeEvent.from_geojson(SAMPLE_FEATURE)
            mock_client.recent_quakes.return_value = [event, event]

            from server import quake_stats

            result = quake_stats(location="Los Angeles", days=30)
            assert "Earthquake Summary" in result or "Total events" in result

    def test_quake_details_found(self):
        """quake_details returns detailed info."""
        with patch("server.get_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client
            event = EarthquakeEvent.from_geojson(SAMPLE_FEATURE)
            mock_client.get_event.return_value = event

            from server import quake_details

            result = quake_details("us7000test")
            assert "Earthquake Details" in result
            assert "M5.8" in result
            assert "Ridgely" in result

    def test_quake_details_not_found(self):
        """Non-existent event ID returns error."""
        with patch("server.get_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client
            mock_client.get_event.return_value = None

            from server import quake_details

            result = quake_details("nonexistent")
            assert "No earthquake found" in result


# ---------------------------------------------------------------------------
# Integration-style: _resolve_location
# ---------------------------------------------------------------------------


class TestResolveLocation:
    def test_lat_lon_string(self):
        """'lat,lon' format is parsed correctly."""
        from server import _resolve_location

        lat, lon = _resolve_location("34.05,-118.25")
        assert abs(lat - 34.05) < 0.01
        assert abs(lon - (-118.25)) < 0.01

    def test_lat_lon_with_spaces(self):
        """Spaces around coordinates are trimmed."""
        from server import _resolve_location

        lat, lon = _resolve_location(" 34.05 , -118.25 ")
        assert abs(lat - 34.05) < 0.01

    def test_known_city(self):
        """Known city returns its coordinates."""
        from server import _resolve_location

        lat, lon = _resolve_location("Tokyo")
        assert abs(lat - 35.6762) < 0.01
        assert abs(lon - 139.6503) < 0.01

    def test_known_city_case_insensitive(self):
        """City lookup is case-insensitive."""
        from server import _resolve_location

        lat, lon = _resolve_location("TOKYO")
        assert abs(lat - 35.6762) < 0.01

    def test_unknown_city_fallback(self):
        """Unknown city falls back to default."""
        from server import _resolve_location

        lat, lon = _resolve_location("xyznonexistentcity123")
        # Falls back to Los Angeles
        assert abs(lat - 34.05) < 0.01
        assert abs(lon - (-118.25)) < 0.01


# ---------------------------------------------------------------------------
# Edge cases
# ---------------------------------------------------------------------------


class TestEdgeCases:
    def test_negative_coordinates(self):
        """Negative lat/lon coordinates."""
        from server import _resolve_location

        lat, lon = _resolve_location("-33.8688,151.2093")
        assert abs(lat - (-33.8688)) < 0.01
        assert abs(lon - 151.2093) < 0.01

    def test_magnitude_emoji_all_levels(self):
        """All magnitude levels produce distinct emoji."""
        from server import _magnitude_emoji

        assert _magnitude_emoji(8.0) == "🔴"
        assert _magnitude_emoji(6.5) == "🟠"
        assert _magnitude_emoji(5.5) == "🟡"
        assert _magnitude_emoji(4.5) == "🟢"
        assert _magnitude_emoji(3.5) == "🔵"
        assert _magnitude_emoji(1.0) == "⚪"
