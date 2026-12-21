"""Tests for the NOAA API client."""

import sys
sys.path.insert(0, "/tmp/tidetime")

from datetime import date
from tide_api import (
    format_tide_prediction,
    summarize_tide_day,
)


def test_format_tide_prediction_high():
    """Format a high tide prediction."""
    pred = {"t": "2024-01-15 12:34", "type": "H", "v": "5.2"}
    result = format_tide_prediction(pred)
    assert "High" in result
    assert "12:34" in result
    assert "5.2" in result


def test_format_tide_prediction_low():
    """Format a low tide prediction."""
    pred = {"t": "2024-01-15 06:12", "type": "L", "v": "-0.3"}
    result = format_tide_prediction(pred)
    assert "Low" in result
    assert "06:12" in result
    assert "-0.3" in result


def test_summarize_tide_day():
    """Summarize should count highs, lows, and compute range."""
    predictions = [
        {"t": "2024-01-15 06:12", "type": "L", "v": "-0.3"},
        {"t": "2024-01-15 12:34", "type": "H", "v": "5.2"},
        {"t": "2024-01-15 18:45", "type": "L", "v": "0.1"},
        {"t": "2024-01-16 00:56", "type": "H", "v": "4.8"},
    ]
    summary = summarize_tide_day(predictions)
    assert summary["num_highs"] == 2
    assert summary["num_lows"] == 2
    assert abs(summary["range_ft"] - 5.5) < 0.2


def test_summarize_empty():
    """Empty predictions should return zeros."""
    summary = summarize_tide_day([])
    assert summary["num_highs"] == 0
    assert summary["num_lows"] == 0
    assert summary["range_ft"] is None


if __name__ == "__main__":
    test_format_tide_prediction_high()
    test_format_tide_prediction_low()
    test_summarize_tide_day()
    test_summarize_empty()
    print("✅ All tide API tests passed!")
