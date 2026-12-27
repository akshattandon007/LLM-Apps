"""Tests for the CLI (formatting, argument parsing)."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from alerts import Alert
from sirenwatch import format_alerts, parse_args


class TestFormatAlerts:
    """Test the alert formatting function."""

    def test_no_alerts(self):
        """Empty list should show a success message."""
        output = format_alerts([])
        assert "No active alerts" in output

    def test_single_alert_full(self):
        """A single alert should render with all sections."""
        alert = Alert(
            id="test-1",
            event="Heat Advisory",
            headline="Heat Advisory until 8 PM PDT",
            description="Dangerously hot conditions expected.",
            instruction="Drink plenty of fluids.",
            severity="Moderate",
            area="Inland Empire",
            expires="2026-12-28T03:00:00+00:00",
            sender_name="NWS San Diego CA",
        )
        output = format_alerts([alert])
        assert "Heat Advisory" in output
        assert "MODERATE" in output
        assert "Inland Empire" in output
        assert "Dangerously hot" in output
        assert "Drink plenty" in output
        assert "NWS San Diego" in output

    def test_brief_mode(self):
        """Brief mode should show headline but skip full description."""
        alert = Alert(
            id="test-2",
            event="Wind Advisory",
            headline="Wind Advisory in effect",
            description="Very long description here that should be truncated in brief mode.",
            severity="Minor",
            area="Test Area",
        )
        output = format_alerts([alert], brief=True)
        assert "Wind Advisory" in output
        assert "MINOR" in output
        # Brief mode uses headline or first 120 chars
        assert "Wind Advisory in effect" in output

    def test_extreme_severity_icon(self):
        """Extreme severity should show the red icon."""
        alert = Alert(
            id="test-3", event="Tornado Warning", severity="Extreme", area="Test"
        )
        output = format_alerts([alert])
        assert "EXTREME" in output

    def test_unknown_severity(self):
        """Unknown severity should fall back gracefully."""
        alert = Alert(id="test-4", event="Unknown Event", severity="", area="Test")
        output = format_alerts([alert])
        assert "UNKNOWN" in output


class TestParseArgs:
    """Test argument parsing."""

    def test_zipcode(self):
        args = parse_args(["90210"])
        assert args.zipcode == "90210"

    def test_coords(self):
        args = parse_args(["--lat", "34.05", "--lng", "-118.25"])
        assert args.lat == 34.05
        assert args.lng == -118.25

    def test_all_flag(self):
        args = parse_args(["--all"])
        assert args.all is True

    def test_brief(self):
        args = parse_args(["90210", "--brief"])
        assert args.brief is True

    def test_poll(self):
        args = parse_args(["90210", "--poll", "60"])
        assert args.poll == 60

    def test_json_output(self):
        args = parse_args(["90210", "--json"])
        assert args.json is True

    def test_no_args(self):
        """No arguments should not throw, just return defaults."""
        args = parse_args([])
        assert args.zipcode is None
        assert args.all is False
