"""Tests for the Preference Agent."""

import pytest
from wanderplan.agents.preference import PreferenceAgent


def test_parse_basic():
    agent = PreferenceAgent()
    result = agent.parse("Paris tomorrow, sightseeing and food, moderate pace")
    assert result.destination == "Paris"
    assert "sightseeing" in result.interests
    assert "food" in result.interests
    assert result.pace == "moderate"
    assert result.transport == "walking"


def test_parse_with_date():
    agent = PreferenceAgent()
    result = agent.parse("Tokyo on 2026-06-15, culture")
    assert result.destination == "Tokyo"
    assert result.date == "2026-06-15"


def test_parse_with_transport():
    agent = PreferenceAgent()
    result = agent.parse("Barcelona tomorrow, car, packed pace")
    assert result.transport == "car"
    assert result.pace == "packed"


def test_parse_relaxed():
    agent = PreferenceAgent()
    result = agent.parse("Paris tomorrow, relaxed pace, nature")
    assert result.pace == "relaxed"


def test_parse_budget():
    agent = PreferenceAgent()
    result = agent.parse("London tomorrow, budget-friendly")
    assert result.budget == "low"


def test_parse_time_range():
    agent = PreferenceAgent()
    result = agent.parse("Rome tomorrow, 10am to 6pm")
    assert result.start_time == "10:00"
    assert result.end_time == "18:00"


def test_default_interests():
    agent = PreferenceAgent()
    result = agent.parse("Berlin tomorrow")
    assert len(result.interests) >= 1
    assert "sightseeing" in result.interests or "food" in result.interests


def test_extract_destination_from_in_pattern():
    agent = PreferenceAgent()
    result = agent.parse("Trip in Amsterdam on 2026-07-01")
    assert result.destination == "Amsterdam"


def test_all_interests():
    agent = PreferenceAgent()
    text = "I love sightseeing, food, nature, shopping, culture, nightlife, adventure, and relaxation"
    result = agent.parse(text)
    assert "sightseeing" in result.interests
    assert "food" in result.interests
    assert "nature" in result.interests
    assert "shopping" in result.interests
    assert "culture" in result.interests
    assert "nightlife" in result.interests
    assert "adventure" in result.interests
    assert "relaxation" in result.interests
