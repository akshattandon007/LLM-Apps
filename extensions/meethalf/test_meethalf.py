#!/usr/bin/env python3
"""Tests for meethalf — the "where do we meet?" utility."""

import json
import math
import sys
import unittest
from unittest.mock import MagicMock, patch

# Add parent dir for import
sys.path.insert(0, ".")

from meethalf import (
    compute_midpoint,
    great_circle_distance_km,
    geocode,
    search_places,
    Place,
    MidpointResult,
    format_report,
    _make_geocoder,
    _build_overpass_query,
    parse_args,
    run,
)


class TestComputeMidpoint(unittest.TestCase):
    """Midpoint calculation — the core math."""

    def test_same_point(self):
        """Two identical coordinates → same point back."""
        lat, lon = 51.5074, -0.1278
        mid = compute_midpoint((lat, lon), (lat, lon))
        self.assertAlmostEqual(mid[0], lat, places=5)
        self.assertAlmostEqual(mid[1], lon, places=5)

    def test_london_paris(self):
        """London ↔ Paris midpoint should be roughly in northern France."""
        london = (51.5074, -0.1278)
        paris = (48.8566, 2.3522)
        mid = compute_midpoint(london, paris)
        # Should be somewhere in the English Channel / northern France
        self.assertGreater(mid[0], 49.5)  # North of ~49.5°N
        self.assertLess(mid[0], 51.0)    # South of London
        self.assertGreater(mid[1], 0.5)   # East of Greenwich
        self.assertLess(mid[1], 2.0)      # West of Paris

    def test_equator_symmetry(self):
        """Points symmetric about the equator."""
        north = (10.0, 0.0)
        south = (-10.0, 0.0)
        mid = compute_midpoint(north, south)
        self.assertAlmostEqual(mid[0], 0.0, places=5)
        self.assertAlmostEqual(mid[1], 0.0, places=5)

    def test_antipodal(self):
        """Nearly antipodal points should not crash (raise)."""
        north_pole = (89.0, 0.0)
        south_pole = (-89.0, 180.0)
        mid = compute_midpoint(north_pole, south_pole)
        # Should be near equator
        self.assertAlmostEqual(mid[0], 0.0, delta=2.0)


class TestGreatCircleDistance(unittest.TestCase):
    """Distance calculation."""

    def test_zero_distance(self):
        d = great_circle_distance_km((0, 0), (0, 0))
        self.assertEqual(d, 0.0)

    def test_london_paris(self):
        """London to Paris is ~344 km."""
        london = (51.5074, -0.1278)
        paris = (48.8566, 2.3522)
        d = great_circle_distance_km(london, paris)
        self.assertAlmostEqual(d, 344.0, delta=10.0)

    def test_nyc_la(self):
        """NYC to LA is ~3,944 km."""
        nyc = (40.7128, -74.0060)
        la = (34.0522, -118.2437)
        d = great_circle_distance_km(nyc, la)
        self.assertAlmostEqual(d, 3944.0, delta=50.0)


class TestGeocode(unittest.TestCase):
    """Geocoding with mocked Nominatim."""

    def setUp(self):
        self.mock_geocoder = MagicMock()

    def test_success(self):
        mock_loc = MagicMock()
        mock_loc.latitude = 51.5074
        mock_loc.longitude = -0.1278
        self.mock_geocoder.geocode.return_value = mock_loc

        result = geocode("London", self.mock_geocoder)
        self.assertEqual(result, (51.5074, -0.1278))
        self.mock_geocoder.geocode.assert_called_once()

    def test_not_found(self):
        self.mock_geocoder.geocode.return_value = None
        with self.assertRaises(ValueError):
            geocode("Atlantis", self.mock_geocoder)


class TestOverpassQuery(unittest.TestCase):
    """Overpass QL query building."""

    def test_default_categories(self):
        query = _build_overpass_query(51.5, -0.1, 1000, ["cafe", "restaurant"])
        self.assertIn("around:1000,51.5,-0.1", query)
        self.assertIn('"amenity"="cafe"', query)
        self.assertIn('"amenity"="restaurant"', query)

    def test_park_category(self):
        query = _build_overpass_query(40.7, -74.0, 500, ["park"])
        self.assertIn('"leisure"="park"', query)
        self.assertNotIn('"amenity"', query)


