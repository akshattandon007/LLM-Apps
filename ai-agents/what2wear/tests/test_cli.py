"""Tests for What2Wear CLI."""

from unittest.mock import patch

import pytest

from what2wear.cli import build_parser


def test_parser_defaults():
    """Parser accepts a location argument."""
    parser = build_parser()
    args = parser.parse_args(["London"])
    assert args.location == "London"
    assert not args.no_colour


def test_parser_no_colour():
    """--no-colour flag is parsed."""
    parser = build_parser()
    args = parser.parse_args(["Paris", "--no-colour"])
    assert args.location == "Paris"
    assert args.no_colour


def test_parser_version():
    """--version prints version."""
    parser = build_parser()
    with pytest.raises(SystemExit):
        parser.parse_args(["--version"])


@patch("what2wear.outfit.get_outfit_for_location")
def test_main_with_location(mock_get_outfit):
    """CLI main runs successfully with a location argument."""
    mock_get_outfit.return_value = {
        "location": "London, England",
        "temperature_c": 15.0,
        "feels_like_c": 13.0,
        "conditions": "Partly cloudy",
        "weather_summary": "London — Partly cloudy, 15°C...",
        "top": "Long-sleeve shirt + cardigan",
        "bottom": "Jeans",
        "footwear": "Sneakers",
        "outerwear": "Light jacket",
        "accessories": [],
        "notes": [],
        "source": "live",
    }

    from what2wear.cli import main
    main(["London", "--no-colour"])
