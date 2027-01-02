"""Tests for the USDA FDC API client."""

from unittest.mock import patch

import pytest

from foodlabel.fdc_client import FDCClient, extract_nutrients, format_food_summary


SAMPLE_FOOD = {
    "fdcId": 454004,
    "description": "APPLE",
    "dataType": "Branded",
    "brandOwner": "TREECRISP 2 GO",
    "ingredients": "CRISP APPLE.",
    "foodCategory": "Pre-Packaged Fruit & Vegetables",
    "servingSize": 154.0,
    "servingSizeUnit": "g",
    "foodNutrients": [
        {"nutrientName": "Energy", "value": 52.0, "unitName": "KCAL"},
        {"nutrientName": "Protein", "value": 0.0, "unitName": "G"},
    ],
}


def test_extract_nutrients():
    nutrients = extract_nutrients(SAMPLE_FOOD)
    assert "Energy" in nutrients
    assert nutrients["Energy"]["value"] == 52.0
    assert nutrients["Energy"]["unit"] == "KCAL"
    assert "Protein" in nutrients


def test_format_food_summary():
    summary = format_food_summary(SAMPLE_FOOD)
    assert "APPLE" in summary
    assert "TREECRISP" in summary
    assert "CRISP APPLE" in summary
    assert "52.0" in summary
    assert "KCAL" in summary
    assert "154" in summary


@pytest.mark.parametrize("field", ["description", "brandOwner", "ingredients"])
def test_format_missing_fields(field):
    food = dict(SAMPLE_FOOD)
    food.pop(field, None)
    # Should not crash
    result = format_food_summary(food)
    assert isinstance(result, str)
    assert len(result) > 0


@patch("foodlabel.fdc_client.FDCClient")
def test_client_instantiation(MockFDC):
    client = FDCClient(api_key="test_key")
    assert client.api_key == "test_key"


def test_client_default_key():
    client = FDCClient()
    assert client.api_key == "DEMO_KEY"