class TestSearchPlaces(unittest.TestCase):
    """POI search — uses real API but falls back gracefully."""

    def test_build_query_syntax(self):
        """Query syntax should be valid Overpass QL."""
        query = _build_overpass_query(51.5, -0.1, 500, ["cafe"])
        self.assertTrue(query.startswith("[out:json]"))
        self.assertIn("around:500,51.5,-0.1", query)

    @patch("meethalf.requests.post")
    def test_search_mocked(self, mock_post):
        mock_resp = MagicMock()
        mock_resp.json.return_value = {
            "elements": [
                {
                    "type": "node",
                    "lat": 51.51,
                    "lon": -0.09,
                    "tags": {"name": "Test Cafe", "amenity": "cafe"},
                }
            ]
        }
        mock_resp.raise_for_status = MagicMock()
        mock_post.return_value = mock_resp

        places = search_places(51.5, -0.1, 500, ["cafe"])
        self.assertEqual(len(places), 1)
        self.assertEqual(places[0].name, "Test Cafe")
        self.assertEqual(places[0].category, "cafe")


class TestFormatReport(unittest.TestCase):
    """Report formatting."""

    def test_basic_report(self):
        result = MidpointResult(
            lat=51.0,
            lon=0.0,
            address_a="London",
            address_b="Paris",
            coords_a=(51.5, -0.1),
            coords_b=(48.9, 2.3),
            distance_km=344.0,
            places=[
                Place(name="Le Cafe", lat=51.0, lon=0.0, category="cafe"),
                Place(name="The Park", lat=51.01, lon=0.01, category="park"),
            ],
        )
        report = format_report(result)
        self.assertIn("London", report)
        self.assertIn("Paris", report)
        self.assertIn("344.0 km", report)
        self.assertIn("Le Cafe", report)
        self.assertIn("The Park", report)

    def test_empty_places(self):
        result = MidpointResult(
            lat=51.0, lon=0.0,
            address_a="A", address_b="B",
            coords_a=(0, 0), coords_b=(1, 1),
            distance_km=100.0,
            places=[],
        )
        report = format_report(result)
        self.assertIn("No places found", report)


class TestParseArgs(unittest.TestCase):
    """CLI argument parsing."""

    def test_basic_args(self):
        args = parse_args(["Addr A", "Addr B"])
        self.assertEqual(args.address_a, "Addr A")
        self.assertEqual(args.address_b, "Addr B")
        self.assertEqual(args.radius, 1000)
        self.assertEqual(args.output, "text")

    def test_custom_radius_and_categories(self):
        args = parse_args(["A", "B", "-r", "500", "-c", "cafe", "-c", "park"])
        self.assertEqual(args.radius, 500)
        self.assertEqual(args.categories, ["cafe", "park"])

    def test_json_output(self):
        args = parse_args(["A", "B", "-o", "json"])
        self.assertEqual(args.output, "json")

    def test_interactive(self):
        args = parse_args(["-i"])
        self.assertTrue(args.interactive)


class TestRunIntegration(unittest.TestCase):
    """Integration-level run() with mocked external calls."""

    @patch("meethalf.geocode")
    @patch("meethalf.search_places")
    def test_run_pipeline(self, mock_search, mock_geocode):
        mock_geocode.side_effect = [
            (51.5074, -0.1278),   # London
            (48.8566, 2.3522),    # Paris
        ]
        mock_search.return_value = [
            Place(name="Mid Cafe", lat=50.5, lon=1.0, category="cafe"),
        ]

        result = run("London", "Paris", radius_m=500)

        self.assertAlmostEqual(result.lat, 50.1886, places=2)
        self.assertEqual(result.address_a, "London")
        self.assertEqual(result.address_b, "Paris")
        self.assertEqual(len(result.places), 1)
        self.assertGreater(result.distance_km, 300)

    @patch("meethalf.geocode")
    @patch("meethalf.search_places")
    def test_json_output_from_result(self, mock_search, mock_geocode):
        mock_geocode.side_effect = [(51.5, -0.1), (48.9, 2.3)]
        mock_search.return_value = [
            Place(name="Spot", lat=50.2, lon=1.1, category="restaurant"),
        ]

        result = run("London", "Paris")
        data = {
            "midpoint": {"lat": result.lat, "lon": result.lon},
            "distance_km": result.distance_km,
            "places": [
                {"name": p.name, "category": p.category}
                for p in result.places
            ],
        }
        self.assertIn("midpoint", data)
        self.assertEqual(len(data["places"]), 1)
        self.assertEqual(data["places"][0]["name"], "Spot")


class TestMakeGeocoder(unittest.TestCase):
    """Geocoder factory."""

    def test_user_agent_set(self):
        g = _make_geocoder()
        self.assertIn("meethalf", g.headers["User-Agent"])


if __name__ == "__main__":
    unittest.main(verbosity=2)