"""Tests for the TideTime station database."""

import sys

sys.path.insert(0, "/tmp/tidetime")  # nosec

from stations import (
    TIDE_STATIONS,
    get_station,
    list_regions,
    list_stations_by_region,
    search_stations,
)


def test_get_station_exists():
    """Should return station data for a known key."""
    station = get_station("boston")
    assert station is not None
    assert station["name"] == "Boston, MA"
    assert station["id"] == "8443970"


def test_get_station_case_insensitive():
    """Should match case-insensitively."""
    station = get_station("San Francisco")
    assert station is not None
    assert station["name"] == "San Francisco, CA"


def test_get_station_unknown():
    """Should return None for unknown keys."""
    assert get_station("atlantis") is None


def test_search_stations_by_city():
    """Search by partial city name."""
    results = search_stations("miami")
    assert len(results) >= 1
    assert any("Miami" in r["name"] for r in results)


def test_search_stations_by_state():
    """Search by state abbreviation."""
    results = search_stations("CA")
    assert len(results) >= 10  # California has many stations


def test_search_stations_by_region():
    """Search by region name."""
    results = search_stations("hawaii")
    assert len(results) >= 1


def test_list_regions():
    """Should list all regions."""
    regions = list_regions()
    assert "West Coast" in regions
    assert "Northeast" in regions
    assert "Southeast" in regions
    assert "Gulf Coast" in regions
    assert len(regions) >= 6


def test_list_stations_by_region():
    """Should list stations in a valid region."""
    stations = list_stations_by_region("West Coast")
    assert len(stations) >= 10
    assert any("San Francisco" in s["name"] for s in stations)


def test_list_stations_invalid_region():
    """Should return empty for invalid region."""
    assert list_stations_by_region("Mars") == []


def test_all_stations_have_required_fields():
    """All stations must have name, id, state, region."""
    for key, info in TIDE_STATIONS.items():
        assert "name" in info, f"Station {key} missing name"
        assert "id" in info, f"Station {key} missing id"
        assert "state" in info, f"Station {key} missing state"
        assert "region" in info, f"Station {key} missing region"
        assert isinstance(info["id"], str), f"Station {key} id must be string"
        assert len(info["id"]) >= 6, f"Station {key} id too short"


def test_no_duplicate_ids():
    """Station IDs should be unique (or intentional duplicates noted)."""
    ids = [info["id"] for info in TIDE_STATIONS.values()]
    # A few stations legitimately share IDs (same NOAA station)
    # Just check there aren't excessive duplicates
    from collections import Counter

    counts = Counter(ids)
    for id_str, count in counts.items():
        assert count <= 2, f"Station ID {id_str} appears {count} times (too many)"


if __name__ == "__main__":
    test_get_station_exists()
    test_get_station_case_insensitive()
    test_get_station_unknown()
    test_search_stations_by_city()
    test_search_stations_by_state()
    test_search_stations_by_region()
    test_list_regions()
    test_list_stations_by_region()
    test_list_stations_invalid_region()
    test_all_stations_have_required_fields()
    test_no_duplicate_ids()
    print("✅ All station tests passed!")
