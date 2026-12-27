"""Tests for the alerts module."""

import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from alerts import Alert, NWS_APIError


class TestAlertDataclass:
    """Test the Alert dataclass construction and factory."""

    def test_from_nws_dict_full(self):
        """Parse a realistic NWS feature into an Alert."""
        feature = {
            "properties": {
                "id": "urn:oid:2.49.0.1.840.0.12345",
                "event": "Severe Thunderstorm Warning",
                "headline": "Severe Thunderstorm Warning issued for Los Angeles County",
                "description": "The NWS has issued a severe thunderstorm warning...",
                "instruction": "Take shelter immediately. Avoid windows.",
                "severity": "Severe",
                "areaDesc": "Los Angeles County",
                "expires": "2026-12-28T08:00:00+00:00",
                "senderName": "NWS Los Angeles CA",
                "responseType": "Shelter",
                "urgency": "Immediate",
                "categories": ["Met"],
            },
        }
        alert = Alert.from_nws_dict(feature)
        assert alert.event == "Severe Thunderstorm Warning"
        assert alert.severity == "Severe"
        assert alert.area == "Los Angeles County"
        assert (
            alert.headline
            == "Severe Thunderstorm Warning issued for Los Angeles County"
        )
        assert alert.instruction == "Take shelter immediately. Avoid windows."
        assert alert.sender_name == "NWS Los Angeles CA"
        assert alert.response_type == "Shelter"
        assert alert.urgency == "Immediate"
        assert alert.categories == ["Met"]
        assert alert.expires == "2026-12-28T08:00:00+00:00"

    def test_from_nws_dict_minimal(self):
        """Handle a feature with only required fields."""
        feature = {
            "properties": {
                "id": "urn:oid:test",
                "event": "Test Alert",
                "severity": "Minor",
                "areaDesc": "Test Area",
            },
        }
        alert = Alert.from_nws_dict(feature)
        assert alert.event == "Test Alert"
        assert alert.severity == "Minor"
        assert alert.area == "Test Area"
        assert alert.headline is None
        assert alert.description is None
        assert alert.instruction is None

    def test_from_nws_dict_empty_properties(self):
        """Handle empty or missing properties gracefully."""
        feature = {"properties": {}}
        alert = Alert.from_nws_dict(feature)
        assert alert.event == "Unknown Event"
        assert alert.severity == "Unknown"
        assert alert.area == ""


class TestNWSAPIError:
    """Test the custom exception."""

    def test_exception_message(self):
        err = NWS_APIError("HTTP 500 from NWS")
        assert str(err) == "HTTP 500 from NWS"
        assert isinstance(err, Exception)


@pytest.mark.slow
class TestNWSAPIIntegration:
    """Integration tests that hit the real NWS API.

    These are marked 'slow' and can be skipped with: pytest -m 'not slow'
    """

    def test_fetch_alerts_by_point(self):
        """Fetch alerts near a known US location (Kansas City)."""
        from alerts import fetch_alerts_by_point

        alerts = fetch_alerts_by_point(39.09, -94.58)
        # Should return a list (possibly empty if no active alerts)
        assert isinstance(alerts, list)
        if alerts:
            assert hasattr(alerts[0], "event")
            assert hasattr(alerts[0], "severity")

    def test_fetch_all_active_alerts(self):
        """Fetch all active US alerts."""
        from alerts import fetch_all_active_alerts

        alerts = fetch_all_active_alerts()
        assert isinstance(alerts, list)
        # There are almost always active alerts somewhere in the US
        if alerts:
            assert alerts[0].id != ""
