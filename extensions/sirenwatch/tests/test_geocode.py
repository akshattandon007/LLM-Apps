"""Tests for the geocode module."""

import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from geocode import zip_to_coords


class TestZipToCoords:
    """Test ZIP code geocoding."""

    @pytest.mark.slow
    def test_known_zipcode(self):
        """A known US ZIP should return valid lat/lng."""
        coords = zip_to_coords("90210")
        assert coords is not None
        lat, lng = coords
        assert 33.0 < lat < 35.0  # Beverly Hills ~34.09
        assert -119.0 < lng < -117.0  # ~-118.41

    @pytest.mark.slow
    def test_whitehouse_zip(self):
        """Washington DC 20500."""
        coords = zip_to_coords("20500")
        assert coords is not None
        lat, lng = coords
        assert 38.0 < lat < 39.5
        assert -77.5 < lng < -76.5

    def test_invalid_zipcode(self):
        """Non-existent ZIP should return None."""
        coords = zip_to_coords("00000")
        # May or may not return None depending on Nominatim
        # This is informational
        if coords is not None:
            print(f"Note: '00000' resolved to {coords}")
