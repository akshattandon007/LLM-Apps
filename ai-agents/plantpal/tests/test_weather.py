"""Tests for the weather module."""

import json
import unittest
from unittest.mock import patch, MagicMock
from plantpal.weather import get_weather, _wmo_condition


class TestWmoCondition(unittest.TestCase):
    """Test WMO weather code mapping."""

    def test_clear_sky(self):
        self.assertEqual(_wmo_condition(0), "Clear sky")

    def test_mainly_clear(self):
        self.assertEqual(_wmo_condition(1), "Mainly clear")

    def test_partly_cloudy(self):
        self.assertEqual(_wmo_condition(2), "Partly cloudy")

    def test_overcast(self):
        self.assertEqual(_wmo_condition(3), "Overcast")

    def test_foggy(self):
        self.assertEqual(_wmo_condition(45), "Foggy")
        self.assertEqual(_wmo_condition(48), "Foggy")

    def test_drizzle(self):
        self.assertEqual(_wmo_condition(51), "Drizzle")

    def test_rain(self):
        self.assertEqual(_wmo_condition(61), "Rain")
        self.assertEqual(_wmo_condition(65), "Rain")

    def test_snow(self):
        self.assertEqual(_wmo_condition(71), "Snow")

    def test_showers(self):
        self.assertEqual(_wmo_condition(82), "Rain showers")

    def test_thunderstorm(self):
        self.assertEqual(_wmo_condition(95), "Thunderstorm")
        self.assertEqual(_wmo_condition(99), "Thunderstorm")

    def test_unknown_code(self):
        self.assertEqual(_wmo_condition(10), "Code 10")


class TestGetWeather(unittest.TestCase):
    """Test the get_weather function with mocked API."""

    @patch("plantpal.weather.urllib.request.urlopen")
    def test_get_weather_success(self, mock_urlopen):
        """Test successful weather fetch."""
        mock_response = MagicMock()
        mock_response.read.return_value = json.dumps({
            "current": {
                "temperature_2m": 22.5,
                "relative_humidity_2m": 55,
                "apparent_temperature": 21.0,
                "weather_code": 2,
                "uv_index": 3.5,
            }
        }).encode()
        mock_urlopen.return_value.__enter__.return_value = mock_response

        result = get_weather(40.7128, -74.0060)

        self.assertEqual(result["temperature_c"], 22.5)
        self.assertEqual(result["humidity_pct"], 55)
        self.assertEqual(result["uv_index"], 3.5)
        self.assertEqual(result["condition"], "Partly cloudy")

    @patch("plantpal.weather.urllib.request.urlopen")
    def test_get_weather_no_data(self, mock_urlopen):
        """Test when API returns empty data."""
        mock_response = MagicMock()
        mock_response.read.return_value = json.dumps({}).encode()
        mock_urlopen.return_value.__enter__.return_value = mock_response

        result = get_weather(0, 0)
        self.assertEqual(result["temperature_c"], None)

    @patch("plantpal.weather.urllib.request.urlopen")
    def test_get_weather_network_error(self, mock_urlopen):
        """Test network failure handling."""
        mock_urlopen.side_effect = Exception("Network error")

        with self.assertRaises(Exception):
            get_weather(40.7128, -74.0060)
