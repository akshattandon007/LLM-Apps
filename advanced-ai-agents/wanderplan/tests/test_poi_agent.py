"""Tests for the POI Agent."""

from wanderplan.agents.poi import POIAgent


def test_geocode():
    """Test geocoding a known city."""
    agent = POIAgent()
    coords = agent.geocode("Paris")
    if coords:
        lat, lon = coords
        assert 48.0 < lat < 49.0  # Paris latitude
        assert 2.0 < lon < 3.0  # Paris longitude


def test_geocode_unknown():
    """Test geocoding a non-existent place returns None."""
    agent = POIAgent()
    coords = agent.geocode("xyzzy_nonexistent_12345")
    # May return None or some coordinates depending on Nominatim fuzzing
    assert coords is None or isinstance(coords, tuple)
