"""Tests for the diagnostic module."""

import json
import unittest
from unittest.mock import patch, MagicMock
from plantpal.diagnostic import diagnose


class TestDiagnose(unittest.TestCase):
    """Test the diagnose function with mocked API."""

    @patch("plantpal.diagnostic.urllib.request.urlopen")
    def test_diagnose_success(self, mock_urlopen):
        """Test successful diagnosis generation."""
        mock_response = MagicMock()
        mock_response.read.return_value = json.dumps({
            "choices": [
                {
                    "message": {
                        "content": "## Diagnosis\n**Likely issue:** Overwatering\n\n## Treatment\nLet soil dry out."
                    }
                }
            ]
        }).encode()
        mock_urlopen.return_value.__enter__.return_value = mock_response

        result = diagnose(
            plant_name="Monstera",
            symptoms="Yellow leaves, drooping stems",
            light_conditions="bright indirect",
            weather={"temperature_c": 22, "humidity_pct": 45, "uv_index": 3},
            soil="potting mix",
            watering="once a week",
            model="deepseek/deepseek-v4-flash",
            api_key="test-key",
        )

        self.assertIn("Overwatering", result)
        self.assertIn("Diagnosis", result)

    @patch("plantpal.diagnostic.urllib.request.urlopen")
    def test_diagnose_no_weather(self, mock_urlopen):
        """Test diagnosis without weather data."""
        mock_response = MagicMock()
        mock_response.read.return_value = json.dumps({
            "choices": [
                {
                    "message": {
                        "content": "## Diagnosis\n**Likely issue:** Not enough light"
                    }
                }
            ]
        }).encode()
        mock_urlopen.return_value.__enter__.return_value = mock_response

        result = diagnose(
            plant_name="Snake Plant",
            symptoms="Leaning, pale leaves",
            light_conditions="low light",
            model="deepseek/deepseek-v4-flash",
            api_key="test-key",
        )

        self.assertIn("Not enough light", result)

    def test_diagnose_no_api_key(self):
        """Test error when no API key provided."""
        with self.assertRaises(ValueError):
            diagnose(
                plant_name="Test",
                symptoms="Test",
                model="deepseek/deepseek-v4-flash",
                api_key="",
            )
